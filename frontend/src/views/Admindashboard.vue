<script setup>
import { ref, computed } from 'vue'
import { db, findUser, fullName, fmtDate, mentorHeadline, setStatus, adminRemove, meetingCount, markFeedbackReviewed, getMatch } from '../usermentoring.js'
import DashShell from './DashShell.vue'
import ProfileCard from './ProfileCard.vue'

const props = defineProps({ userId: String })
const emit = defineEmits(['logout'])

const items = [
  { key: 'overview', label: 'Overview' }, { key: 'verification', label: 'Verification' },
  { key: 'pairings', label: 'Pairings' }, { key: 'participation', label: 'Participation' }, { key: 'feedback', label: 'Feedback' }
]
const section = ref('overview')
const statusFilter = ref('')
const user = computed(() => findUser('admin', props.userId))

const pendingStudents = computed(() => db.students.filter((s) => s.status === 'pending'))
const pendingMentors = computed(() => db.mentors.filter((s) => s.status === 'pending'))
const pairings = computed(() => db.matches.filter((m) => !statusFilter.value || m.status === statusFilter.value).slice().sort((a, b) => b.createdAt - a.createdAt))
const stats = computed(() => [
  { n: db.students.filter((s) => s.status === 'approved').length, l: 'Approved students' },
  { n: db.mentors.filter((s) => s.status === 'approved').length, l: 'Approved mentors' },
  { n: pendingStudents.value.length + pendingMentors.value.length, l: 'Pending verification' },
  { n: db.matches.filter((m) => m.status === 'approved').length, l: 'Active pairings' },
  { n: db.matches.filter((m) => m.status === 'proposed').length, l: 'Open requests' },
  { n: db.feedback.filter((f) => !f.reviewed).length, l: 'Feedback to review' }
])

const studentName = (m) => fullName(findUser('student', m.studentId))
const mentorName = (m) => fullName(findUser('mentor', m.mentorId))
const badge = (s) => ({ approved: 'b-ok', proposed: 'b-warn', declined: 'b-bad', cancelled: 'b-bad' }[s] || 'b-info')
const label = (s) => ({ proposed: 'pending request', approved: 'paired' }[s] || s)

function details(u, role) {
  return role === 'student'
    ? [['Roll no', u.rollNo], ['Course', u.course], ['Mobile', u.mobile], ['Topics', u.topics.join(', ') || 'None']]
    : [['Now', mentorHeadline(u)], ['Experience', `${u.years} years`], ['Time per week', u.hours], ['Topics', u.topics.join(', ')], ['Bio', u.bio], ['LinkedIn', u.linkedin || 'Not given'], ['Mobile', u.mobile]]
}
function remove(m) {
  if (confirm(`Remove the pairing between ${studentName(m)} and ${mentorName(m)}?`)) adminRemove(m.id)
}
const isActive = (id) => ['proposed', 'approved'].includes(getMatch(id)?.status)

const mentorRows = computed(() => db.mentors.filter((m) => m.status === 'approved').map((m) => {
  const ms = db.matches.filter((x) => x.mentorId === m.id)
  return { id: m.id, name: fullName(m), available: m.available, active: ms.filter((x) => x.status === 'approved').length, total: ms.filter((x) => x.status === 'approved' || x.status === 'cancelled').length, meetings: ms.reduce((a, x) => a + meetingCount(x.id), 0) }
}))
const studentRows = computed(() => db.students.filter((s) => s.status === 'approved').map((s) => {
  const ms = db.matches.filter((x) => x.studentId === s.id)
  const cur = ms.find((x) => ['proposed', 'approved'].includes(x.status))
  return { id: s.id, name: fullName(s), course: s.course, mentor: cur ? `${mentorName(cur)} (${label(cur.status)})` : 'None', meetings: ms.reduce((a, x) => a + meetingCount(x.id), 0), fb: db.feedback.filter((f) => f.userId === s.id).length }
}))
</script>

<template>
  <DashShell role="admin" :items="items" :active="section" :name="user.firstName" uid="admin" @select="section = $event" @logout="emit('logout')">
    <!-- Overview -->
    <section v-if="section === 'overview'" class="split">
      <div class="stack">
        <div class="grid g3">
          <div v-for="s in stats" :key="s.l" class="card stat"><b>{{ s.n }}</b><span>{{ s.l }}</span></div>
        </div>
        <div v-if="pendingStudents.length + pendingMentors.length" class="alert warn">
          {{ pendingStudents.length }} student(s) and {{ pendingMentors.length }} mentor(s) are waiting for verification.
          <button class="linkbtn" @click="section = 'verification'">Review now</button>
        </div>
        <p v-else class="empty">Nobody is waiting for verification.</p>
      </div>
      <ProfileCard :user="user" role="admin" />
    </section>

    <!-- Verification -->
    <section v-if="section === 'verification'" class="stack">
      <h2>Pending students ({{ pendingStudents.length }})</h2>
      <p v-if="!pendingStudents.length" class="empty">No pending students.</p>
      <div v-for="s in pendingStudents" :key="s.id" class="card">
        <div class="row between"><h3>{{ fullName(s) }} <span class="muted small">{{ s.email }}</span></h3>
          <div class="row"><button class="btn ok sm" @click="setStatus('student', s.id, 'approved')">Approve</button><button class="btn danger sm" @click="setStatus('student', s.id, 'rejected')">Reject</button></div></div>
        <p v-for="d in details(s, 'student')" :key="d[0]" class="small"><strong>{{ d[0] }}:</strong> {{ d[1] }}</p>
      </div>

      <h2 style="margin-top:1.5rem">Pending mentors ({{ pendingMentors.length }})</h2>
      <p v-if="!pendingMentors.length" class="empty">No pending mentors.</p>
      <div v-for="s in pendingMentors" :key="s.id" class="card">
        <div class="row between"><h3>{{ fullName(s) }} <span class="muted small">{{ s.email }}</span></h3>
          <div class="row"><button class="btn ok sm" @click="setStatus('mentor', s.id, 'approved')">Approve</button><button class="btn danger sm" @click="setStatus('mentor', s.id, 'rejected')">Reject</button></div></div>
        <p v-for="d in details(s, 'mentor')" :key="d[0]" class="small"><strong>{{ d[0] }}:</strong> {{ d[1] }}</p>
      </div>
    </section>

    <!-- Pairings -->
    <section v-if="section === 'pairings'" class="stack">
      <div class="row between">
        <h2>All requests and pairings</h2>
        <select v-model="statusFilter" aria-label="Filter by status" style="width:auto">
          <option value="">All statuses</option><option value="proposed">Pending request</option><option value="approved">Paired</option><option value="declined">Declined</option><option value="cancelled">Cancelled</option>
        </select>
      </div>
      <p v-if="!pairings.length" class="empty">No requests yet.</p>
      <div v-else class="card tbl-wrap">
        <table class="tbl">
          <thead><tr><th>Student</th><th>Mentor</th><th>Status</th><th>Meetings</th><th>Updated</th><th></th></tr></thead>
          <tbody>
            <tr v-for="m in pairings" :key="m.id">
              <td>{{ studentName(m) }}</td><td>{{ mentorName(m) }}</td>
              <td><span class="badge" :class="badge(m.status)">{{ label(m.status) }}</span></td>
              <td>{{ meetingCount(m.id) }}</td><td>{{ fmtDate(m.updatedAt) }}</td>
              <td><button v-if="isActive(m.id)" class="btn danger sm" @click="remove(m)">{{ m.status === 'approved' ? 'Remove' : 'Cancel' }}</button></td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Participation -->
    <section v-if="section === 'participation'" class="stack">
      <h2>Mentors</h2>
      <p v-if="!mentorRows.length" class="empty">No approved mentors yet.</p>
      <div v-else class="card tbl-wrap"><table class="tbl">
        <thead><tr><th>Mentor</th><th>Availability</th><th>Active mentees</th><th>Total mentees</th><th>Meetings reported</th></tr></thead>
        <tbody><tr v-for="r in mentorRows" :key="r.id"><td>{{ r.name }}</td><td>{{ r.available ? 'Available' : 'Off' }}</td><td>{{ r.active }}</td><td>{{ r.total }}</td><td>{{ r.meetings }}</td></tr></tbody>
      </table></div>
      <h2 style="margin-top:1.5rem">Students</h2>
      <p v-if="!studentRows.length" class="empty">No approved students yet.</p>
      <div v-else class="card tbl-wrap"><table class="tbl">
        <thead><tr><th>Student</th><th>Course</th><th>Mentor</th><th>Meetings reported</th><th>Feedback sent</th></tr></thead>
        <tbody><tr v-for="r in studentRows" :key="r.id"><td>{{ r.name }}</td><td>{{ r.course }}</td><td>{{ r.mentor }}</td><td>{{ r.meetings }}</td><td>{{ r.fb }}</td></tr></tbody>
      </table></div>
    </section>

    <!-- Feedback -->
    <section v-if="section === 'feedback'" class="stack">
      <h2>Feedback and concerns</h2>
      <p v-if="!db.feedback.length" class="empty">No feedback yet.</p>
      <div v-for="f in db.feedback" :key="f.id" class="card">
        <div class="row between">
          <div class="row"><strong>{{ fullName(findUser(f.role, f.userId)) }}</strong><span class="tag">{{ f.role }}</span>
            <span class="badge" :class="f.concern ? 'b-bad' : 'b-info'">{{ f.concern ? 'Concern' : 'Feedback' }}</span>
            <span class="badge" :class="f.reviewed ? 'b-ok' : 'b-warn'">{{ f.reviewed ? 'Reviewed' : 'New' }}</span></div>
          <span class="muted small">{{ fmtDate(f.ts) }}</span>
        </div>
        <p class="small muted" v-if="getMatch(f.matchId)">Pairing: {{ studentName(getMatch(f.matchId)) }} and {{ mentorName(getMatch(f.matchId)) }}</p>
        <p style="margin:.6rem 0">{{ f.text }}</p>
        <div class="row">
          <button v-if="!f.reviewed" class="btn sm" @click="markFeedbackReviewed(f.id)">Mark reviewed</button>
          <button v-if="isActive(f.matchId)" class="btn danger sm" @click="remove(getMatch(f.matchId))">Remove pairing</button>
        </div>
      </div>
    </section>
  </DashShell>
</template>