import { computed, reactive, ref } from 'vue'
import { defineStore } from 'pinia'
import { api, ApiError, clearToken, getToken, setToken, setUnauthorizedHandler } from '@/api/client'
import { firstName } from '@/utils/format'

const DAY = 86400000
const POLL_MS = 15000
const CHAT_POLL_MS = 4000

const uid = (prefix) => `${prefix}-${Math.random().toString(36).slice(2, 10)}`

function emptyDb() {
  return {
    currentUserId: null,
    users: [],
    mentorships: [],
    sessions: [],
    end_requests: [],
    escalations: [],
    notifications: [],
    messages: [],
    conversations: [],
    directory: [],
    adminUsers: [],
    overview: null,
    analytics: null,
    askedAdmin: false,
  }
}

async function concurrentTasks(tasks, limit = 2) {
  const results = new Array(tasks.length)
  let next = 0
  async function worker() {
    while (next < tasks.length) {
      const index = next++
      results[index] = await tasks[index]()
    }
  }
  await Promise.all(Array.from({ length: Math.min(limit, tasks.length) }, worker))
  return results
}

// Merge `next` into `previous`, ignoring undefined fields, so a short card never wipes a fuller record.
function merge(previous, next) {
  const result = { ...(previous ?? {}) }
  Object.entries(next).forEach(([key, value]) => {
    if (value === undefined) return
    if (key === 'profile' && value && result.profile) result.profile = merge(result.profile, value)
    else result[key] = value
  })
  return result
}

/**
 * All app data comes from the backend API (backend/README.md). Views read it through the getters below and
 * change it through the actions, which call the API and then reload what changed.
 */
export const usePlatformStore = defineStore('platform', () => {
  const db = reactive(emptyDb())
  const toasts = ref([])
  const ready = ref(false)
  
  function toast(text, variant = 'success') {
    const id = uid('toast')
    toasts.value.push({ id, text, variant })
    setTimeout(() => {
      toasts.value = toasts.value.filter((t) => t.id !== id)
    }, 4000)
  }

  // ---------- Lookups ----------
  const userById = (id) => db.users.find((u) => u.id === id) ?? null
  const currentUser = computed(() => userById(db.currentUserId))
  const mentorshipById = (id) => db.mentorships.find((m) => m.id === id) ?? null
  const sessionById = (id) => db.sessions.find((s) => s.id === id) ?? null
  const endRequestById = (id) => db.end_requests.find((r) => r.id === id) ?? null

  // Admin tables: every mentor and mentee account (unfinished sign-ups excluded by the backend).
  const mentors = computed(() => db.adminUsers.filter((u) => u.role === 'MENTOR'))
  const mentees = computed(() => db.adminUsers.filter((u) => u.role === 'MENTEE'))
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
  // The backend doesn't list a mentee's own admin requests, so this is known once they ask (or are told they already did).
  const openStalledForMentee = () => (db.askedAdmin ? { status: 'OPEN' } : null)

  const hasCapacity = (mentor) => activeMentorshipsForMentor(mentor.id).length < (mentor.profile?.capacity ?? 0)
  // Verified mentors with a free slot, from the directory the backend ranks for this mentee.
  const availableMentors = computed(() => db.directory.map((entry) => userById(entry.id)).filter(Boolean))

  const sortBySchedule = (a, b) => new Date(a.scheduled_at) - new Date(b.scheduled_at)
  const sessionsForMentee = (menteeId) => db.sessions.filter((s) => s.mentee_id === menteeId).sort(sortBySchedule)
  const sessionsForMentor = (mentorId) => db.sessions.filter((s) => s.mentor_id === mentorId).sort(sortBySchedule)
  const upcomingOf = (sessions) => sessions.filter((s) => s.status === 'SCHEDULED')
  const historyOf = (sessions) => sessions.filter((s) => ['COMPLETED', 'CANCELLED'].includes(s.status)).reverse()

  const sessionMentee = (session) => userById(session.mentee_id)
  const sessionMentor = (session) => userById(session.mentor_id)

  const pendingEndRequest = (mentorshipId) =>
    db.end_requests.find((r) => r.mentorship_id === mentorshipId && r.status === 'PENDING') ?? null

  const openEscalations = (type) => db.escalations.filter((e) => e.type === type && e.status === 'OPEN')

  const notificationsFor = () => db.notifications

  function recommendedMentors() {
    return db.directory
      .map((entry) => ({ mentor: userById(entry.id), percent: entry.match_percent }))
      .filter((entry) => entry.mentor)
  }

  // Counts for a chart on a Monday-based week grid, oldest week first.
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

  // ---------- Loading data ----------
  function mentorCardUser(card, extra = {}) {
    return {
      id: card.id,
      full_name: card.full_name,
      photo: card.photo,
      role: 'MENTOR',
      status: 'VERIFIED',
      has_capacity: card.has_capacity,
      profile: { ...card.profile, ...extra },
    }
  }

  function menteeCardUser(card, extra = {}) {
    return {
      id: card.id,
      full_name: card.full_name,
      photo: card.photo,
      role: 'MENTEE',
      status: 'VERIFIED',
      profile: { ...card.profile, ...extra },
    }
  }

  async function loadParticipant(me) {
    const isMentee = me.role === 'MENTEE'
    const [matches, requests, sessions, endRequests, chats, notifications, directory] = await concurrentTasks([
      () => api.get('/me/mentorships'),
      () => api.get('/mentorship-requests'),
      () => api.get('/sessions'),
      () => api.get('/end-requests'),
      () => api.get('/chats'),
      () => api.get('/notifications'),
      () => isMentee ? api.get('/mentors') : Promise.resolve([]),
    ])

    const users = new Map()
    const put = (user) => user?.id && users.set(user.id, merge(users.get(user.id), user))
    const mentorships = new Map()
    const putMentorship = (m) => mentorships.set(m.id, merge(mentorships.get(m.id), m))

    directory.forEach((card) => put(mentorCardUser(card)))
    requests.forEach((r) => {
      put(mentorCardUser(r.mentor))
      put(menteeCardUser(r.mentee))
      putMentorship({
        id: r.id, mentee_id: r.mentee.id, mentor_id: r.mentor.id, status: r.status,
        message: r.message, requested_at: r.requested_at, started_at: null, ended_at: null, assigned_by: null,
      })
    })
    sessions.forEach((s) => {
      put({ id: s.mentee_id, full_name: s.mentee_name, role: 'MENTEE' })
      put({ id: s.mentor_id, full_name: s.mentor_name, role: 'MENTOR' })
      if (!mentorships.has(s.mentorship_id)) {
        putMentorship({ id: s.mentorship_id, mentee_id: s.mentee_id, mentor_id: s.mentor_id, status: 'ENDED' })
      }
    })
    chats.forEach((c) => {
      put({ id: c.partner_id, full_name: c.partner_name, photo: c.partner_photo, role: isMentee ? 'MENTOR' : 'MENTEE' })
      putMentorship({
        id: c.mentorship_id,
        mentee_id: isMentee ? me.id : c.partner_id,
        mentor_id: isMentee ? c.partner_id : me.id,
        status: c.status,
      })
    })
    // Active matches last: they carry contact details and the true status.
    matches.forEach((m) => {
      if (isMentee) {
        put(mentorCardUser(m.mentor, { profile_url: m.contact.profile_url }))
        put({ id: m.mentor.id, email: m.contact.email })
      } else {
        put(menteeCardUser(m.mentee, { roll_number: m.contact.roll_number }))
        put({ id: m.mentee.id, email: m.contact.email })
      }
      putMentorship({
        id: m.id, mentee_id: m.mentee.id, mentor_id: m.mentor.id, status: 'ACTIVE',
        started_at: m.started_at, assigned_by: m.assigned_by_admin ? 'admin' : null,
      })
    })
    put(me)

    return {
      users: [...users.values()],
      mentorships: [...mentorships.values()],
      sessions,
      end_requests: endRequests,
      conversations: chats,
      notifications,
      directory: directory.map((card) => ({ id: card.id, match_percent: card.match_percent })),
      escalations: [],
      adminUsers: [],
      overview: null,
      analytics: null,
    }
  }

  async function loadAdmin(me) {
    const [mentorRows, menteeRows, overview, analytics, escalations, notifications] = await concurrentTasks([
      () => api.get('/admin/users', { role: 'MENTOR' }),
      () => api.get('/admin/users', { role: 'MENTEE' }),
      () => api.get('/admin/overview'),
      () => api.get('/admin/analytics'),
      () => api.get('/admin/escalations'),
      () => api.get('/notifications'),
    ])
    const users = new Map()
    const put = (user) => user?.id && users.set(user.id, merge(users.get(user.id), user))
    escalations.forEach((e) => put(e.mentee))
    ;[...mentorRows, ...menteeRows].forEach(put)
    put(me)
    return {
      users: [...users.values()],
      adminUsers: [...mentorRows, ...menteeRows],
      overview,
      analytics,
      escalations: escalations.map((e) => ({ ...e, mentee_id: e.mentee.id })),
      notifications,
      mentorships: [],
      sessions: [],
      end_requests: [],
      conversations: [],
      directory: [],
    }
  }

  let loadCounter = 0

  /** Reload everything the current user's screens show. Errors other than an expired login are reported once. */
  async function refresh({ quiet = false, userOverride = null } = {}) {
    if (!getToken()) return
    const run = ++loadCounter
    try {
      const me = userOverride ?? await api.get('/auth/me')
      let data
      if (me.role === 'ADMIN') data = await loadAdmin(me)
      else if (me.status === 'VERIFIED') data = await loadParticipant(me)
      else data = { ...emptyDb(), users: [me], notifications: await api.get('/notifications') }
      if (run !== loadCounter || !getToken()) return // a newer load or a logout overtook this one
      const { currentUserId, messages, askedAdmin } = db
      Object.assign(db, emptyDb(), data, { currentUserId: me.id, messages, askedAdmin })
      if (currentUserId && currentUserId !== me.id) db.messages = []
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) return
      if (!quiet) toast(error.message, 'warning')
    }
  }

  let pollTimer = null
  function startPolling() {
    stopPolling()
    pollTimer = setInterval(() => {
      if (document.visibilityState === 'visible') refresh({ quiet: true })
    }, POLL_MS)
  }
  function stopPolling() {
    clearInterval(pollTimer)
    pollTimer = null
  }

  let initPromise = null
  /** On first load: restore a saved login, if there is one. */
  function init() {
    if (!initPromise) {
      initPromise = (async () => {
        if (getToken()) {
          await refresh()
          if (db.currentUserId) startPolling()
        }
        ready.value = true
      })()
    }
    return initPromise
  }

  // Runs an action: shows the backend's message on failure, reloads the data on success.
  async function run(action, success, variant = 'success') {
    try {
      const result = await action()
      await refresh({ quiet: true })
      if (success) toast(typeof success === 'function' ? success(result) : success, variant)
      return result ?? true
    } catch (error) {
      toast(error.message, 'warning')
      return null
    }
  }

  // ---------- Auth ----------
  function homeRoute(user = currentUser.value) {
    if (!user) return '/login'
    return { MENTEE: '/mentee/dashboard', MENTOR: '/mentor/dashboard', ADMIN: '/admin/dashboard' }[user.role]
  }

  async function startSession(tokenOut, remember = false) {
    setToken(tokenOut.access_token, remember)
    Object.assign(db, emptyDb(), {
      currentUserId: tokenOut.user.id,
      users: [tokenOut.user],
    })
    // Navigation should not wait for every dashboard data request. Tunnel deployments can add
    // several seconds per hop; load the dashboard behind a spinner while bootstrap continues.
    void refresh({ quiet: true, userOverride: tokenOut.user })
    startPolling()
  }

  function endSession() {
    stopPolling()
    stopChatPolling()
    clearToken()
    Object.assign(db, emptyDb())
  }

  async function login(email, password, remember = false) {
    try {
      const result = await api.post('/auth/login', { email, password, remember_me: remember }, { auth: false })
      await startSession(result, remember)
      return { ok: true, home: homeRoute(result.user) }
    } catch (error) {
      return { ok: false, error: error.message, code: error.code }
    }
  }

  async function logout() {
    // Clear locally immediately; a stalled tunnel must not keep the UI on a logout request.
    void api.post('/auth/logout').catch(() => {})
    endSession()
  }

  async function changePassword(currentPassword, newPassword) {
    const result = await api.post('/auth/change-password', { current_password: currentPassword, new_password: newPassword })
    setToken(result.access_token)
    db.users = db.users.map((u) => (u.id === result.user.id ? merge(u, result.user) : u))
    toast('Password updated.')
    return result
  }

  // Mentee sign-up, step 1: details and student ID; emails a code. Throws ApiError for the form to show.
  function registerMentee({ email, full_name, roll_number, password, academic_level, primary, secondary, other_description, document }) {
    const form = new FormData()
    Object.entries({ email, full_name, roll_number, password, academic_level, primary }).forEach(([k, v]) => form.append(k, v))
    if (secondary) form.append('secondary', secondary)
    if (other_description) form.append('other_description', other_description)
    form.append('document', document)
    return api.post('/auth/register/mentee', form, { auth: false })
  }

  // Mentee sign-up, step 2: the emailed code. Logs the mentee in.
  async function verifyMenteeEmail(email, code) {
    const result = await api.post('/auth/register/mentee/verify', { email, code }, { auth: false })
    await startSession(result)
    return result
  }

  const resendCode = (email) => api.post('/auth/otp/resend', { email }, { auth: false })
  const sendMentorCode = (email) => api.post('/auth/register/mentor/send-otp', { email }, { auth: false })

  // Mentor sign-up: the profile and the emailed code. Logs the mentor in.
  async function registerMentor(body) {
    const result = await api.post('/auth/register/mentor', body, { auth: false })
    await startSession(result)
    return result
  }

  async function updateProfile(userId, { full_name, photo, profile }) {
    return run(() => api.patch('/me/profile', { full_name, photo, profile }), 'Profile saved.')
  }

  const resubmitForReview = () => run(() => api.post('/me/resubmit'), 'Resubmitted for review.')

  // ---------- Admin: accounts ----------
  const nameOf = (userId) => userById(userId)?.full_name ?? 'The account'
  const loadUserDetail = (userId) => api.get(`/admin/users/${userId}`)

  // The logged-in user's verification documents. Changing them is allowed only while the registration is rejected.
  const loadMyDocuments = () => api.get('/me/documents')
  function uploadDocument(file, documentType) {
    const body = new FormData()
    body.append('file', file)
    if (documentType) body.append('document_type', documentType)
    return api.post('/me/documents', body)
  }
  const deleteDocument = (documentId) => api.delete(`/me/documents/${documentId}`)

async function openDocument(documentId) {
  const tab = window.open('', '_blank')
  try {
    let { url } = await api.get(`/files/documents/${documentId}/link`)
    
    // Fix: Ensure the URL points to the correct deployment environment
    if (url.startsWith('http')) {
      const path = url.replace(/^https?:\/\/localhost:8000/, '')
      if (!path.startsWith('http')) {
        const baseUrl = (import.meta.env.VITE_API_URL || '').replace(/\/api\/?$/, '')
        url = `${baseUrl}${path}`
      }
    }

    if (tab) tab.location.href = url
    else window.location.href = url
  } catch (error) {
    tab?.close()
    toast(error.message, 'warning')
  }
}

  const approveUser = (userId) => {
    const name = nameOf(userId)
    return run(() => api.post(`/admin/users/${userId}/approve`), `${name} approved.`)
  }
  const rejectUser = (userId, { reason, feedback }) => {
    const name = nameOf(userId)
    return run(() => api.post(`/admin/users/${userId}/reject`, { reason, feedback }), `${name} rejected. Feedback sent by email.`, 'warning')
  }
  const restrictUser = (userId, { reason, feedback }) => {
    const name = nameOf(userId)
    return run(() => api.post(`/admin/users/${userId}/restrict`, { reason, feedback }), `${name} restricted. Feedback sent by email.`, 'warning')
  }
  const liftRestriction = (userId) => {
    const name = nameOf(userId)
    return run(() => api.post(`/admin/users/${userId}/lift-restriction`), `Restriction lifted for ${name}.`)
  }

  // ---------- Admin: escalations ----------
  // Verified mentors with a free slot, for assigning a waiting mentee.
  async function loadAvailableMentors() {
    const cards = await api.get('/mentors')
    return cards.map((card) => mentorCardUser(card))
  }

  const assignMentorManually = (escalationId, mentor) =>
    run(() => api.post(`/admin/escalations/${escalationId}/assign`, { mentor_id: mentor.id }), `${mentor.full_name} assigned.`)
  const resolveConflict = (escalationId) =>
    run(() => api.post(`/admin/escalations/${escalationId}/resolve`), 'Conflict resolved. Mentorship closed.')
  const rejectEscalation = (escalationId, { reason, feedback }) =>
    run(() => api.post(`/admin/escalations/${escalationId}/reject`, { reason, feedback }), 'Escalation rejected. Feedback sent.', 'warning')

  // ---------- Mentee ----------
  async function searchMentors({ tags = [], q = '' } = {}) {
    const cards = await api.get('/mentors', { tags, q: q.trim() || undefined })
    cards.forEach((card) => {
      if (!userById(card.id)) db.users.push(mentorCardUser(card))
    })
    return cards.map((card) => ({ mentor: userById(card.id) ?? mentorCardUser(card), percent: card.match_percent }))
  }

  const requestMentor = (_menteeId, mentorId, message) => {
    const name = nameOf(mentorId)
    return run(() => api.post('/mentorship-requests', { mentor_id: mentorId, message }), `Request sent to ${name}.`)
  }
  const withdrawRequest = (requestId) =>
    run(() => api.post(`/mentorship-requests/${requestId}/withdraw`), 'Request withdrawn.', 'warning')

  async function askAdminForMentor(_menteeId, topic, message) {
    try {
      await api.post('/mentorship-requests/ask-admin', { topic, message })
      db.askedAdmin = true
      toast('Request sent to the admin team.')
      await refresh({ quiet: true })
      return true
    } catch (error) {
      if (error.code === 'ALREADY_WAITING') db.askedAdmin = true
      toast(error.message, 'warning')
      return null
    }
  }

  const submitSessionFeedback = (sessionId, sentiment, comment) =>
    run(() => api.post(`/sessions/${sessionId}/feedback`, { sentiment, comment }), 'Thanks for your feedback.')

  // ---------- Mentor ----------
  const acceptRequest = (requestId) => {
    const request = mentorshipById(requestId)
    const name = nameOf(request?.mentee_id)
    return run(() => api.post(`/mentorship-requests/${requestId}/accept`), `You are now mentoring ${name}.`)
  }
  const declineRequest = (requestId) =>
    run(() => api.post(`/mentorship-requests/${requestId}/decline`), 'Request declined.', 'warning')

  const optInForCapacity = () =>
    run(() => api.post('/me/capacity-request/accept'), 'Thanks! You can now take one more mentee.')
  const dismissCapacityPrompt = () => run(() => api.post('/me/capacity-request/decline'))

  const createSession = ({ mentorship_id, topic, scheduled_at, duration_mins, meeting_link, agenda }) =>
    run(() => api.post('/sessions', { mentorship_id, topic, scheduled_at, duration_mins, meeting_link, agenda }), 'Session created.')

  const logSession = (sessionId, { meeting_number, category, notes }) =>
    run(() => api.post(`/sessions/${sessionId}/log`, { meeting_number, category, notes }), 'Meeting log submitted.')

  // ---------- Chat ----------
  const messagesFor = (mentorshipId) => db.messages.filter((m) => m.mentorship_id === mentorshipId)
  const conversationOf = (mentorshipId) => db.conversations.find((c) => c.mentorship_id === mentorshipId)

  const unreadCount = (mentorshipId) => conversationOf(mentorshipId)?.unread ?? 0

  // Chat opens once a pair is matched. After it ends, any earlier messages stay readable.
  function conversationsFor() {
    return db.conversations.map((c) => mentorshipById(c.mentorship_id)).filter(Boolean)
  }

  const chatPartner = (conversation, userId) =>
    userById(conversation.mentor_id === userId ? conversation.mentee_id : conversation.mentor_id)

  const totalUnread = () => db.conversations.reduce((total, c) => total + c.unread, 0)

  function lastMessage(mentorshipId) {
    return messagesFor(mentorshipId).at(-1) ?? conversationOf(mentorshipId)?.last_message ?? null
  }

  // The latest 500 messages, replacing what is shown so read receipts stay current. Returns the new ones.
  async function loadMessages(mentorshipId) {
    const latest = await api.get(`/chats/${mentorshipId}/messages`)
    const shown = messagesFor(mentorshipId)
    const known = new Set(shown.map((m) => m.id))
    const added = latest.filter((m) => !known.has(m.id))
    const changed = added.length || latest.length !== shown.length || latest.some((m, i) => shown[i]?.read !== m.read)
    if (changed) db.messages = [...db.messages.filter((m) => m.mentorship_id !== mentorshipId), ...latest]
    return added
  }

  async function markConversationRead(mentorshipId) {
    const conversation = conversationOf(mentorshipId)
    if (!conversation?.unread) return
    conversation.unread = 0
    try {
      await api.post(`/chats/${mentorshipId}/read`)
    } catch {
      // The next refresh shows the true count.
    }
  }

  const openChats = new Map() // mentorship id -> number of open views
  let chatTimer = null
  function stopChatPolling() {
    clearInterval(chatTimer)
    chatTimer = null
    openChats.clear()
  }

  /** Keep a conversation's messages fresh while a chat view shows it. Returns a function that stops it. */
  function watchConversation(mentorshipId) {
    openChats.set(mentorshipId, (openChats.get(mentorshipId) ?? 0) + 1)
    const tick = () =>
      [...openChats.keys()].forEach((id) =>
        loadMessages(id)
          .then((added) => {
            if (added.some((m) => m.sender_id !== db.currentUserId)) markConversationRead(id)
          })
          .catch(() => {}),
      )
    loadMessages(mentorshipId)
      .then(() => markConversationRead(mentorshipId))
      .catch((error) => toast(error.message, 'warning'))
    if (!chatTimer) chatTimer = setInterval(() => document.visibilityState === 'visible' && tick(), CHAT_POLL_MS)
    return () => {
      const count = (openChats.get(mentorshipId) ?? 1) - 1
      if (count > 0) openChats.set(mentorshipId, count)
      else openChats.delete(mentorshipId)
      if (!openChats.size) {
        clearInterval(chatTimer)
        chatTimer = null
      }
    }
  }

  async function sendMessage(mentorshipId, _senderId, text) {
    try {
      const message = await api.post(`/chats/${mentorshipId}/messages`, { text })
      if (!db.messages.some((m) => m.id === message.id)) db.messages.push(message)
      const conversation = conversationOf(mentorshipId)
      if (conversation) conversation.last_message = message
      return true
    } catch (error) {
      toast(error.message, 'warning')
      return false
    }
  }

  async function markNotificationsRead() {
    if (!db.notifications.some((n) => !n.read)) return
    db.notifications.forEach((n) => {
      n.read = true
    })
    try {
      await api.post('/notifications/read')
    } catch {
      // The next refresh shows the true state.
    }
  }

  // ---------- Ending a mentorship ----------
  function requestEnd(mentorshipId, initiatorId, reason, exit_feedback) {
    const mentorship = mentorshipById(mentorshipId)
    const other = mentorship && (initiatorId === mentorship.mentee_id ? mentorship.mentor_id : mentorship.mentee_id)
    return run(
      () => api.post('/end-requests', { mentorship_id: mentorshipId, reason, exit_feedback }),
      `Request sent. Waiting for ${firstName(nameOf(other))} to confirm.`,
    )
  }

  const withdrawEnd = (requestId) =>
    run(() => api.post(`/end-requests/${requestId}/withdraw`), 'End request withdrawn. Mentorship stays active.')
  const confirmEnd = (requestId, _responderId, feedback) =>
    run(() => api.post(`/end-requests/${requestId}/confirm`, { feedback }), 'Mentorship ended.')
  const disputeEnd = (requestId, _responderId, feedback) =>
    run(() => api.post(`/end-requests/${requestId}/dispute`, { feedback }), 'Dispute raised. An admin will review it.', 'warning')

  return {
    db, toasts, toast, ready, init, refresh,
    currentUser, userById, mentorshipById, sessionById, endRequestById,
    mentors, mentees, manageableMentors, manageableMentees, pendingMentors, pendingMentees,
    activeMentorshipForMentee, activeMentorshipsForMentor, requestsForMentor, openRequestsForMentee, openStalledForMentee,
    hasCapacity, availableMentors, sessionsForMentee, sessionsForMentor, upcomingOf, historyOf,
    sessionMentee, sessionMentor, pendingEndRequest, openEscalations, notificationsFor, markNotificationsRead,
    recommendedMentors, weeklyCounts,
    homeRoute, login, logout, endSession, changePassword, registerMentee, verifyMenteeEmail, resendCode,
    sendMentorCode, registerMentor, updateProfile, resubmitForReview,
    loadUserDetail, openDocument, loadMyDocuments, uploadDocument, deleteDocument, approveUser, rejectUser, restrictUser, liftRestriction,
    loadAvailableMentors, assignMentorManually, resolveConflict, rejectEscalation,
    searchMentors, requestMentor, withdrawRequest, askAdminForMentor, submitSessionFeedback,
    acceptRequest, declineRequest, optInForCapacity, dismissCapacityPrompt, createSession, logSession,
    messagesFor, unreadCount, conversationsFor, chatPartner, totalUnread, lastMessage, watchConversation,
    sendMessage, markConversationRead,
    requestEnd, withdrawEnd, confirmEnd, disputeEnd,
  }
})

/** Wire an expired login to the login page. Called once from main.js. */
export function connectAuthRedirect(store, router) {
  setUnauthorizedHandler(() => {
    if (!store.db.currentUserId) return
    store.endSession()
    store.toast('Your login has expired. Please log in again.', 'warning')
    const current = router.currentRoute.value
    router.push({ name: 'login', query: current.meta.role ? { next: current.fullPath } : {} })
  })
}
