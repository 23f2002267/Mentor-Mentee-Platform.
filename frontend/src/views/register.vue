<script setup>
import { reactive, ref } from 'vue'
import { register, isMobile, TOPICS, COURSES } from '../usermentoring.js'

const props = defineProps({ initialRole: { type: String, default: 'student' } })
const emit = defineEmits(['register', 'login', 'home'])

const role = ref(props.initialRole)
const showPw = ref(false)
const errors = ref({})
const f = reactive({
  firstName: '', lastName: '', email: '', username: '', password: '', confirm: '', mobile: '', terms: false,
  rollNo: '', course: '', topics: [],
  status: 'working', company: '', jobTitle: '', university: '', program: '', years: '', hours: '', bio: '', linkedin: ''
})
const simple = [
  { k: 'firstName', l: 'First name', t: 'text', a: 'given-name' },
  { k: 'lastName', l: 'Last name', t: 'text', a: 'family-name' },
  { k: 'email', l: 'Email', t: 'email', a: 'email' },
  { k: 'username', l: 'Username', t: 'text', a: 'username' },
  { k: 'password', l: 'Password (min 6 characters)', t: 'password', a: 'new-password' },
  { k: 'confirm', l: 'Confirm password', t: 'password', a: 'new-password' },
  { k: 'mobile', l: 'Mobile (10 digits)', t: 'text', a: 'tel' }
]

function setRole(r) { role.value = r; errors.value = {}; f.topics = [] }

function validate() {
  const e = {}
  if (!f.firstName.trim()) e.firstName = 'Enter your first name.'
  if (!f.lastName.trim()) e.lastName = 'Enter your last name.'
  if (!/^\S+@\S+\.\S+$/.test(f.email)) e.email = 'Enter a valid email address.'
  if (!/^[a-zA-Z0-9_.]{3,}$/.test(f.username)) e.username = 'Use at least 3 letters, numbers, dots or underscores.'
  if (f.password.length < 6) e.password = 'Password must be at least 6 characters.'
  if (f.confirm !== f.password) e.confirm = 'Passwords do not match.'
  if (!isMobile(f.mobile)) e.mobile = 'Enter a valid 10-digit Indian mobile number.'
  if (!f.terms) e.terms = 'You must accept the terms.'
  if (role.value === 'student') {
    if (!f.rollNo.trim()) e.rollNo = 'Enter your IITM roll number.'
    if (!f.course) e.course = 'Choose your course level.'
  } else {
    if (f.status === 'working') {
      if (!f.company.trim()) e.company = 'Enter your company.'
      if (!f.jobTitle.trim()) e.jobTitle = 'Enter your job title.'
    } else {
      if (!f.university.trim()) e.university = 'Enter your university.'
      if (!f.program.trim()) e.program = 'Enter your program.'
    }
    if (f.years === '' || Number(f.years) < 0) e.years = 'Enter your years of experience.'
    if (!f.hours.trim()) e.hours = 'Tell us how much time you can give each week.'
    if (!f.topics.length) e.topics = 'Pick at least one topic.'
    if (f.bio.trim().length < 30) e.bio = 'Bio must be at least 30 characters.'
    if (f.linkedin && !/^https?:\/\//i.test(f.linkedin)) e.linkedin = 'LinkedIn link must start with http:// or https://'
  }
  return e
}

function submit() {
  errors.value = validate()
  if (Object.keys(errors.value).length) return
  const base = {
    firstName: f.firstName.trim(), lastName: f.lastName.trim(), email: f.email.trim(), username: f.username.trim(),
    password: f.password, // plain text for demo only; a real backend must hash it
    mobile: f.mobile
  }
  const extra = role.value === 'student'
    ? { rollNo: f.rollNo.trim(), course: f.course, topics: [...f.topics] }
    : {
        occupation: f.status, company: f.company.trim(), jobTitle: f.jobTitle.trim(), university: f.university.trim(), program: f.program.trim(),
        years: Number(f.years), hours: f.hours.trim(), topics: [...f.topics], bio: f.bio.trim(), linkedin: f.linkedin.trim()
      }
  const r = register(role.value, { ...base, ...extra })
  if (!r.ok) { errors.value = r.errors; return }
  emit('register')
}
</script>

<template>
  <div class="auth">
    <aside class="auth-side">
      <div class="logo"><span class="mark">M</span><span>Mentor<em>Connect</em></span></div>
      <div>
        <p class="hand">learn from those who've been there</p>
        <h2>Guidance from IITM BS graduates.</h2>
        <ul><li>Students and mentors are verified by an admin</li><li>Choose the mentor that fits you</li><li>Private chat opens once you are paired</li></ul>
      </div>
      <p class="small" style="color:#aab5d3">© MentorConnect · IITM BS student project</p>
    </aside>
    <div class="card wide">
      <button class="linkbtn small" @click="emit('home')">← Back to home</button>
      <h1 style="margin-top:.6rem">Create your <em class="accent">account</em></h1>
      <div class="tabs" role="group" aria-label="Account type">
        <button class="tab" :class="{ on: role === 'student' }" @click="setRole('student')">Student</button>
        <button class="tab" :class="{ on: role === 'mentor' }" @click="setRole('mentor')">Mentor</button>
      </div>

      <form novalidate @submit.prevent="submit">
        <div class="grid g2">
          <div v-for="s in simple" :key="s.k" class="field">
            <label :for="s.k">{{ s.l }}</label>
            <input :id="s.k" v-model="f[s.k]" :type="s.t === 'password' && showPw ? 'text' : s.t" :autocomplete="s.a" :aria-invalid="!!errors[s.k]" />
            <p v-if="errors[s.k]" class="err" role="alert">{{ errors[s.k] }}</p>
          </div>
        </div>
        <label class="check small" style="margin-bottom:1rem"><input v-model="showPw" type="checkbox" /> Show passwords</label>

        <!-- Student -->
        <template v-if="role === 'student'">
          <div class="grid g2">
            <div class="field">
              <label for="rollNo">IITM roll number</label>
              <input id="rollNo" v-model="f.rollNo" type="text" :aria-invalid="!!errors.rollNo" />
              <p v-if="errors.rollNo" class="err" role="alert">{{ errors.rollNo }}</p>
            </div>
            <div class="field">
              <label for="course">Course level</label>
              <select id="course" v-model="f.course" :aria-invalid="!!errors.course">
                <option value="">Select level</option>
                <option v-for="c in COURSES" :key="c">{{ c }}</option>
              </select>
              <p v-if="errors.course" class="err" role="alert">{{ errors.course }}</p>
            </div>
          </div>
          <div class="field">
            <span class="lbl">Topics you want help with (optional)</span>
            <div class="chips">
              <label v-for="t in TOPICS" :key="t" class="chip" :class="{ on: f.topics.includes(t) }"><input v-model="f.topics" type="checkbox" class="sr" :value="t" />{{ t }}</label>
            </div>
          </div>
        </template>

        <!-- Mentor -->
        <template v-else>
          <div class="field">
            <label for="mstatus">Current status</label>
            <select id="mstatus" v-model="f.status">
              <option value="working">Working professional</option>
              <option value="studies">Higher studies</option>
            </select>
          </div>
          <div class="grid g2">
            <template v-if="f.status === 'working'">
              <div class="field"><label for="company">Company</label><input id="company" v-model="f.company" type="text" :aria-invalid="!!errors.company" /><p v-if="errors.company" class="err" role="alert">{{ errors.company }}</p></div>
              <div class="field"><label for="jobTitle">Job title</label><input id="jobTitle" v-model="f.jobTitle" type="text" :aria-invalid="!!errors.jobTitle" /><p v-if="errors.jobTitle" class="err" role="alert">{{ errors.jobTitle }}</p></div>
            </template>
            <template v-else>
              <div class="field"><label for="university">University</label><input id="university" v-model="f.university" type="text" :aria-invalid="!!errors.university" /><p v-if="errors.university" class="err" role="alert">{{ errors.university }}</p></div>
              <div class="field"><label for="program">Program</label><input id="program" v-model="f.program" type="text" :aria-invalid="!!errors.program" /><p v-if="errors.program" class="err" role="alert">{{ errors.program }}</p></div>
            </template>
            <div class="field"><label for="years">Years of experience</label><input id="years" v-model="f.years" type="number" min="0" :aria-invalid="!!errors.years" /><p v-if="errors.years" class="err" role="alert">{{ errors.years }}</p></div>
            <div class="field"><label for="hours">Time available per week</label><input id="hours" v-model="f.hours" type="text" placeholder="e.g. 2 hours" :aria-invalid="!!errors.hours" /><p v-if="errors.hours" class="err" role="alert">{{ errors.hours }}</p></div>
          </div>
          <div class="field">
            <span class="lbl">Topics you can help with (pick at least one)</span>
            <div class="chips">
              <label v-for="t in TOPICS" :key="t" class="chip" :class="{ on: f.topics.includes(t) }"><input v-model="f.topics" type="checkbox" class="sr" :value="t" />{{ t }}</label>
            </div>
            <p v-if="errors.topics" class="err" role="alert">{{ errors.topics }}</p>
          </div>
          <div class="field">
            <label for="bio">Short bio (30+ characters)</label>
            <textarea id="bio" v-model="f.bio" :aria-invalid="!!errors.bio"></textarea>
            <p v-if="errors.bio" class="err" role="alert">{{ errors.bio }}</p>
          </div>
          <div class="field">
            <label for="linkedin">LinkedIn (optional)</label>
            <input id="linkedin" v-model="f.linkedin" type="text" placeholder="https://linkedin.com/in/…" :aria-invalid="!!errors.linkedin" />
            <p v-if="errors.linkedin" class="err" role="alert">{{ errors.linkedin }}</p>
          </div>
        </template>

        <label class="check" style="margin-bottom:.3rem"><input v-model="f.terms" type="checkbox" /> I accept the terms and conditions</label>
        <p v-if="errors.terms" class="err" role="alert">{{ errors.terms }}</p>

        <button class="btn primary" type="submit" style="margin-top:1rem">Create account <span class="arr">→</span></button>
      </form>
      <p class="small muted" style="margin-top:1rem">Already registered? <button class="linkbtn" @click="emit('login')">Log in</button></p>
    </div>
  </div>
</template>