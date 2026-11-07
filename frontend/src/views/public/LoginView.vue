<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AuthSplit from '@/components/AuthSplit.vue'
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

const email = ref(route.query.email ?? '')
const password = ref('')
const showPassword = ref(false)
const remember = ref(false)
const attempted = ref(false)
const error = ref('')

const emailValid = computed(() => /^\S+@\S+\.\S+$/.test(email.value.trim()))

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
  if (!password.value) return
  finishLogin(email.value)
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

      <button type="submit" class="btn btn-primary btn-lg w-100">
        Log in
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
      <p class="small text-secondary mt-2 mb-2">This build uses dummy data. Pick an account to log in right away. Any password also works.</p>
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
  </AuthSplit>
</template>

<style scoped>
.login-title { font-size: 1.7rem; font-weight: 700; margin-bottom: 0.4rem; }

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

</style>
