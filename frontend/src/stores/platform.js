import { computed, reactive, ref } from 'vue'
import { defineStore } from 'pinia'
import { createSeed } from '@/data/seed'
import { DomainToTags, EndReason, END_CONFIRM_DAYS, MentorLogCategory, Role, Sentiment } from '@/constants/enums'
import { firstName } from '@/utils/format'

const DAY = 86400000

const uid = (prefix) => `${prefix}-${Math.random().toString(36).slice(2, 10)}`
const now = () => new Date().toISOString()

/**
 * Dummy data for the UI, held in memory only: nothing is saved, and a page refresh resets it.
 * Views only use these actions and getters, so real API calls can replace them here later.
 */
export const usePlatformStore = defineStore('platform', () => {
  const db = reactive(createSeed())
  const toasts = ref([])

  function toast(text, variant = 'success') {
    const id = uid('toast')
    toasts.value.push({ id, text, variant })
    setTimeout(() => {
      toasts.value = toasts.value.filter((t) => t.id !== id)
    }, 4000)
  }

  function notify(user_id, text, link = null) {
    db.notifications.unshift({ id: uid('no'), user_id, text, link, read: false, created_at: now() })
  }

  function logAdminAction(target_user_id, action, feedback = '') {
    db.admin_actions.unshift({
      id: uid('aa'),
      admin_id: db.currentUserId,
      target_user_id,
      action,
      feedback,
      created_at: now(),
    })
  }

  // ---------- Lookups ----------
  const currentUser = computed(() => userById(db.currentUserId))
  const userById = (id) => db.users.find((u) => u.id === id) ?? null
  const mentorshipById = (id) => db.mentorships.find((m) => m.id === id) ?? null
  const sessionById = (id) => db.sessions.find((s) => s.id === id) ?? null
  const endRequestById = (id) => db.end_requests.find((r) => r.id === id) ?? null

  const mentors = computed(() => db.users.filter((u) => u.role === Role.MENTOR))
  const mentees = computed(() => db.users.filter((u) => u.role === Role.MENTEE))
  const verifiedMentors = computed(() => mentors.value.filter((u) => u.status === 'VERIFIED'))
  const manageableMentors = computed(() => mentors.value.filter((u) => ['VERIFIED', 'RESTRICTED'].includes(u.status)))
  const manageableMentees = computed(() => mentees.value.filter((u) => ['VERIFIED', 'RESTRICTED'].includes(u.status)))
  const pendingMentors = computed(() => mentors.value.filter((u) => u.status === 'UNDER_REVIEW'))
  const pendingMentees = computed(() => mentees.value.filter((u) => u.status === 'UNDER_REVIEW'))

  const activeMentorshipForMentee = (menteeId) =>
    db.mentorships.find((m) => m.mentee_id === menteeId && m.status === 'ACTIVE') ?? null
  const activeMentorshipsForMentor = (mentorId) =>
    db.mentorships.filter((m) => m.mentor_id === mentorId && m.status === 'ACTIVE')
  const requestsForMentor = (mentorId) =>
    db.mentorships.filter((m) => m.mentor_id === mentorId && m.status === 'REQUESTED')
  const openRequestsForMentee = (menteeId) =>
    db.mentorships.filter((m) => m.mentee_id === menteeId && m.status === 'REQUESTED')
  const openStalledForMentee = (menteeId) =>
    db.escalations.find((e) => e.type === 'STALLED' && e.mentee_id === menteeId && e.status === 'OPEN') ?? null

  const hasCapacity = (mentor) => activeMentorshipsForMentor(mentor.id).length < mentor.profile.capacity
  const availableMentors = computed(() => verifiedMentors.value.filter(hasCapacity))

  const sortBySchedule = (a, b) => new Date(a.scheduled_at) - new Date(b.scheduled_at)
  const sessionsForMentee = (menteeId) => {
    const ids = db.mentorships.filter((m) => m.mentee_id === menteeId).map((m) => m.id)
    return db.sessions.filter((s) => ids.includes(s.mentorship_id)).sort(sortBySchedule)
  }
  const sessionsForMentor = (mentorId) => {
    const ids = db.mentorships.filter((m) => m.mentor_id === mentorId).map((m) => m.id)
    return db.sessions.filter((s) => ids.includes(s.mentorship_id)).sort(sortBySchedule)
  }
  const upcomingOf = (sessions) => sessions.filter((s) => s.status === 'SCHEDULED')
  const historyOf = (sessions) => sessions.filter((s) => s.status === 'COMPLETED').reverse()

  const sessionMentee = (session) => userById(mentorshipById(session.mentorship_id)?.mentee_id)
  const sessionMentor = (session) => userById(mentorshipById(session.mentorship_id)?.mentor_id)

  const pendingEndRequest = (mentorshipId) =>
    db.end_requests.find((r) => r.mentorship_id === mentorshipId && r.status === 'PENDING') ?? null

  const openEscalations = (type) => db.escalations.filter((e) => e.type === type && e.status === 'OPEN')

  const notificationsFor = (userId) => db.notifications.filter((n) => n.user_id === userId)
  function markNotificationsRead(userId) {
    notificationsFor(userId).forEach((n) => {
      n.read = true
    })
  }

  // Share of the mentee's needs and interests a mentor covers, scaled to 50-98%.
  function matchPercent(mentor, mentee, wantedTags = null) {
    const wanted = wantedTags?.length ? wantedTags : mentee.profile.interests
    const needNames = mentee.profile.needs.map((n) => n.name)
    const total = needNames.length * 2 + wanted.length
    if (!total) return 50
    const hits =
      needNames.filter((n) => mentor.profile.domains.includes(n)).length * 2 +
      wanted.filter((t) => mentor.profile.tags.includes(t)).length
    return Math.round(50 + (48 * hits) / total)
  }

  function recommendedMentors(mentee) {
    return availableMentors.value
      .map((mentor) => ({ mentor, percent: matchPercent(mentor, mentee) }))
      .sort((a, b) => b.percent - a.percent)
  }

  // Counts for the chart on a Monday-based week grid, oldest week first.
  function weeklyCounts(dates, weeks = 8) {
    const start = new Date()
    start.setHours(0, 0, 0, 0)
    start.setDate(start.getDate() - ((start.getDay() + 6) % 7) - (weeks - 1) * 7)
    const counts = Array(weeks).fill(0)
    dates.forEach((d) => {
      const index = Math.floor((new Date(d) - start) / (7 * DAY))
      if (index >= 0 && index < weeks) counts[index] += 1
    })
    const labels = counts.map((_, i) =>
      new Date(start.getTime() + i * 7 * DAY).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' }),
    )
    return { labels, counts }
  }

  // Written feedback from both sides of a person's mentorships, newest first, for the admin view.
  function feedbackForUser(userId) {
    const sentimentPill = { POSITIVE: 'pill-success', NEUTRAL: 'pill-warning', NEGATIVE: 'pill-danger' }
    const logPill = { POSITIVE: 'pill-success', NEEDS_ATTENTION: 'pill-danger', PROGRESS: 'pill-neutral' }
    const entries = []
    db.mentorships
      .filter((m) => (m.mentee_id === userId || m.mentor_id === userId) && ['ACTIVE', 'ENDED'].includes(m.status))
      .forEach((m) => {
        const mentee = userById(m.mentee_id)
        const mentor = userById(m.mentor_id)
        db.sessions
          .filter((s) => s.mentorship_id === m.id)
          .forEach((s) => {
            if (s.feedback) {
              entries.push({
                id: `${s.id}-feedback`, author: mentee, text: s.feedback.comment, at: s.feedback.submitted_at,
                context: `Session feedback on ${s.topic}`,
                pillLabel: Sentiment[s.feedback.sentiment], pillClass: sentimentPill[s.feedback.sentiment],
              })
            }
            if (s.mentor_log) {
              entries.push({
                id: `${s.id}-log`, author: mentor, text: s.mentor_log.notes, at: s.mentor_log.submitted_at,
                context: `Meeting log for ${s.topic}`,
                pillLabel: MentorLogCategory[s.mentor_log.category].label, pillClass: logPill[s.mentor_log.category],
              })
            }
          })
        db.end_requests
          .filter((r) => r.mentorship_id === m.id)
          .forEach((r) => {
            const initiator = userById(r.initiated_by)
            entries.push({
              id: `${r.id}-exit`, author: initiator, text: r.exit_feedback, at: r.requested_at,
              context: 'Request to end mentorship',
              pillLabel: EndReason[r.reason], pillClass: 'pill-warning',
            })
            if (r.response_feedback) {
              entries.push({
                id: `${r.id}-response`, author: initiator.id === mentee.id ? mentor : mentee, text: r.response_feedback,
                at: r.confirmed_at ?? r.requested_at, context: 'Response to end request',
                pillLabel: r.status === 'DISPUTED' ? 'Disputed' : 'Confirmed',
                pillClass: r.status === 'DISPUTED' ? 'pill-danger' : 'pill-success',
              })
            }
          })
        db.escalations
          .filter((e) => e.mentorship_id === m.id && e.message && !db.end_requests.some((r) => r.mentorship_id === m.id && [r.exit_feedback, r.response_feedback].includes(e.message)))
          .forEach((e) => {
            entries.push({
              id: `${e.id}-escalation`, author: userById(e.author_id), text: e.message, at: e.created_at,
              context: 'Message to admin', pillLabel: e.wants || 'Conflict', pillClass: 'pill-danger',
            })
          })
      })
    return entries.sort((a, b) => new Date(b.at) - new Date(a.at))
  }

  // ---------- Auth ----------
  function homeRoute(user = currentUser.value) {
    if (!user) return '/login'
    return { MENTEE: '/mentee/dashboard', MENTOR: '/mentor/dashboard', ADMIN: '/admin/dashboard' }[user.role]
  }

  function login(email) {
    const user = db.users.find((u) => u.email.toLowerCase() === email.trim().toLowerCase())
    if (!user) return { ok: false, error: 'No account found for this email. Check it or register first.' }
    if (user.status === 'RESTRICTED') {
      return {
        ok: false,
        error: `This account is restricted. ${user.review_feedback?.feedback ?? 'Contact the programme office.'}`,
      }
    }
    db.currentUserId = user.id
    return { ok: true, home: homeRoute(user) }
  }

  function logout() {
    db.currentUserId = null
  }

  const emailTaken = (email) => db.users.some((u) => u.email.toLowerCase() === email.toLowerCase())

  function registerMentee({ full_name, email, roll_number, academic_level, document, needs, other_description }) {
    const user = {
      id: uid('me'),
      full_name,
      email,
      role: Role.MENTEE,
      status: 'UNDER_REVIEW',
      created_at: now(),
      review_feedback: null,
      photo: null,
      profile: {
        roll_number,
        academic_level,
        other_description,
        needs,
        interests: [],
        about: '',
        document,
      },
    }
    db.users.push(user)
    db.currentUserId = user.id
    notifyAdmins(`New mentee registration: ${full_name}.`, '/admin/mentees?tab=new')
    return user
  }

  const nextAlumniInvite = computed(() => db.alumni_invites.find((i) => !i.used) ?? null)

  function applyAsMentor({ current_role, profile_url, domains, years_experience }) {
    const invite = nextAlumniInvite.value
    invite.used = true
    const user = {
      id: uid('mt'),
      full_name: invite.full_name,
      email: invite.email,
      role: Role.MENTOR,
      status: 'UNDER_REVIEW',
      created_at: now(),
      review_feedback: null,
      photo: null,
      profile: {
        graduation_year: invite.graduation_year,
        current_role,
        industry: 'Other',
        profile_url,
        years_experience,
        capacity: 1,
        domains,
        tags: [...new Set(domains.flatMap((d) => DomainToTags[d] ?? []))],
        about: '',
        availability: 'Weekday evenings',
        proofs: [profile_url],
        capacity_prompt: false,
      },
    }
    db.users.push(user)
    db.currentUserId = user.id
    notifyAdmins(`New mentor application: ${user.full_name}.`, '/admin/mentors?tab=new')
    return user
  }

  function notifyAdmins(text, link) {
    db.users.filter((u) => u.role === Role.ADMIN).forEach((admin) => notify(admin.id, text, link))
  }

  function updateProfile(userId, { full_name, photo, profile }) {
    const user = userById(userId)
    if (full_name !== undefined) user.full_name = full_name
    if (photo !== undefined) user.photo = photo
    Object.assign(user.profile, profile)
    toast('Profile saved.')
  }

  function resubmitForReview(userId) {
    const user = userById(userId)
    user.status = 'UNDER_REVIEW'
    user.review_feedback = null
    notifyAdmins(`${user.full_name} updated their details and resubmitted.`, user.role === Role.MENTOR ? '/admin/mentors?tab=new' : '/admin/mentees?tab=new')
    toast('Resubmitted for review.')
  }

  // ---------- Admin: accounts ----------
  function approveUser(userId) {
    const user = userById(userId)
    user.status = 'VERIFIED'
    user.review_feedback = null
    logAdminAction(userId, 'APPROVE')
    notify(userId, 'Your account has been approved. Welcome aboard!', homeRoute(user))

    // Needs marked "Other" skip automatic matching and go to the admin queue.
    const needsManualMatch =
      user.role === Role.MENTEE && user.profile.needs.some((n) => n.primary === 'OTHER' || n.name === 'Other')
    if (needsManualMatch) {
      createStalledEscalation(user, 'Other', 'Needs manual matching', user.profile.other_description)
    }
    toast(`${user.full_name} approved.`)
  }

  function rejectUser(userId, { reason, feedback }) {
    const user = userById(userId)
    user.status = 'REJECTED'
    user.review_feedback = { reason, feedback }
    logAdminAction(userId, 'REJECT', feedback)
    toast(`${user.full_name} rejected. Feedback sent by email.`, 'warning')
  }

  function restrictUser(userId, { reason, feedback }) {
    const user = userById(userId)
    user.status = 'RESTRICTED'
    user.review_feedback = { reason, feedback }
    logAdminAction(userId, 'RESTRICT', feedback)
    toast(`${user.full_name} restricted. Feedback sent by email.`, 'warning')
  }

  function liftRestriction(userId) {
    const user = userById(userId)
    user.status = 'VERIFIED'
    user.review_feedback = null
    logAdminAction(userId, 'LIFT_RESTRICTION')
    notify(userId, 'The restriction on your account has been lifted.', homeRoute(user))
    toast(`Restriction lifted for ${user.full_name}.`)
  }

  // ---------- Admin: escalations ----------
  function createStalledEscalation(mentee, topic, reason, message) {
    db.escalations.push({
      id: uid('es'),
      type: 'STALLED',
      mentee_id: mentee.id,
      mentorship_id: null,
      author_id: mentee.id,
      requested_topic: topic,
      reason,
      wants: '',
      message,
      status: 'OPEN',
      resolved_by: null,
      created_at: now(),
      resolved_at: null,
    })
  }

  function closeEscalation(escalation, status) {
    escalation.status = status
    escalation.resolved_by = db.currentUserId
    escalation.resolved_at = now()
  }

  function startMentorship(menteeId, mentorId, assignedBy, existing = null) {
    const mentorship =
      existing ??
      db.mentorships[
        db.mentorships.push({
          id: uid('ms'),
          mentee_id: menteeId,
          mentor_id: mentorId,
          assigned_by: assignedBy,
          status: 'ACTIVE',
          message: '',
          requested_at: now(),
          started_at: now(),
          ended_at: null,
        }) - 1
      ]
    mentorship.status = 'ACTIVE'
    mentorship.started_at = now()
    // A mentee has one mentor, so any other open requests lapse.
    db.mentorships
      .filter((m) => m.mentee_id === menteeId && m.status === 'REQUESTED')
      .forEach((m) => {
        m.status = 'WITHDRAWN'
      })
    const stalled = openStalledForMentee(menteeId)
    if (stalled) closeEscalation(stalled, 'RESOLVED')
    // A full mentor can't act on remaining requests, so free those mentees to try someone else.
    const mentor = userById(mentorId)
    if (!hasCapacity(mentor)) {
      requestsForMentor(mentorId).forEach((m) => {
        m.status = 'DECLINED'
        notify(m.mentee_id, `${mentor.full_name} is no longer available. Try another mentor.`, '/mentee/mentor')
      })
    }
    return mentorship
  }

  function assignMentorManually(escalationId, mentorId) {
    const escalation = db.escalations.find((e) => e.id === escalationId)
    const mentor = userById(mentorId)
    startMentorship(escalation.mentee_id, mentorId, db.currentUserId)
    closeEscalation(escalation, 'RESOLVED')
    logAdminAction(escalation.mentee_id, 'ASSIGN_MENTOR')
    notify(escalation.mentee_id, `An admin matched you with ${mentor.full_name}. Contact details and chat are unlocked.`, '/mentee/dashboard')
    notify(mentorId, `An admin assigned ${userById(escalation.mentee_id).full_name} to you.`, '/mentor/dashboard')
    toast(`${mentor.full_name} assigned.`)
  }

  function endMentorship(mentorship) {
    mentorship.status = 'ENDED'
    mentorship.ended_at = now()
  }

  function resolveConflict(escalationId) {
    const escalation = db.escalations.find((e) => e.id === escalationId)
    const mentorship = mentorshipById(escalation.mentorship_id)
    if (mentorship && mentorship.status === 'ACTIVE') endMentorship(mentorship)
    db.end_requests
      .filter((r) => r.mentorship_id === escalation.mentorship_id && ['PENDING', 'DISPUTED', 'AUTO_ESCALATED'].includes(r.status))
      .forEach((r) => {
        r.status = 'CONFIRMED'
        r.confirmed_at = now()
      })
    closeEscalation(escalation, 'RESOLVED')
    logAdminAction(escalation.mentee_id, 'RESOLVE_CONFLICT')
    if (mentorship) {
      notify(mentorship.mentee_id, 'An admin closed your mentorship. You can look for a new mentor.', '/mentee/dashboard')
      notify(mentorship.mentor_id, 'An admin closed one of your mentorships.', '/mentor/dashboard')
    }
    toast('Conflict resolved. Mentorship closed.')
  }

  function rejectEscalation(escalationId, { reason, feedback }) {
    const escalation = db.escalations.find((e) => e.id === escalationId)
    closeEscalation(escalation, 'REJECTED')
    db.end_requests
      .filter((r) => r.mentorship_id === escalation.mentorship_id && ['DISPUTED', 'AUTO_ESCALATED'].includes(r.status))
      .forEach((r) => {
        r.status = 'WITHDRAWN'
      })
    logAdminAction(escalation.author_id, 'REJECT_ESCALATION', `${reason}: ${feedback}`)
    notify(escalation.author_id, `An admin rejected your request: ${feedback}`)
    toast('Escalation rejected. Feedback sent.', 'warning')
  }

  // ---------- Mentee ----------
  function requestMentor(menteeId, mentorId, message) {
    const mentee = userById(menteeId)
    db.mentorships.push({
      id: uid('ms'),
      mentee_id: menteeId,
      mentor_id: mentorId,
      assigned_by: null,
      status: 'REQUESTED',
      message,
      requested_at: now(),
      started_at: null,
      ended_at: null,
    })
    notify(mentorId, `${mentee.full_name} requested you as a mentor.`, '/mentor/dashboard')
    toast(`Request sent to ${userById(mentorId).full_name}.`)
  }

  function withdrawRequest(mentorshipId) {
    mentorshipById(mentorshipId).status = 'WITHDRAWN'
    toast('Request withdrawn.', 'warning')
  }

  function askAdminForMentor(menteeId, topic, message) {
    createStalledEscalation(userById(menteeId), topic, 'Mentee asked admin for a mentor', message)
    notifyAdmins(`${userById(menteeId).full_name} asked for a mentor to be assigned.`, '/admin/escalations')
    toast('Request sent to the admin team.')
  }

  function submitSessionFeedback(sessionId, sentiment, comment) {
    const session = sessionById(sessionId)
    session.feedback = { sentiment, comment, submitted_at: now() }
    notify(sessionMentor(session).id, `${sessionMentee(session).full_name} left feedback on "${session.topic}".`, '/mentor/sessions')
    toast('Thanks for your feedback.')
  }

  // ---------- Mentor ----------
  function acceptRequest(mentorshipId) {
    const mentorship = mentorshipById(mentorshipId)
    const mentor = userById(mentorship.mentor_id)
    if (!hasCapacity(mentor)) {
      toast('You are at capacity. End a mentorship or opt in for an extra mentee first.', 'warning')
      return
    }
    startMentorship(mentorship.mentee_id, mentorship.mentor_id, null, mentorship)
    notify(mentorship.mentee_id, `${mentor.full_name} accepted your request. Contact details and chat are unlocked.`, '/mentee/dashboard')
    toast(`You are now mentoring ${userById(mentorship.mentee_id).full_name}.`)
  }

  function declineRequest(mentorshipId) {
    const mentorship = mentorshipById(mentorshipId)
    mentorship.status = 'DECLINED'
    const mentorName = userById(mentorship.mentor_id).full_name
    notify(mentorship.mentee_id, `${mentorName} declined your request. Try another mentor.`, '/mentee/mentor')
    notifyAdmins(`${mentorName} rejected ${userById(mentorship.mentee_id).full_name}'s mentoring request.`, '/admin/mentees')
    toast('Request declined.', 'warning')
  }

  function optInForCapacity(mentorId) {
    const mentor = userById(mentorId)
    mentor.profile.capacity += 1
    mentor.profile.capacity_prompt = false
    notifyAdmins(`${mentor.full_name} opted in to take one more mentee.`, '/admin/mentors')
    toast('Thanks! You can now take one more mentee.')
  }

  function dismissCapacityPrompt(mentorId) {
    userById(mentorId).profile.capacity_prompt = false
  }

  function createSession({ mentorship_id, topic, scheduled_at, meeting_link, agenda }) {
    db.sessions.push({
      id: uid('se'),
      mentorship_id,
      topic,
      scheduled_at,
      duration_mins: 60,
      meeting_link,
      agenda,
      status: 'SCHEDULED',
      feedback: null,
      mentor_log: null,
    })
    const mentorship = mentorshipById(mentorship_id)
    notify(mentorship.mentee_id, `${userById(mentorship.mentor_id).full_name} scheduled "${topic}".`, '/mentee/sessions')
    toast('Session created.')
  }

  function logSession(sessionId, { meeting_number, category, notes }) {
    const session = sessionById(sessionId)
    session.status = 'COMPLETED'
    session.mentor_log = { meeting_number, category, notes, submitted_at: now() }
    notify(sessionMentee(session).id, `Your mentor logged "${session.topic}". Tell us how it went.`, '/mentee/sessions')
    toast('Meeting log submitted.')
  }

  // ---------- Chat ----------
  const messagesFor = (mentorshipId) => db.messages.filter((m) => m.mentorship_id === mentorshipId)

  const unreadCount = (mentorshipId, userId) =>
    messagesFor(mentorshipId).filter((m) => m.sender_id !== userId && !m.read).length

  // Chat opens once a pair is matched. After it ends, any earlier messages stay readable.
  function conversationsFor(userId) {
    const mine = db.mentorships.filter((m) => m.mentee_id === userId || m.mentor_id === userId)
    return [
      ...mine.filter((m) => m.status === 'ACTIVE'),
      ...mine.filter((m) => m.status === 'ENDED' && messagesFor(m.id).length),
    ]
  }

  const chatPartner = (conversation, userId) =>
    userById(conversation.mentor_id === userId ? conversation.mentee_id : conversation.mentor_id)

  const totalUnread = (userId) =>
    conversationsFor(userId).reduce((total, m) => total + unreadCount(m.id, userId), 0)

  function sendMessage(mentorshipId, senderId, text) {
    if (mentorshipById(mentorshipId)?.status !== 'ACTIVE') return
    db.messages.push({
      id: uid('msg'),
      mentorship_id: mentorshipId,
      sender_id: senderId,
      text,
      created_at: now(),
      read: false,
    })
  }

  function markConversationRead(mentorshipId, userId) {
    messagesFor(mentorshipId)
      .filter((m) => m.sender_id !== userId && !m.read)
      .forEach((m) => {
        m.read = true
      })
  }

  // ---------- Ending a mentorship ----------
  function requestEnd(mentorshipId, initiatorId, reason, exit_feedback) {
    const mentorship = mentorshipById(mentorshipId)
    const byMentee = initiatorId === mentorship.mentee_id
    const request = {
      id: uid('er'),
      mentorship_id: mentorshipId,
      initiated_by: initiatorId,
      reason,
      exit_feedback,
      requested_at: now(),
      // Only mentee-initiated requests run on the mentor's 5-day clock.
      confirm_deadline: byMentee ? new Date(Date.now() + END_CONFIRM_DAYS * DAY).toISOString() : null,
      confirmed_at: null,
      status: 'PENDING',
    }
    db.end_requests.push(request)
    const initiator = userById(initiatorId)
    if (byMentee) {
      notify(mentorship.mentor_id, `${initiator.full_name} asked to end your mentorship. Please respond within ${END_CONFIRM_DAYS} days.`, `/mentor/end-mentorship/${request.id}`)
    } else {
      notify(mentorship.mentee_id, `${initiator.full_name} wants to end your mentorship. Please confirm.`, `/mentee/end-mentorship/${request.id}`)
    }
    toast(`Request sent. Waiting for ${firstName(userById(byMentee ? mentorship.mentor_id : mentorship.mentee_id).full_name)} to confirm.`)
    return request
  }

  function withdrawEnd(requestId) {
    endRequestById(requestId).status = 'WITHDRAWN'
    toast('End request withdrawn. Mentorship stays active.')
  }

  function confirmEnd(requestId, responderId, feedback) {
    const request = endRequestById(requestId)
    const mentorship = mentorshipById(request.mentorship_id)
    request.status = 'CONFIRMED'
    request.confirmed_at = now()
    request.response_feedback = feedback
    endMentorship(mentorship)
    notify(request.initiated_by, `${userById(responderId).full_name} confirmed the end of your mentorship.`, homeRoute(userById(request.initiated_by)))
    toast('Mentorship ended.')
  }

  function raiseConflict(request, authorId, message) {
    const mentorship = mentorshipById(request.mentorship_id)
    db.escalations.push({
      id: uid('es'),
      type: 'CONFLICT',
      mentee_id: mentorship.mentee_id,
      mentorship_id: mentorship.id,
      author_id: authorId,
      requested_topic: '',
      reason: request.reason,
      wants: request.reason === 'GOALS_COMPLETED' ? 'Completion' : 'Cancellation',
      message,
      status: 'OPEN',
      resolved_by: null,
      created_at: now(),
      resolved_at: null,
    })
    notifyAdmins(`Mentorship conflict: ${userById(mentorship.mentee_id).full_name} / ${userById(mentorship.mentor_id).full_name}.`, '/admin/escalations?tab=conflicts')
  }

  function disputeEnd(requestId, responderId, feedback) {
    const request = endRequestById(requestId)
    request.status = 'DISPUTED'
    request.response_feedback = feedback
    raiseConflict(request, responderId, feedback)
    toast('Dispute raised. An admin will review it.', 'warning')
  }

  // Mentee-initiated requests the mentor ignored past the deadline go to the admin queue.
  function escalateExpiredRequests() {
    db.end_requests
      .filter((r) => r.status === 'PENDING' && r.confirm_deadline && new Date(r.confirm_deadline) < new Date())
      .forEach((r) => {
        r.status = 'AUTO_ESCALATED'
        raiseConflict(r, r.initiated_by, r.exit_feedback)
      })
  }
  escalateExpiredRequests()

  return {
    db, toasts, toast,
    currentUser, userById, mentorshipById, sessionById, endRequestById,
    mentors, mentees, verifiedMentors, manageableMentors, manageableMentees, pendingMentors, pendingMentees,
    activeMentorshipForMentee, activeMentorshipsForMentor, requestsForMentor, openRequestsForMentee, openStalledForMentee,
    hasCapacity, availableMentors, sessionsForMentee, sessionsForMentor, upcomingOf, historyOf,
    sessionMentee, sessionMentor, pendingEndRequest, openEscalations, notificationsFor, markNotificationsRead,
    matchPercent, recommendedMentors, weeklyCounts, feedbackForUser,
    homeRoute, login, logout, emailTaken, registerMentee, nextAlumniInvite, applyAsMentor, updateProfile, resubmitForReview,
    approveUser, rejectUser, restrictUser, liftRestriction, assignMentorManually, resolveConflict, rejectEscalation,
    requestMentor, withdrawRequest, askAdminForMentor, submitSessionFeedback,
    acceptRequest, declineRequest, optInForCapacity, dismissCapacityPrompt, createSession, logSession,
    messagesFor, unreadCount, conversationsFor, chatPartner, totalUnread, sendMessage, markConversationRead,
    requestEnd, withdrawEnd, confirmEnd, disputeEnd,
  }
})
