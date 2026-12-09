<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AuthSplit from '@/components/AuthSplit.vue'
import { usePlatformStore } from '@/stores/platform'

const store = usePlatformStore()
const route = useRoute()
const router = useRouter()

const highlights = [
  { icon: 'bi-calendar-check', text: 'See your match and upcoming sessions' },
  { icon: 'bi-chat-dots', text: 'Message your mentor or mentee' },
  { icon: 'bi-pencil-square', text: 'Share feedback in your own words' },
]
const submitting = ref(false)

const email = ref(route.query.email ?? '')
const password = ref('')
const showPassword = ref(false)
const remember = ref(false)
const attempted = ref(false)
const error = ref('')

const emailValid = computed(() => /^\S+@\S+\.\S+$/.test(email.value.trim()))

async function submit() {
  attempted.value = true
  error.value = ''
  if (!emailValid.value || !password.value || submitting.value) return
  submitting.value = true
  const result = await store.login(email.value.trim(), password.value, remember.value)
  submitting.value = false
  if (!result.ok) {
    error.value = result.error
    return
  }
  const next = route.query.next
  router.push(typeof next === 'string' && next.startsWith('/') && !next.startsWith('//') ? next : result.home)
}
</script>

<template>
  <AuthSplit title="Good guidance starts with the right conversation." :items="highlights">
    <h1 class="login-title">Log in to your account</h1>
    <p class="text-secondary mb-4">One login for students, alumni mentors and admins. Your email decides which dashboard opens.</p>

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
          <div class="invalid-feedback">Enter a valid email address.</div>
        </div>
        <div id="login-email-hint" class="field-hint">
          Students use @ds.study.iitm.ac.in. Alumni use their registered alumni email. Admins use their staff email.
        </div>
      </div>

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
          <RouterLink to="/help">Forgot password?</RouterLink>
        </div>

      <div v-if="error" class="notice notice-danger small mb-3" role="alert">{{ error }}</div>

      <button type="submit" class="btn btn-primary btn-lg w-100" :disabled="submitting">
        {{ submitting ? 'Logging in...' : 'Log in' }}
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

  </AuthSplit>
</template>

<style scoped>
.login-title { font-size: 1.7rem; font-weight: 700; margin-bottom: 0.4rem; }

</style>
