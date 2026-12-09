<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import AuthSplit from '@/components/AuthSplit.vue'
import { useCountdown } from '@/composables/useCountdown'
import { MentorDomainGroups, SecondaryCategories } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'

const highlights = [
  { icon: 'bi-person-check', text: 'Sign up with your own alumni email' },
  { icon: 'bi-grid', text: 'Choose the domains you are happy to mentor in' },
  { icon: 'bi-sliders', text: 'Take on more mentees only if you opt in' },
]

const store = usePlatformStore()
const router = useRouter()
const resend = useCountdown()
const thisYear = new Date().getFullYear()

const attempted = ref(false)
const otpSent = ref(false)
const sending = ref(false)
const submitting = ref(false)
const formError = ref('')
const emailError = ref('')
const showPassword = ref(false)
const form = reactive({
  email: '',
  full_name: '',
  graduation_year: '',
  password: '',
  confirm: '',
  current_role: '',
  profile_url: '',
  domains: [],
  years_experience: '',
  otp: '',
})
watch(() => form.email, () => (emailError.value = ''))

const emailValid = computed(() => /^\S+@\S+\.\S+$/.test(form.email.trim()))
const errors = computed(() => ({
  email: !emailValid.value ? 'Enter a valid email address.' : emailError.value,
  full_name: form.full_name.trim() ? '' : 'Enter your full name.',
  graduation_year:
    /^\d{4}$/.test(String(form.graduation_year)) && form.graduation_year >= 1959 && form.graduation_year <= thisYear
      ? ''
      : `Enter a year between 1959 and ${thisYear}.`,
  password: form.password.length >= 8 ? '' : 'Use at least 8 characters.',
  confirm: form.confirm && form.confirm === form.password ? '' : 'Passwords do not match.',
  current_role: form.current_role.trim() ? '' : 'Enter your current role or programme.',
  profile_url: /^https?:\/\/\S+\.\S+/.test(form.profile_url.trim()) ? '' : 'Enter a full URL starting with https://',
  domains: form.domains.length ? '' : 'Select at least one domain.',
  years_experience: form.years_experience !== '' && Number(form.years_experience) >= 0 ? '' : 'Enter your years of experience.',
  otp: !otpSent.value ? 'Send yourself a code first.' : /^\d{6}$/.test(form.otp) ? '' : 'Enter the 6-digit code.',
}))
const show = (field) => attempted.value && errors.value[field]

async function sendOtp() {
  formError.value = ''
  if (!emailValid.value) {
    attempted.value = true
    return
  }
  sending.value = true
  try {
    await store.sendMentorCode(form.email.trim())
    otpSent.value = true
    resend.start()
    store.toast(`We emailed a 6-digit code to ${form.email.trim()}.`)
  } catch (error) {
    if (error.code === 'EMAIL_TAKEN') {
      emailError.value = error.message
      attempted.value = true
    } else {
      formError.value = error.message
    }
  } finally {
    sending.value = false
  }
}

async function submit() {
  attempted.value = true
  formError.value = ''
  if (Object.values(errors.value).some(Boolean) || submitting.value) return
  submitting.value = true
  try {
    await store.registerMentor({
      email: form.email.trim(),
      full_name: form.full_name.trim(),
      graduation_year: Number(form.graduation_year),
      password: form.password,
      current_role: form.current_role.trim(),
      profile_url: form.profile_url.trim(),
      domains: form.domains,
      years_experience: Number(form.years_experience),
      otp: form.otp,
    })
    router.push('/mentor/dashboard')
  } catch (error) {
    formError.value = error.message
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <AuthSplit title="Share what you wish someone had told you." :items="highlights" :form-width="580">
    <h1 class="auth-title">Become a mentor</h1>

    <p class="text-secondary mb-4">For IITM BS graduates. An admin reviews every application before you can take mentees.</p>

    <form novalidate @submit.prevent="submit">
        <div class="row g-3 mb-3">
          <div class="col-12">
            <label class="form-label" for="alumni-email">Alumni email</label>
            <div class="input-group has-validation">
              <span class="input-group-text bg-white"><i class="bi bi-envelope" aria-hidden="true"></i></span>
              <input id="alumni-email" v-model="form.email" type="email" autocomplete="username" class="form-control" :class="{ 'is-invalid': show('email') }" placeholder="e.g. name@alumni.iitm.ac.in" :readonly="otpSent" />
              <div class="invalid-feedback">{{ errors.email }}</div>
            </div>
          </div>
          <div class="col-sm-7">
            <label class="form-label" for="full-name">Full name</label>
            <input id="full-name" v-model="form.full_name" autocomplete="name" class="form-control" :class="{ 'is-invalid': show('full_name') }" placeholder="e.g. Rahul Verma" />
            <div class="invalid-feedback">{{ errors.full_name }}</div>
          </div>
          <div class="col-sm-5">
            <label class="form-label" for="grad-year">Graduation year</label>
            <input id="grad-year" v-model.number="form.graduation_year" type="number" min="1959" :max="thisYear" class="form-control" :class="{ 'is-invalid': show('graduation_year') }" placeholder="e.g. 2023" />
            <div class="invalid-feedback">{{ errors.graduation_year }}</div>
          </div>
          <div class="col-sm-6">
            <label class="form-label" for="mentor-password">Password</label>
            <div class="input-group has-validation">
              <input id="mentor-password" v-model="form.password" :type="showPassword ? 'text' : 'password'" class="form-control" :class="{ 'is-invalid': show('password') }" autocomplete="new-password" aria-describedby="mentor-password-hint" />
              <button type="button" class="btn btn-neutral" :aria-label="showPassword ? 'Hide passwords' : 'Show passwords'" @click="showPassword = !showPassword">
                <i class="bi" :class="showPassword ? 'bi-eye-slash' : 'bi-eye'" aria-hidden="true"></i>
              </button>
              <div class="invalid-feedback">{{ errors.password }}</div>
            </div>
            <div v-if="!show('password')" id="mentor-password-hint" class="field-hint">At least 8 characters.</div>
          </div>
          <div class="col-sm-6">
            <label class="form-label" for="mentor-confirm">Confirm password</label>
            <input id="mentor-confirm" v-model="form.confirm" :type="showPassword ? 'text' : 'password'" class="form-control" :class="{ 'is-invalid': show('confirm') }" autocomplete="new-password" />
            <div class="invalid-feedback">{{ errors.confirm }}</div>
          </div>
          <div class="col-12">
            <label class="form-label" for="role">Current company / Higher studies role</label>
            <div class="input-group has-validation">
              <span class="input-group-text bg-white"><i class="bi bi-briefcase" aria-hidden="true"></i></span>
              <input id="role" v-model="form.current_role" class="form-control" :class="{ 'is-invalid': show('current_role') }" placeholder="e.g. Data Scientist, Acme" />
              <div class="invalid-feedback">{{ errors.current_role }}</div>
            </div>
          </div>
          <div class="col-12">
            <label class="form-label" for="url">Profile URL (e.g. LinkedIn)</label>
            <div class="input-group has-validation">
              <span class="input-group-text bg-white"><i class="bi bi-link-45deg" aria-hidden="true"></i></span>
              <input id="url" v-model="form.profile_url" type="url" class="form-control" :class="{ 'is-invalid': show('profile_url') }" placeholder="https://linkedin.com/in/..." />
              <div class="invalid-feedback">{{ errors.profile_url }}</div>
            </div>
          </div>
        </div>

        <fieldset class="mb-3">
          <legend class="form-label mb-2">Mentoring domains (select all that apply)</legend>
          <div class="domain-box" :class="{ 'border-danger': show('domains') }">
            <div v-for="group in MentorDomainGroups" :key="group.key" class="domain-group">
              <div class="domain-heading">{{ group.label }}</div>
              <div class="d-flex flex-wrap gap-2">
                <template v-for="domain in SecondaryCategories[group.key]" :key="domain">
                  <input :id="`d-${domain}`" v-model="form.domains" class="btn-check" type="checkbox" :value="domain" />
                  <label class="chip domain-chip" :for="`d-${domain}`">{{ domain }}</label>
                </template>
              </div>
            </div>
          </div>
          <div v-if="show('domains')" class="text-danger small mt-1">{{ errors.domains }}</div>
        </fieldset>

        <div class="row g-3 mb-4">
          <div class="col-sm-5">
            <label class="form-label" for="years">Years of experience</label>
            <div class="input-group has-validation">
              <input id="years" v-model="form.years_experience" type="number" min="0" class="form-control" :class="{ 'is-invalid': show('years_experience') }" placeholder="e.g. 4" />
              <span class="input-group-text bg-white">years</span>
              <div class="invalid-feedback">{{ errors.years_experience }}</div>
            </div>
            <div class="field-hint">In industry or higher studies since graduation.</div>
          </div>
          <div class="col-sm-7">
            <label class="form-label" for="mentor-otp">Email OTP</label>
            <div class="input-group has-validation">
              <input id="mentor-otp" v-model="form.otp" inputmode="numeric" maxlength="6" class="form-control" :class="{ 'is-invalid': show('otp') }" placeholder="6-digit code" />
              <button type="button" class="btn btn-outline-primary" :disabled="resend.running.value || sending" @click="sendOtp">
                {{ resend.running.value ? `Resend in ${resend.label.value}` : 'Send OTP' }}
              </button>
              <div class="invalid-feedback">{{ errors.otp }}</div>
            </div>
          </div>
        </div>

        <div v-if="formError" class="notice notice-danger small mb-3" role="alert">{{ formError }}</div>
        <button type="submit" class="btn btn-primary btn-lg w-100" :disabled="submitting">
          {{ submitting ? 'Submitting...' : 'Verify and activate profile' }}
        </button>
    </form>

    <p class="text-center mt-4 mb-0">
      Already have an account? <RouterLink to="/login">Log in</RouterLink>
    </p>
    <p class="text-center small mt-2 mb-0">
      Current student? <RouterLink to="/register/mentee">Register as a mentee</RouterLink>
    </p>
  </AuthSplit>
</template>

<style scoped>
.auth-title { font-size: 1.7rem; font-weight: 700; margin-bottom: 0.4rem; }
.domain-box { padding: 0.25rem 1rem; border: 1px solid var(--line); border-radius: 0.6rem; background: var(--surface-muted); }
.domain-group { padding: 0.75rem 0; }
.domain-group + .domain-group { border-top: 1px solid var(--line); }
.domain-heading { font-size: 0.85rem; font-weight: 700; margin-bottom: 0.5rem; }
.domain-chip { cursor: pointer; margin: 0; }
.domain-chip:hover { border-color: var(--brand); }
.btn-check:checked + .domain-chip { background: var(--brand); border-color: var(--brand); color: #fff; font-weight: 500; }
.btn-check:focus-visible + .domain-chip { outline: 2px solid var(--brand); outline-offset: 2px; }
</style>
