<script setup>
import { ref, reactive, computed } from 'vue'
import { db, findUser, fullName, fmtDate, mentorRespond, setAvailability, updateProfile, isMobile, TOPICS, reportMeeting, meetingSummary, reportsFor, sendFeedback, feedbackBy } from '../usermentoring.js'
import DashShell from './DashShell.vue'
import ProfileCard from './ProfileCard.vue'
import ChatBoard from './ChatBoard.vue'

const props = defineProps({ userId: String })
const emit = defineEmits(['logout'])

const items = [
  { key: 'overview', label: 'Overview' }, { key: 'profile', label: 'Profile' }, { key: 'requests', label: 'Match requests' },
  { key: 'mentees', label: 'My mentees' }, { key: 'chat', label: 'Chat board' }, { key: 'feedback', label: 'Feedback' }
]
const section = ref('overview')
const user = computed(() => findUser('mentor', props.userId))
const requests = computed(() => db.matches.filter((m) => m.mentorId === props.userId && m.status === 'proposed'))
const mentees = computed(() => db.matches.filter((m) => m.mentorId === props.userId && m.status === 'approved'))
const sname = (m) => fullName(findUser('student', m.studentId))
const meOf = computed(() => ({ role: 'mentor', id: props.userId }))

/* ---- profile form ---- */
const u0 = user.value
const form = reactive({
  firstName: u0.firstName, lastName: u0.lastName, mobile: u0.mobile, occupation: u0.occupation,
  company: u0.company, jobTitle: u0.jobTitle, university: u0.university, program: u0.program,
  years: u0.years, hours: u0.hours, topics: [...u0.topics], bio: u0.bio, linkedin: u0.linkedin, share: { ...u0.share }
})
const pErr = ref({})
const saved = ref(false)
function saveProfile() {
  const e = {}
  if (!form.firstName.trim()) e.firstName = 'Required.'
  if (!isMobile(form.mobile)) e.mobile = 'Enter a valid 10-digit Indian mobile number.'
  if (!form.topics.length) e.topics = 'Pick at least one topic.'
  if (form.bio.trim().length < 30) e.bio = 'Bio must be at least 30 characters.'
  if (form.linkedin && !/^https?:\/\//i.test(form.linkedin)) e.linkedin = 'Link must start with http:// or https://'
  pErr.value = e
  saved.value = false
  if (Object.keys(e).length) return
  updateProfile('mentor', props.userId, { ...form, years: Number(form.years), topics: [...form.topics], share: { ...form.share } })
  saved.value = true
}

/* ---- mentees: meeting reports ---- */
const selId = ref('')
const selected = computed(() => mentees.value.find((m) => m.id === selId.value) || mentees.value[0] || null)
const count = ref('')
const note = ref('')
const rMsg = ref('')
function report() {
  if (!selected.value || count.value === '' || Number(count.value) < 0) { rMsg.value = 'Enter the total number of meetings.'; return }
  reportMeeting(selected.value.id, 'mentor', props.userId, count.value, note.value.trim())
  count.value = ''; note.value = ''; rMsg.value = 'Meeting count reported.'
}

/* ---- chat + feedback pickers ---- */
const chatSel = ref('')
const chatId = computed(() => mentees.value.find((m) => m.id === chatSel.value)?.id || mentees.value[0]?.id || '')
const chatOpen = ref(false)
const fbSel = ref('')
const fbId = computed(() => mentees.value.find((m) => m.id === fbSel.value)?.id || mentees.value[0]?.id || '')
const fbText = ref('')
const fbConcern = ref(false)
const fbMsg = ref('')
function sendFb() {
  if (fbText.value.trim().length < 5) { fbMsg.value = 'Please write a little more.'; return }
  sendFeedback(fbId.value, 'mentor', props.userId, fbText.value.trim(), fbConcern.value)
  fbText.value = ''; fbConcern.value = false; fbMsg.value = 'Sent to the admin.'
}
</script>

<template>
  <DashShell role="mentor" :items="items" :active="section" :name="user.firstName" :uid="userId" @select="section = $event" @logout="emit('logout')">
    <!-- Overview -->
    <section v-if="section === 'overview'" class="split">
      <div class="stack">
        <div class="grid g3">
          <div class="card stat"><b>{{ mentees.length }}</b><span>Active mentees</span></div>
          <div class="card stat"><b>{{ requests.length }}</b><span>New requests</span></div>
          <div class="card stat"><b>{{ user.topics.length }}</b><span>Topics offered</span></div>
        </div>
        <div class="card row between">
          <div><h3>Available for new mentees</h3><p class="muted small">Students can only send requests when this is on.</p></div>
          <label class="check"><input type="checkbox" role="switch" :checked="user.available" @change="setAvailability(userId, $event.target.checked)" /> {{ user.available ? 'On' : 'Off' }}</label>
        </div>
        <div v-if="requests.length" class="alert warn">You have {{ requests.length }} request(s) waiting. <button class="linkbtn" @click="section = 'requests'">Review</button></div>
      </div>
      <ProfileCard :user="user" role="mentor" />
    </section>

    <!-- Profile -->
    <section v-if="section === 'profile'" class="card">
      <h2>Profile</h2>
      <form novalidate @submit.prevent="saveProfile">
        <div class="grid g2">
          <div class="field"><label for="fn">First name</label><input id="fn" v-model="form.firstName" type="text" :aria-invalid="!!pErr.firstName" /><p v-if="pErr.firstName" class="err">{{ pErr.firstName }}</p></div>
          <div class="field"><label for="ln">Last name</label><input id="ln" v-model="form.lastName" type="text" /></div>
          <div class="field"><label for="mb">Mobile</label><input id="mb" v-model="form.mobile" type="text" :aria-invalid="!!pErr.mobile" /><p v-if="pErr.mobile" class="err">{{ pErr.mobile }}</p></div>
          <div class="field"><label for="oc">Current status</label><select id="oc" v-model="form.occupation"><option value="working">Working professional</option><option value="studies">Higher studies</option></select></div>
          <template v-if="form.occupation === 'working'">
            <div class="field"><label for="co">Company</label><input id="co" v-model="form.company" type="text" /></div>
            <div class="field"><label for="jt">Job title</label><input id="jt" v-model="form.jobTitle" type="text" /></div>
          </template>
          <template v-else>
            <div class="field"><label for="un">University</label><input id="un" v-model="form.university" type="text" /></div>
            <div class="field"><label for="pr">Program</label><input id="pr" v-model="form.program" type="text" /></div>
          </template>
          <div class="field"><label for="yr">Years of experience</label><input id="yr" v-model="form.years" type="number" min="0" /></div>
          <div class="field"><label for="hr">Time per week</label><input id="hr" v-model="form.hours" type="text" /></div>
        </div>
        <div class="field">
          <span class="lbl">Topics I can help with</span>
          <div class="chips"><label v-for="t in TOPICS" :key="t" class="chip" :class="{ on: form.topics.includes(t) }"><input v-model="form.topics" type="checkbox" class="sr" :value="t" />{{ t }}</label></div>
          <p v-if="pErr.topics" class="err">{{ pErr.topics }}</p>
        </div>
        <div class="field"><label for="bi">Bio</label><textarea id="bi" v-model="form.bio" :aria-invalid="!!pErr.bio"></textarea><p v-if="pErr.bio" class="err">{{ pErr.bio }}</p></div>
        <div class="field"><label for="li">LinkedIn</label><input id="li" v-model="form.linkedin" type="text" :aria-invalid="!!pErr.linkedin" /><p v-if="pErr.linkedin" class="err">{{ pErr.linkedin }}</p></div>

        <fieldset style="border:1.5px solid var(--line);border-radius:12px;margin-bottom:1rem">
          <legend class="lbl">Contact details to share with paired students</legend>
          <div class="row">
            <label class="check"><input v-model="form.share.email" type="checkbox" /> Email</label>
            <label class="check"><input v-model="form.share.mobile" type="checkbox" /> Mobile</label>
            <label class="check"><input v-model="form.share.linkedin" type="checkbox" /> LinkedIn</label>
          </div>
        </fieldset>
        <label class="check" style="margin-bottom:1rem"><input type="checkbox" role="switch" :checked="user.available" @change="setAvailability(userId, $event.target.checked)" /> Available for new mentees</label>

        <p v-if="saved" class="alert ok" role="status">Profile saved.</p>
        <button class="btn primary" type="submit">Save changes <span class="arr">→</span></button>
      </form>
    </section>

    <!-- Requests -->
    <section v-if="section === 'requests'" class="stack">
      <h2>Match requests</h2>
      <p v-if="!requests.length" class="empty">No pending requests.</p>
      <div v-for="m in requests" :key="m.id" class="card">
        <div class="row between">
          <div>
            <h3>{{ sname(m) }}</h3>
            <p class="muted small">{{ findUser('student', m.studentId).course }} · Roll {{ findUser('student', m.studentId).rollNo }} · {{ fmtDate(m.createdAt) }}</p>
          </div>
          <div class="row"><button class="btn ok sm" @click="mentorRespond(m.id, userId, true)">Approve</button><button class="btn danger sm" @click="mentorRespond(m.id, userId, false)">Decline</button></div>
        </div>
        <p style="margin-top:.6rem">“{{ m.message }}”</p>
        <p v-if="findUser('student', m.studentId).topics.length" class="chips" style="margin-top:.5rem"><span v-for="t in findUser('student', m.studentId).topics" :key="t" class="tag">{{ t }}</span></p>
      </div>
    </section>

    <!-- Mentees -->
    <section v-if="section === 'mentees'">
      <h2>My mentees</h2>
      <p v-if="!mentees.length" class="empty">No paired mentees yet. Approve a request to get started.</p>
      <div v-else class="split" style="grid-template-columns:240px 1fr">
        <div class="stack">
          <button v-for="m in mentees" :key="m.id" class="btn block" :class="{ primary: selected && selected.id === m.id }" style="justify-content:flex-start" @click="selId = m.id">{{ sname(m) }}</button>
        </div>
        <div v-if="selected" class="card stack">
          <h3>{{ sname(selected) }}</h3>
          <p class="small"><strong>Course:</strong> {{ findUser('student', selected.studentId).course }} · <strong>Roll:</strong> {{ findUser('student', selected.studentId).rollNo }}</p>
          <p class="small"><strong>Request:</strong> {{ selected.message }}</p>
          <p class="small"><strong>Meetings reported:</strong> you {{ meetingSummary(selected.id).mentor ?? '–' }}, student {{ meetingSummary(selected.id).student ?? '–' }}</p>
          <form class="grid g2" @submit.prevent="report">
            <div class="field"><label for="rc">Total meetings so far</label><input id="rc" v-model="count" type="number" min="0" /></div>
            <div class="field"><label for="rn">Note (optional)</label><input id="rn" v-model="note" type="text" /></div>
            <div><button class="btn primary sm" type="submit">Report meetings</button> <span class="small muted" role="status">{{ rMsg }}</span></div>
          </form>
          <div v-if="reportsFor(selected.id).length" class="mini-list">
            <div v-for="r in reportsFor(selected.id)" :key="r.id" class="small">{{ r.role }} reported <strong>{{ r.count }}</strong> · {{ fmtDate(r.ts) }}<span v-if="r.note"> · {{ r.note }}</span></div>
          </div>
        </div>
      </div>
    </section>

    <!-- Chat -->
    <section v-if="section === 'chat'" class="stack">
      <h2>Chat board</h2>
      <p v-if="!mentees.length" class="empty">Chat opens once you have an approved mentee.</p>
      <template v-else>
        <select v-model="chatSel" aria-label="Choose mentee" style="max-width:300px"><option v-for="m in mentees" :key="m.id" :value="m.id">{{ sname(m) }}</option></select>
        <ChatBoard :match-id="chatId" :me="meOf" />
      </template>
    </section>

    <!-- Feedback -->
    <section v-if="section === 'feedback'" class="stack">
      <h2>Feedback</h2>
      <p v-if="!mentees.length" class="empty">Feedback opens once you have an approved mentee.</p>
      <form v-else class="card" @submit.prevent="sendFb">
        <p class="muted small" style="margin-bottom:.8rem">Written feedback goes to the admin. No ratings.</p>
        <div class="field"><label for="fs">About</label><select id="fs" v-model="fbSel"><option v-for="m in mentees" :key="m.id" :value="m.id">{{ sname(m) }}</option></select></div>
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

    <template #chat>
      <button class="fab" aria-label="Open chat" :aria-expanded="chatOpen" @click="chatOpen = !chatOpen"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z"/></svg></button>
      <div v-if="chatOpen" class="chatpop" role="dialog" aria-label="Chat">
        <div class="chatpop-head"><span>Chat</span><button aria-label="Close chat" @click="chatOpen = false">×</button></div>
        <div v-if="mentees.length > 1" style="padding:.5rem"><select v-model="chatSel" aria-label="Choose mentee"><option v-for="m in mentees" :key="m.id" :value="m.id">{{ sname(m) }}</option></select></div>
        <div style="flex:1;min-height:0"><ChatBoard :match-id="chatId" :me="meOf" compact /></div>
      </div>
    </template>
  </DashShell>
</template>