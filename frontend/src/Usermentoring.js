// MentorConnect store: ALL data reads, writes and rules live here.
// Pages never touch localStorage directly.
import { reactive, watch } from 'vue'

const KEY = 'mentorconnect_db_v1'
const SESSION_KEY = 'mentorconnect_session_v1'

export const TOPICS = ['Course choices', 'Projects and coding', 'Internships', 'Resume review', 'Interview prep', 'Higher studies', 'Study plans']
export const COURSES = ['Foundation', 'Diploma', 'Degree']

const emptyDb = () => ({ students: [], mentors: [], admins: [], matches: [], messages: [], feedback: [], reports: [], log: [] })
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8)
const norm = (s) => (s || '').trim().toLowerCase()
const lists = { student: 'students', mentor: 'mentors', admin: 'admins' }

function load() {
  try {
    const raw = localStorage.getItem(KEY)
    if (raw) return { ...emptyDb(), ...JSON.parse(raw) }
  } catch (e) { /* ignore corrupt data */ }
  return emptyDb()
}

export const db = reactive(load())

// The ONLY seeded record: default admin.
// NOTE: passwords are stored as plain text because this is a demo.
// A real backend MUST hash passwords (e.g. bcrypt/argon2) and never store them in the browser.
if (!db.admins.length) {
  db.admins.push({
    id: 'admin-1', firstName: 'Admin', lastName: '', email: 'admin@iitm.ac.in',
    username: 'admin', password: 'admin123', role: 'admin', status: 'approved', createdAt: Date.now()
  })
}

// Auto-save on every change; sync from other tabs via the "storage" event.
let syncing = false
const save = () => localStorage.setItem(KEY, JSON.stringify(db))
save()
watch(db, () => { if (!syncing) save() }, { deep: true, flush: 'sync' })
window.addEventListener('storage', (e) => {
  if (e.key !== KEY || !e.newValue) return
  syncing = true
  const next = { ...emptyDb(), ...JSON.parse(e.newValue) }
  Object.keys(emptyDb()).forEach((k) => { db[k] = next[k] })
  syncing = false
})

/* ---------- helpers ---------- */
export const findUser = (role, id) => db[lists[role]]?.find((u) => u.id === id) || null
export const fullName = (u) => (u ? `${u.firstName} ${u.lastName || ''}`.trim() : 'Unknown')
export const fmtDate = (ts) => new Date(ts).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
export const isMobile = (v) => /^[6-9]\d{9}$/.test(v)
export const mentorHeadline = (m) =>
  m.occupation === 'working' ? `${m.jobTitle} at ${m.company}` : `${m.program}, ${m.university}`

function addLog(text, to) { db.log.unshift({ id: uid(), ts: Date.now(), text, to, read: false }) }

/* ---------- session ---------- */
export function saveSession(role, id, remember) {
  clearSession()
  ;(remember ? localStorage : sessionStorage).setItem(SESSION_KEY, JSON.stringify({ role, id }))
}
export function loadSession() {
  try { return JSON.parse(localStorage.getItem(SESSION_KEY) || sessionStorage.getItem(SESSION_KEY) || 'null') } catch (e) { return null }
}
export function clearSession() {
  localStorage.removeItem(SESSION_KEY)
  sessionStorage.removeItem(SESSION_KEY)
}

/* ---------- accounts ---------- */
export function register(role, data) {
  const errors = {}
  const all = [...db.students, ...db.mentors, ...db.admins]
  if (all.some((u) => norm(u.email) === norm(data.email))) errors.email = 'This email is already registered.'
  if (all.some((u) => norm(u.username) === norm(data.username))) errors.username = 'This username is already taken.'
  if (Object.keys(errors).length) return { ok: false, errors }
  const user = { ...data, id: uid(), role, status: 'pending', createdAt: Date.now() }
  if (role === 'mentor') { user.available = true; user.share = { email: true, mobile: false, linkedin: true } }
  db[lists[role]].push(user)
  addLog(`New ${role} registered: ${fullName(user)}`, 'admin')
  return { ok: true, user }
}

export function authenticate(identifier, password) {
  const id = norm(identifier)
  const u = [...db.admins, ...db.mentors, ...db.students].find((x) => norm(x.email) === id || norm(x.username) === id)
  if (!u || u.password !== password) return { ok: false, type: 'invalid', message: 'Incorrect username/email or password.' }
  if (u.status === 'pending') return { ok: false, type: 'pending', message: 'Your account is under verification by the admin.' }
  if (u.status === 'rejected') return { ok: false, type: 'rejected', message: 'Your registration was not approved.' }
  return { ok: true, role: u.role, id: u.id }
}

export function setStatus(role, id, status) {
  const u = findUser(role, id)
  if (!u) return
  u.status = status
  addLog(status === 'approved' ? 'Your account was approved. Welcome!' : 'Your registration was not approved.', id)
}

export function updateProfile(role, id, patch) {
  const u = findUser(role, id)
  if (u) Object.assign(u, patch)
}

export const approvedMentors = () => db.mentors.filter((m) => m.status === 'approved')
export function setAvailability(mentorId, value) { updateProfile('mentor', mentorId, { available: value }) }

/* ---------- matches ---------- */
export const activeMatchOfStudent = (sid) =>
  db.matches.find((m) => m.studentId === sid && (m.status === 'proposed' || m.status === 'approved')) || null
export const getMatch = (id) => db.matches.find((m) => m.id === id) || null

export function sendRequest(studentId, mentorId, message) {
  const s = findUser('student', studentId)
  const m = findUser('mentor', mentorId)
  if (!s || s.status !== 'approved') return { ok: false, message: 'Your account is not approved.' }
  if (activeMatchOfStudent(studentId)) return { ok: false, message: 'You already have a pending request or an active mentor.' }
  if (!m || m.status !== 'approved' || !m.available) return { ok: false, message: 'This mentor is not available right now.' }
  db.matches.push({ id: uid(), studentId, mentorId, status: 'proposed', message, createdAt: Date.now(), updatedAt: Date.now() })
  addLog(`${fullName(s)} sent you a mentorship request.`, mentorId)
  addLog(`New mentorship request: ${fullName(s)} to ${fullName(m)}`, 'admin')
  return { ok: true }
}

export function cancelRequest(matchId, studentId) {
  const m = getMatch(matchId)
  if (!m || m.studentId !== studentId || m.status !== 'proposed') return { ok: false }
  m.status = 'cancelled'; m.updatedAt = Date.now()
  addLog(`${fullName(findUser('student', studentId))} cancelled their request.`, m.mentorId)
  return { ok: true }
}

export function mentorRespond(matchId, mentorId, approve) {
  const m = getMatch(matchId)
  if (!m || m.mentorId !== mentorId || m.status !== 'proposed') return { ok: false }
  m.status = approve ? 'approved' : 'declined'; m.updatedAt = Date.now()
  const mentor = fullName(findUser('mentor', mentorId))
  addLog(approve ? `${mentor} accepted your request. You are now paired!` : `${mentor} declined your request.`, m.studentId)
  if (approve) addLog(`New pairing: ${fullName(findUser('student', m.studentId))} and ${mentor}`, 'admin')
  return { ok: true }
}

export function adminRemove(matchId) {
  const m = getMatch(matchId)
  if (!m || !['proposed', 'approved'].includes(m.status)) return { ok: false }
  m.status = 'cancelled'; m.updatedAt = Date.now()
  addLog('The admin ended your pairing.', m.studentId)
  addLog('The admin ended your pairing.', m.mentorId)
  return { ok: true }
}

/* ---------- chat ---------- */
export const messagesFor = (matchId) => db.messages.filter((x) => x.matchId === matchId).sort((a, b) => a.ts - b.ts)

export function sendMessage(matchId, fromRole, fromId, text) {
  const m = getMatch(matchId)
  if (!m || m.status !== 'approved') return { ok: false }
  db.messages.push({ id: uid(), matchId, fromRole, fromId, text, ts: Date.now() })
  addLog(`New chat message from ${fullName(findUser(fromRole, fromId))}`, fromRole === 'student' ? m.mentorId : m.studentId)
  return { ok: true }
}

/* ---------- contact details (only what the mentor chose to share, only when paired) ---------- */
export function visibleContacts(matchId) {
  const m = getMatch(matchId)
  if (!m || m.status !== 'approved') return []
  const mentor = findUser('mentor', m.mentorId)
  const s = mentor.share || {}
  const out = []
  if (s.email) out.push({ label: 'Email', value: mentor.email })
  if (s.mobile) out.push({ label: 'Mobile', value: mentor.mobile })
  if (s.linkedin && mentor.linkedin) out.push({ label: 'LinkedIn', value: mentor.linkedin })
  return out
}

/* ---------- meetings ---------- */
export function reportMeeting(matchId, role, userId, count, note) {
  const m = getMatch(matchId)
  if (!m || m.status !== 'approved') return { ok: false }
  db.reports.push({ id: uid(), matchId, role, userId, count: Number(count), note, ts: Date.now() })
  return { ok: true }
}
export function meetingSummary(matchId) {
  const last = (role) => db.reports.filter((r) => r.matchId === matchId && r.role === role).sort((a, b) => b.ts - a.ts)[0]
  return { student: last('student')?.count ?? null, mentor: last('mentor')?.count ?? null }
}
export const meetingCount = (matchId) => {
  const s = meetingSummary(matchId)
  return Math.max(s.student || 0, s.mentor || 0)
}
export const reportsFor = (matchId) => db.reports.filter((r) => r.matchId === matchId).sort((a, b) => b.ts - a.ts)

/* ---------- feedback / concerns (text only, no ratings) ---------- */
export function sendFeedback(matchId, role, userId, text, concern) {
  const m = getMatch(matchId)
  if (!m || m.status !== 'approved') return { ok: false }
  db.feedback.unshift({ id: uid(), matchId, role, userId, text, concern: !!concern, reviewed: false, ts: Date.now() })
  addLog(`${concern ? 'Concern' : 'Feedback'} from ${fullName(findUser(role, userId))}`, 'admin')
  return { ok: true }
}
export function markFeedbackReviewed(id) {
  const f = db.feedback.find((x) => x.id === id)
  if (f) f.reviewed = true
}
export const feedbackBy = (userId) => db.feedback.filter((f) => f.userId === userId)

/* ---------- notifications ---------- */
export const notificationsFor = (to) => db.log.filter((l) => l.to === to)
export function markRead(to) { db.log.forEach((l) => { if (l.to === to) l.read = true }) }