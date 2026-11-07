<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import OtpInput from '@/components/OtpInput.vue'
import { useCountdown } from '@/composables/useCountdown'
import { demoAccounts } from '@/data/seed'
import { usePlatformStore } from '@/stores/platform'

const store = usePlatformStore()
const route = useRoute()
const router = useRouter()

const highlights = [
  { icon: 'bi-calendar-check', text: 'See your match and upcoming sessions' },
  { icon: 'bi-chat-dots', text: 'Message your mentor or mentee' },
  { icon: 'bi-pencil-square', text: 'Share feedback in your own words' },
]
const demoGroups = ['Mentee', 'Mentor', 'Admin'].map((name) => ({
  name,
  accounts: demoAccounts.filter((account) => account.group === name),
}))

const mode = ref('password')
const email = ref(route.query.email ?? '')
const password = ref('')
const showPassword = ref(false)
const remember = ref(false)
const otp = ref('')
const otpSent = ref(false)
const attempted = ref(false)
const error = ref('')
const resend = useCountdown()

const emailValid = computed(() => /^\S+@\S+\.\S+$/.test(email.value.trim()))

function switchMode(next) {
  mode.value = next
  attempted.value = false
  error.value = ''
}

function sendOtp() {
  attempted.value = true
  if (!emailValid.value) return
  otpSent.value = true
  attempted.value = false
  resend.start()
  store.toast('Demo mode: any 6 digits will work as the code.')
}

function finishLogin(address) {
  const result = store.login(address)
  if (!result.ok) {
    error.value = result.error
    return
  }
  const next = route.query.next
  router.push(typeof next === 'string' && next.startsWith('/') ? next : result.home)
}

function submit() {
  attempted.value = true
  error.value = ''
  if (!emailValid.value) return
  if (mode.value === 'password' && !password.value) return
  if (mode.value === 'otp' && (!otpSent.value || otp.value.length !== 6)) return
  finishLogin(email.value)
}
</script>

<template>
  <div class="login-page">
    <aside class="login-aside maroon-dots">
      <div class="login-aside-content">
        <p class="aside-eyebrow">IITM BS mentoring</p>
        <h2 class="aside-title">Good guidance starts with the right conversation.</h2>
        <ul class="aside-list">
          <li v-for="item in highlights" :key="item.text">
            <i class="bi" :class="item.icon" aria-hidden="true"></i>{{ item.text }}
          </li>
        </ul>
      </div>
      <p class="aside-note">For students and alumni of the IITM BS Degree in Data Science and Applications</p>
    </aside>

    <div class="login-main">
      <div class="login-form-wrap">
        <h1 class="login-title">Log in to your account</h1>
        <p class="text-secondary mb-4">One login for students, alumni mentors and admins. Your email decides which dashboard opens.</p>

        <div class="mode-switch" role="group" aria-label="How do you want to log in?">
          <button type="button" :class="{ active: mode === 'password' }" :aria-pressed="mode === 'password'" @click="switchMode('password')">
            Password
          </button>
          <button type="button" :class="{ active: mode === 'otp' }" :aria-pressed="mode === 'otp'" @click="switchMode('otp')">
            One-time code
          </button>
        </div>

        <form novalidate @submit.prevent="submit">
          <div class="mb-3">
            <label class="form-label" for="login-email">Email</label>
            <div class="input-group has-validation">
              <span class="input-group-text bg-white"><i class="bi bi-envelope" aria-hidden="true"></i></span>
              <input
                id="login-email"
                v-model="email"
                type="email"
                autocomplete="username"
                class="form-control"
                :class="{ 'is-invalid': attempted && !emailValid }"
                placeholder="e.g. 21f1000123@ds.study.iitm.ac.in"
                aria-describedby="login-email-hint"
              />
              <button v-if="mode === 'otp'" type="button" class="btn btn-outline-primary" :disabled="resend.running.value" @click="sendOtp">
                Send OTP
              </button>
              <div class="invalid-feedback">Enter a valid email address.</div>
            </div>
            <div id="login-email-hint" class="field-hint">
              Students use @ds.study.iitm.ac.in. Alumni use their registered alumni email. Admins use their staff email.
            </div>
          </div>

          <template v-if="mode === 'password'">
            <div class="mb-2">
              <label class="form-label" for="login-password">Password</label>
              <div class="input-group has-validation">
                <span class="input-group-text bg-white"><i class="bi bi-lock" aria-hidden="true"></i></span>
                <input
                  id="login-password"
                  v-model="password"
                  :type="showPassword ? 'text' : 'password'"
                  autocomplete="current-password"
                  class="form-control"
                  :class="{ 'is-invalid': attempted && !password }"
                />
                <button type="button" class="btn btn-neutral" :aria-label="showPassword ? 'Hide password' : 'Show password'" @click="showPassword = !showPassword">
                  <i class="bi" :class="showPassword ? 'bi-eye-slash' : 'bi-eye'" aria-hidden="true"></i>
                </button>
                <div class="invalid-feedback">Enter your password.</div>
              </div>
            </div>
            <div class="d-flex justify-content-between align-items-center mb-4 small">
              <div class="form-check mb-0">
                <input id="remember" v-model="remember" class="form-check-input" type="checkbox" />
                <label class="form-check-label" for="remember">Remember me</label>
              </div>
              <a href="#" @click.prevent="switchMode('otp')">Forgot password?</a>
            </div>
          </template>

          <div v-else class="mb-4">
            <label class="form-label">Enter 6-digit code</label>
            <OtpInput v-model="otp" :invalid="attempted && otpSent && otp.length !== 6" />
            <p class="small text-secondary mt-2 mb-0">
              <template v-if="!otpSent">Press "Send OTP" to get a code.</template>
              <template v-else-if="resend.running.value">Code sent. Resend in {{ resend.label.value }}</template>
              <template v-else>Didn't get it? <a href="#" @click.prevent="sendOtp">Resend code</a></template>
            </p>
            <div v-if="attempted && !otpSent" class="text-danger small mt-1">Send yourself a code first.</div>
            <div v-else-if="attempted && otp.length !== 6" class="text-danger small mt-1">Enter all 6 digits.</div>
          </div>

          <div v-if="error" class="notice notice-danger small mb-3" role="alert">{{ error }}</div>

          <button type="submit" class="btn btn-primary btn-lg w-100">
            {{ mode === 'password' ? 'Log in' : 'Verify and log in' }}
          </button>
        </form>

        <p class="small text-secondary mt-3 mb-0">
          <i class="bi bi-info-circle" aria-hidden="true"></i>
          Accounts still under admin review log in to a read-only "Account Under Review" screen.
        </p>

        <p class="text-center mt-4 mb-0">
          New here? <RouterLink to="/register/mentee">Register as a student</RouterLink>
          or <RouterLink to="/register/mentor">join as a mentor</RouterLink>
        </p>

        <details class="demo-panel">
          <summary>
            <span><i class="bi bi-person-gear" aria-hidden="true"></i> Try a demo account</span>
            <i class="bi bi-chevron-down demo-chevron" aria-hidden="true"></i>
          </summary>
          <p class="small text-secondary mt-2 mb-2">This build uses dummy data. Pick an account to log in right away. Any password or 6-digit code also works.</p>
          <div v-for="group in demoGroups" :key="group.name" class="mt-2">
            <div class="demo-group">{{ group.name }}</div>
            <button
              v-for="account in group.accounts"
              :key="account.email"
              type="button"
              class="demo-account"
              @click="finishLogin(account.email)"
            >
              {{ account.label }}
              <i class="bi bi-arrow-right" aria-hidden="true"></i>
            </button>
          </div>
        </details>
      </div>
    </div>
  </div>
</template>

<style scoped>
.login-page { display: grid; grid-template-columns: minmax(320px, 5fr) 7fr; min-height: calc(100vh - 61px); }

.login-aside { position: relative; overflow: hidden; display: flex; flex-direction: column; justify-content: space-between; gap: 2rem; padding: 3.5rem; color: #fff; }
.login-aside::before { content: ''; position: absolute; left: -110px; bottom: -130px; width: 420px; height: 420px; border-radius: 50%; background: rgba(163, 29, 51, 0.75); }
.login-aside > * { position: relative; }
.aside-eyebrow { color: #ffb3b3; font-weight: 700; font-size: 0.85rem; margin-bottom: 0.75rem; }
.aside-title { font-size: clamp(1.7rem, 2.6vw, 2.35rem); line-height: 1.2; margin-bottom: 1.75rem; color: #fff; text-wrap: balance; }
.aside-list { list-style: none; padding: 0; margin: 0; }
.aside-list li { display: flex; align-items: center; gap: 0.7rem; margin-bottom: 0.85rem; }
.aside-list i { display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; width: 2.1rem; height: 2.1rem; border-radius: 0.5rem; background: rgba(255, 255, 255, 0.14); }
.aside-note { margin: 0; font-size: 0.82rem; color: #f3dfe0; }

.login-main { display: flex; justify-content: center; padding: 3rem 1.5rem; }
.login-form-wrap { width: 100%; max-width: 440px; margin: auto 0; }
.login-title { font-size: 1.7rem; font-weight: 700; margin-bottom: 0.4rem; }

.mode-switch { display: grid; grid-template-columns: 1fr 1fr; gap: 0.25rem; padding: 0.25rem; margin-bottom: 1.4rem; background: #efefef; border-radius: 0.6rem; }
.mode-switch button { padding: 0.45rem; border: 0; border-radius: 0.45rem; background: none; color: #444; font-size: 0.9rem; font-weight: 500; }
.mode-switch button.active { background: #fff; color: var(--brand); font-weight: 600; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.16); }
.mode-switch button:focus-visible { outline: 2px solid var(--brand); outline-offset: 1px; }

.demo-panel { margin-top: 1.75rem; padding: 0.75rem 1rem; border: 1px solid var(--line); border-radius: 0.6rem; background: var(--surface-muted); }
.demo-panel summary { display: flex; justify-content: space-between; align-items: center; font-size: 0.88rem; font-weight: 600; cursor: pointer; list-style: none; }
.demo-panel summary::-webkit-details-marker { display: none; }
.demo-chevron { transition: transform 0.15s; }
.demo-panel[open] .demo-chevron { transform: rotate(180deg); }
.demo-group { font-size: 0.75rem; font-weight: 700; color: #555; margin-bottom: 0.2rem; }
.demo-account { display: flex; justify-content: space-between; align-items: center; gap: 0.75rem; width: 100%; margin-bottom: 0.3rem; padding: 0.4rem 0.6rem; border: 1px solid var(--line); border-radius: 0.4rem; background: #fff; color: inherit; font-size: 0.82rem; text-align: left; }
.demo-account:hover, .demo-account:focus-visible { border-color: var(--brand); color: var(--brand); outline: none; }

@media (prefers-reduced-motion: reduce) {
  .demo-chevron { transition: none; }
}

@media (max-width: 991.98px) {
  .login-page { grid-template-columns: minmax(0, 1fr); min-height: 0; }
  .login-aside { display: none; }
  .login-main { padding: 2rem 1rem; }
}
</style>
