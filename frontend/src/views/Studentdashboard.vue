<script setup>
import { ref, reactive, computed } from 'vue'
import { db, findUser, fullName, fmtDate, mentorHeadline, approvedMentors, activeMatchOfStudent, sendRequest, cancelRequest, visibleContacts, updateProfile, isMobile, TOPICS, COURSES, reportMeeting, meetingSummary, reportsFor, sendFeedback, feedbackBy } from '../usermentoring.js'
import DashShell from './DashShell.vue'
import ProfileCard from './ProfileCard.vue'
import ChatBoard from './ChatBoard.vue'

const props = defineProps({ userId: String })
const emit = defineEmits(['logout'])

const items = [
  { key: 'overview', label: 'Overview' }, { key: 'profile', label: 'Profile update' }, { key: 'mentors', label: 'Mentors' },
  { key: 'mymentor', label: 'My mentor' }, { key: 'chat', label: 'Chat board' }, { key: 'feedback', label: 'Feedback' }
]
const section = ref('overview')
const user = computed(() => findUser('student', props.userId))
const match = computed(() => activeMatchOfStudent(props.userId))
const mentor = computed(() => (match.value ? findUser('mentor', match.value.mentorId) : null))
const paired = computed(() => match.value?.status === 'approved')
const meOf = computed(() => ({ role: 'student', id: props.userId }))
const chatOpen = ref(false)

/* ---- profile ---- */
const u0 = user.value
const form = reactive({ firstName: u0.firstName, lastName: u0.lastName, mobile: u0.mobile, rollNo: u0.rollNo, course: u0.course, topics: [...u0.topics] })
const pErr = ref({})
const saved = ref(false)
function saveProfile() {
  const e = {}
  if (!form.firstName.trim()) e.firstName = 'Required.'
  if (!form.lastName.trim()) e.lastName = 'Required.'
  if (!isMobile(form.mobile)) e.mobile = 'Enter a valid 10-digit Indian mobile number.'
  if (!form.rollNo.trim()) e.rollNo = 'Required.'
  pErr.value = e
  saved.value = false
  if (Object.keys(e).length) return
  updateProfile('student', props.userId, { ...form, topics: [...form.topics] })
  saved.value = true
}

/* ---- browse mentors ---- */
const filter = ref('')
const list = computed(() => approvedMentors().filter((m) => !filter.value || m.topics.includes(filter.value)))
const target = ref(null)
const reqMsg = ref('')
const reqErr = ref('')
const notice = ref('')
function openReq(m) { target.value = m; reqMsg.value = ''; reqErr.value = '' }
function submitReq() {
  if (reqMsg.value.trim().length < 10) { reqErr.value = 'Please write at least 10 characters.'; return }
  const r = sendRequest(props.userId, target.value.id, reqMsg.value.trim())
  if (!r.ok) { reqErr.value = r.message; return }
  target.value = null
  notice.value = 'Request sent. You can follow it under My mentor.'
  section.value = 'mymentor'
}
const canRequest = (m) => !match.value && m.available

/* ---- meetings ---- */
const count = ref('')
const note = ref('')
const rMsg = ref('')
function report() {
  if (count.value === '' || Number(count.value) < 0) { rMsg.value = 'Enter the total number of meetings.'; return }
  reportMeeting(match.value.id, 'student', props.userId, count.value, note.value.trim())
  count.value = ''; note.value = ''; rMsg.value = 'Meeting count reported.'
}

/* ---- feedback ---- */
const fbText = ref('')
const fbConcern = ref(false)
const fbMsg = ref('')
function sendFb() {
  if (fbText.value.trim().length < 5) { fbMsg.value = 'Please write a little more.'; return }
  sendFeedback(match.value.id, 'student', props.userId, fbText.value.trim(), fbConcern.value)
  fbText.value = ''; fbConcern.value = false; fbMsg.value = 'Sent to the admin.'
}
</script>

<template>
  <DashShell role="student" :items="items" :active="section" :name="user.firstName" :uid="userId" @select="section = $event" @logout="emit('logout')">
    <!-- Overview -->
    <section v-if="section === 'overview'" class="split">
      <div class="stack">
        <div class="card">
          <h2>Your mentorship</h2>
          <template v-if="!match">
            <p class="muted">You don't have a mentor yet.</p>
            <button class="btn primary" style="margin-top:.8rem" @click="section = 'mentors'">Browse mentors <span class="arr">→</span></button>
          </template>
          <template v-else-if="match.status === 'proposed'">
            <p><span class="badge b-warn">Request pending</span></p>
            <p style="margin-top:.5rem">Waiting for {{ fullName(mentor) }} to respond.</p>
          </template>
          <template v-else>
            <p><span class="badge b-ok">Paired</span></p>
            <p style="margin-top:.5rem">You are paired with <strong>{{ fullName(mentor) }}</strong>. Meetings reported: {{ Math.max(meetingSummary(match.id).student || 0, meetingSummary(match.id).mentor || 0) }}.</p>
          </template>
        </div>
        <div class="card"><h3>Your details</h3><p class="small">{{ user.course }} · Roll {{ user.rollNo }}</p>
          <p v-if="user.topics.length" class="chips" style="margin-top:.5rem"><span v-for="t in user.topics" :key="t" class="tag">{{ t }}</span></p></div>
      </div>
      <ProfileCard :user="user" role="student" />
    </section>

    <!-- Profile -->
    <section v-if="section === 'profile'" class="card">
      <h2>Profile update</h2>
      <form novalidate @submit.prevent="saveProfile">
        <div class="grid g2">
          <div class="field"><label for="fn">First name</label><input id="fn" v-model="form.firstName" type="text" :aria-invalid="!!pErr.firstName" /><p v-if="pErr.firstName" class="err">{{ pErr.firstName }}</p></div>
          <div class="field"><label for="ln">Last name</label><input id="ln" v-model="form.lastName" type="text" :aria-invalid="!!pErr.lastName" /><p v-if="pErr.lastName" class="err">{{ pErr.lastName }}</p></div>
          <div class="field"><label for="mb">Mobile</label><input id="mb" v-model="form.mobile" type="text" :aria-invalid="!!pErr.mobile" /><p v-if="pErr.mobile" class="err">{{ pErr.mobile }}</p></div>
          <div class="field"><label for="rl">Roll number</label><input id="rl" v-model="form.rollNo" type="text" :aria-invalid="!!pErr.rollNo" /><p v-if="pErr.rollNo" class="err">{{ pErr.rollNo }}</p></div>
          <div class="field"><label for="cs">Course level</label><select id="cs" v-model="form.course"><option v-for="c in COURSES" :key="c">{{ c }}</option></select></div>
        </div>
        <div class="field"><span class="lbl">Topics I want help with</span>
          <div class="chips"><label v-for="t in TOPICS" :key="t" class="chip" :class="{ on: form.topics.includes(t) }"><input v-model="form.topics" type="checkbox" class="sr" :value="t" />{{ t }}</label></div></div>
        <p v-if="saved" class="alert ok" role="status">Profile saved.</p>
        <button class="btn primary" type="submit">Save changes <span class="arr">→</span></button>
      </form>
    </section>

    <!-- Mentors -->
    <section v-if="section === 'mentors'" class="stack">
      <h2>Mentors</h2>
      <p v-if="match" class="alert warn">You already have {{ match.status === 'proposed' ? 'a pending request' : 'an active mentor' }}, so new requests are turned off.</p>
      <div class="chips" role="group" aria-label="Filter by topic">
        <button class="chip" :class="{ on: !filter }" @click="filter = ''">All</button>
        <button v-for="t in TOPICS" :key="t" class="chip" :class="{ on: filter === t }" @click="filter = t">{{ t }}</button>
      </div>
      <p v-if="!list.length" class="empty">No approved mentors match this topic yet.</p>
      <div class="grid g2">
        <article v-for="m in list" :key="m.id" class="card">
          <div class="row between"><h3>{{ fullName(m) }}</h3><span class="badge" :class="m.available ? 'b-ok' : 'b-warn'">{{ m.available ? 'Available' : 'Not available' }}</span></div>
          <p class="muted small">{{ mentorHeadline(m) }} · {{ m.years }} yrs · {{ m.hours }}/week</p>
          <p class="small" style="margin:.5rem 0">{{ m.bio }}</p>
          <p class="chips" style="margin-bottom:.8rem"><span v-for="t in m.topics" :key="t" class="tag">{{ t }}</span></p>
          <button class="btn primary sm" :disabled="!canRequest(m)" @click="openReq(m)">Send request <span class="arr">→</span></button>
        </article>
      </div>
    </section>

    <!-- My mentor -->
    <section v-if="section === 'mymentor'" class="stack">
      <h2>My mentor</h2>
      <p v-if="notice" class="alert ok" role="status">{{ notice }}</p>
      <p v-if="!match" class="empty">You don't have a mentor yet. Open the Mentors section to send a request.</p>

      <div v-else class="card">
        <div class="row between"><h3>{{ fullName(mentor) }}</h3><span class="badge" :class="paired ? 'b-ok' : 'b-warn'">{{ paired ? 'Paired' : 'Request pending' }}</span></div>
        <p class="muted small">{{ mentorHeadline(mentor) }} · {{ mentor.years }} yrs experience</p>
        <p class="small" style="margin:.5rem 0">{{ mentor.bio }}</p>
        <p class="small"><strong>Your request:</strong> {{ match.message }}</p>
        <button v-if="!paired" class="btn danger sm" style="margin-top:.8rem" @click="cancelRequest(match.id, userId)">Cancel request</button>
      </div>

      <div v-if="match" class="card">
        <h3>Contact details</h3>
        <p v-if="!paired" class="muted small">🔒 Locked until the mentor approves your request.</p>
        <template v-else>
          <p v-for="c in visibleContacts(match.id)" :key="c.label" class="small"><strong>{{ c.label }}:</strong> {{ c.value }}</p>
          <p v-if="!visibleContacts(match.id).length" class="muted small">Your mentor has not chosen to share contact details. Use the chat instead.</p>
        </template>
      </div>

      <div v-if="paired" class="card stack">
        <h3>Report meetings</h3>
        <p class="small">Reported: you {{ meetingSummary(match.id).student ?? '–' }}, mentor {{ meetingSummary(match.id).mentor ?? '–' }}</p>
        <form class="grid g2" @submit.prevent="report">
          <div class="field"><label for="rc">Total meetings so far</label><input id="rc" v-model="count" type="number" min="0" /></div>
          <div class="field"><label for="rn">Note (optional)</label><input id="rn" v-model="note" type="text" /></div>
          <div><button class="btn primary sm" type="submit">Report meetings</button> <span class="small muted" role="status">{{ rMsg }}</span></div>
        </form>
        <div v-if="reportsFor(match.id).length" class="mini-list">
          <div v-for="r in reportsFor(match.id)" :key="r.id" class="small">{{ r.role }} reported <strong>{{ r.count }}</strong> · {{ fmtDate(r.ts) }}<span v-if="r.note"> · {{ r.note }}</span></div>
        </div>
      </div>
    </section>

    <!-- Chat -->
    <section v-if="section === 'chat'" class="stack">
      <h2>Chat board</h2>
      <ChatBoard :match-id="match ? match.id : ''" :me="meOf" />
    </section>

    <!-- Feedback -->
    <section v-if="section === 'feedback'" class="stack">
      <h2>Feedback</h2>
      <p v-if="!paired" class="empty">Feedback opens once your mentorship request is approved.</p>
      <form v-else class="card" @submit.prevent="sendFb">
        <p class="muted small" style="margin-bottom:.8rem">Written feedback goes to the admin. No ratings.</p>
        <div class="field"><label for="ft">Your feedback</label><textarea id="ft" v-model="fbText"></textarea></div>
        <label class="check" style="margin-bottom:1rem"><input v-model="fbConcern" type="checkbox" /> This is a concern for the admin</label>
        <p v-if="fbMsg" class="alert ok" role="status">{{ fbMsg }}</p>
        <button class="btn primary" type="submit">Send to admin <span class="arr">→</span></button>
      </form>
      <div v-if="feedbackBy(userId).length" class="card mini-list">
        <h3>Sent</h3>
        <div v-for="f in feedbackBy(userId)" :key="f.id" class="small"><span class="badge" :class="f.concern ? 'b-bad' : 'b-info'">{{ f.concern ? 'Concern' : 'Feedback' }}</span> {{ f.text }} <span class="muted">· {{ fmtDate(f.ts) }}</span></div>
      </div>
    </section>

    <!-- Request modal -->
    <div v-if="target" class="overlay" @keydown.esc="target = null">
      <form class="modal" role="dialog" aria-modal="true" aria-labelledby="rt" @submit.prevent="submitReq">
        <h3 id="rt">Request {{ fullName(target) }}</h3>
        <div class="field" style="margin-top:.8rem"><label for="rm">What do you need help with? (max 200 characters)</label><textarea id="rm" v-model="reqMsg" maxlength="200" autofocus></textarea><p v-if="reqErr" class="err" role="alert">{{ reqErr }}</p></div>
        <div class="row" style="justify-content:flex-end"><button class="btn" type="button" @click="target = null">Cancel</button><button class="btn primary" type="submit">Send request</button></div>
      </form>
    </div>

    <template #chat>
      <button class="fab" aria-label="Open chat" :aria-expanded="chatOpen" @click="chatOpen = !chatOpen"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg></button>
      <div v-if="chatOpen" class="chatpop" role="dialog" aria-label="Chat">
        <div class="chatpop-head"><span>Chat</span><button aria-label="Close chat" @click="chatOpen = false">×</button></div>
        <div style="flex:1;min-height:0"><ChatBoard :match-id="match ? match.id : ''" :me="meOf" compact /></div>
      </div>
    </template>
  </DashShell>
</template>