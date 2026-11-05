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

function submit() {
  attempted.value = true
  error.value = ''
  if (!emailValid.value) return
  if (mode.value === 'password' && !password.value) return
  if (mode.value === 'otp' && (!otpSent.value || otp.value.length !== 6)) return

  const result = store.login(email.value)
  if (!result.ok) {
    error.value = result.error
    return
  }
  const next = route.query.next
  router.push(typeof next === 'string' && next.startsWith('/') ? next : result.home)
}

function useDemo(account) {
  email.value = account.email
  password.value = 'demo1234'
  mode.value = 'password'
  attempted.value = false
  error.value = ''
}
</script>

<template>
  <div class="container py-4" style="max-width: 980px">
    <h1 class="h3 mb-1">Log in to your account</h1>
    <p class="text-secondary">One login for students, alumni mentors and admins. Your email decides which dashboard opens.</p>

    <div class="row g-4">
      <div class="col-md-6">
        <form class="border rounded-3 p-4 h-100" novalidate @submit.prevent="submit">
          <div class="mb-3">
            <label class="form-label" for="login-email">Email</label>
            <div class="d-flex gap-2">
              <input
                id="login-email"
                v-model="email"
                type="email"
                autocomplete="username"
                class="form-control"
                :class="{ 'is-invalid': attempted && !emailValid }"
                placeholder="21f1000123@ds.study.iitm.ac.in"
              />
              <button v-if="mode === 'otp'" type="button" class="btn btn-outline-primary text-nowrap" :disabled="resend.running.value" @click="sendOtp">
                Send OTP
              </button>
            </div>
            <div v-if="attempted && !emailValid" class="text-danger small mt-1">Enter a valid email address.</div>
          </div>

          <template v-if="mode === 'password'">
            <div class="mb-2">
              <label class="form-label" for="login-password">Password</label>
              <div class="input-group">
                <input
                  id="login-password"
                  v-model="password"
                  :type="showPassword ? 'text' : 'password'"
                  autocomplete="current-password"
                  class="form-control"
                  :class="{ 'is-invalid': attempted && !password }"
                />
                <button type="button" class="btn btn-neutral" @click="showPassword = !showPassword">
                  {{ showPassword ? 'Hide' : 'Show' }}
                </button>
              </div>
              <div v-if="attempted && !password" class="text-danger small mt-1">Enter your password.</div>
            </div>
            <div class="d-flex justify-content-between align-items-center mb-3 small">
              <div class="form-check mb-0">
                <input id="remember" v-model="remember" class="form-check-input" type="checkbox" />
                <label class="form-check-label" for="remember">Remember me</label>
              </div>
              <a href="#" @click.prevent="switchMode('otp')">Forgot password?</a>
            </div>
          </template>

          <template v-else>
            <div class="mb-2">
              <label class="form-label">Enter 6-digit code</label>
              <OtpInput v-model="otp" :invalid="attempted && otpSent && otp.length !== 6" />
            </div>
            <p class="small text-secondary mb-3">
              <template v-if="!otpSent">Press "Send OTP" to get a code.</template>
              <template v-else-if="resend.running.value">Code sent. Resend in {{ resend.label.value }}</template>
              <template v-else>Didn't get it? <a href="#" @click.prevent="sendOtp">Resend code</a></template>
            </p>
            <div v-if="attempted && !otpSent" class="text-danger small mb-2">Send yourself a code first.</div>
          </template>

          <div v-if="error" class="notice notice-danger mb-3" role="alert">{{ error }}</div>

          <button type="submit" class="btn btn-primary w-100 mb-3">
            {{ mode === 'password' ? 'Log in' : 'Verify and log in' }}
          </button>
          <p class="text-center small mb-3">
            <a v-if="mode === 'password'" href="#" @click.prevent="switchMode('otp')">Prefer a code? Use OTP instead</a>
            <a v-else href="#" @click.prevent="switchMode('password')">Use password instead</a>
          </p>
          <div class="panel small">
            Students: @ds.study.iitm.ac.in<br />
            Alumni mentors: registered alumni email<br />
            Admins: staff email
          </div>
          <div class="notice notice-warning small mt-3">
            Accounts still under admin review log in to the read-only "Account Under Review" screen.
          </div>
        </form>
      </div>

      <div class="col-md-6">
        <div class="demo-box">
          <div class="fw-bold mb-1">Demo accounts</div>
          <p class="text-secondary mb-2">This build uses dummy data. Pick an account, then log in. Any password or 6-digit code works.</p>
          <template v-for="group in ['Mentee', 'Mentor', 'Admin']" :key="group">
            <div class="fw-semibold mt-2">{{ group }}</div>
            <button
              v-for="account in demoAccounts.filter((a) => a.group === group)"
              :key="account.email"
              type="button"
              @click="useDemo(account)"
            >
              {{ account.label }}
            </button>
          </template>
          <hr class="my-2" />
          <button type="button" @click="store.resetDemo(); store.toast('Demo data reset.')">Reset all demo data</button>
        </div>
      </div>
    </div>
  </div>
</template>
