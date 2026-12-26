<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import AuthSplit from '@/components/AuthSplit.vue'
import OtpInput from '@/components/OtpInput.vue'
import { useCountdown } from '@/composables/useCountdown'
import { AcademicLevel, MAX_DOCUMENT_BYTES, PrimaryCategory, REQUIREMENT_LIMIT, SecondaryCategories } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'

const EMAIL_DOMAIN = '@ds.study.iitm.ac.in'
const ACCEPTED_TYPES = ['application/pdf', 'image/jpeg', 'image/png']

const highlights = [
  { icon: 'bi-envelope', text: 'Your @ds.study.iitm.ac.in email' },
  { icon: 'bi-person-vcard', text: 'Your Student ID card to upload' },
  { icon: 'bi-clock', text: 'Admins usually review accounts within 48 hours' },
]
const steps = ['Account', 'Guidance needs', 'Verify OTP']

const store = usePlatformStore()
const router = useRouter()

const step = ref(1)
const showPassword = ref(false)
const attempted = ref(false)
const dragging = ref(false)
const documentError = ref('')
const otp = ref('')
const resend = useCountdown()
const documentFile = ref(null)
const codeComplete = computed(() => /^\d{6}$/.test(otp.value))
const submitting = ref(false)
const formError = ref('')
// Problems the backend found with step 1, shown on those fields.
const serverErrors = reactive({ emailLocal: '', roll_number: '', document: '' })

const form = reactive({
  emailLocal: '',
  full_name: '',
  roll_number: '',
  password: '',
  confirm: '',
  academic_level: '',
  document: '',
  primary: '',
  secondary: '',
  other_description: '',
})

watch(() => form.emailLocal, () => (serverErrors.emailLocal = ''))
watch(() => form.roll_number, () => (serverErrors.roll_number = ''))

const email = computed(() => `${form.emailLocal.trim().toLowerCase()}${EMAIL_DOMAIN}`)
const secondaryOptions = computed(() => [...(SecondaryCategories[form.primary] ?? []), 'Other'])
const needsManualMatching = computed(() => form.primary === 'OTHER' || form.secondary === 'Other')

watch(() => form.primary, () => {
  form.secondary = ''
})

const errors = computed(() => ({
  emailLocal: !/^[a-z0-9._-]+$/i.test(form.emailLocal.trim()) ? 'Enter the part of your email before @.' : serverErrors.emailLocal,
  full_name: form.full_name.trim() ? '' : 'Enter your full name.',
  roll_number: form.roll_number.trim() ? serverErrors.roll_number : 'Enter your roll number.',
  password: form.password.length >= 8 ? '' : 'Use at least 8 characters.',
  confirm: !form.confirm ? 'Confirm your password.' : form.confirm === form.password ? '' : 'Passwords do not match.',
  academic_level: form.academic_level ? '' : 'Select your level.',
  document: form.document ? '' : 'Upload your Student ID card.',
  primary: form.primary ? '' : 'Select a primary category.',
  secondary: form.primary === 'OTHER' || form.secondary ? '' : 'Select a secondary category.',
  other_description: !needsManualMatching.value || form.other_description.trim() ? '' : 'Describe what you need.',
}))
const stepFields = {
  1: ['emailLocal', 'full_name', 'roll_number', 'password', 'confirm', 'academic_level', 'document'],
  2: ['primary', 'secondary', 'other_description'],
}
const show = (field) => attempted.value && errors.value[field]

function setStep(next) {
  attempted.value = false
  step.value = next
  window.scrollTo(0, 0)
}

async function goToStep(next) {
  attempted.value = true
  formError.value = ''
  if (stepFields[step.value].some((f) => errors.value[f])) return
  if (next === 3 && !(await sendRegistration())) return
  setStep(next)
  if (next === 3) resend.start()
}

// Step 2 to 3: the backend saves the details and the student ID, then emails the code.
async function sendRegistration() {
  submitting.value = true
  try {
    await store.registerMentee({
      email: email.value,
      full_name: form.full_name.trim(),
      roll_number: form.roll_number.trim(),
      password: form.password,
      academic_level: form.academic_level,
      primary: form.primary,
      secondary: form.primary === 'OTHER' ? '' : form.secondary,
      other_description: needsManualMatching.value ? form.other_description.trim() : '',
      document: documentFile.value,
    })
    return true
  } catch (error) {
    const fieldByCode = {
      EMAIL_TAKEN: 'emailLocal', INVALID_EMAIL: 'emailLocal', ROLL_NUMBER_TAKEN: 'roll_number',
      INVALID_FILE: 'document', INVALID_FILE_TYPE: 'document', FILE_TOO_LARGE: 'document',
    }
    const field = fieldByCode[error.code]
    if (field === 'document') {
      documentError.value = error.message
      setStep(1)
    } else if (field) {
      serverErrors[field] = error.message
      setStep(1)
      attempted.value = true
    } else {
      formError.value = error.message
    }
    return false
  } finally {
    submitting.value = false
  }
}

async function resendOtp() {
  formError.value = ''
  try {
    await store.resendCode(email.value)
    resend.start()
  } catch (error) {
    formError.value = error.message
  }
}

function pickFile(file) {
  documentError.value = ''
  if (!file) return
  if (!ACCEPTED_TYPES.includes(file.type)) {
    documentError.value = 'Use a PDF, JPG or PNG file.'
  } else if (file.size > MAX_DOCUMENT_BYTES) {
    documentError.value = 'That file is larger than 5 MB.'
  } else {
    form.document = file.name
    documentFile.value = file
  }
}

function onDrop(event) {
  dragging.value = false
  pickFile(event.dataTransfer.files[0])
}

async function submit() {
  attempted.value = true
  formError.value = ''
  if (!codeComplete.value || submitting.value) return
  submitting.value = true
  try {
    await store.verifyMenteeEmail(email.value, otp.value)
    router.push('/mentee/dashboard')
  } catch (error) {
    formError.value = error.message
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <AuthSplit title="Get guidance from alumni who've been there." :items="highlights" :form-width="540">
    <ol class="reg-steps" aria-label="Registration progress">
      <li
        v-for="(label, index) in steps"
        :key="label"
        :class="{ current: step === index + 1, done: step > index + 1 }"
        :aria-current="step === index + 1 ? 'step' : undefined"
      >
        <span class="reg-step-mark">
          <i v-if="step > index + 1" class="bi bi-check-lg" aria-hidden="true"></i>
          <template v-else>{{ index + 1 }}</template>
        </span>
        <span class="reg-step-label">{{ label }}</span>
      </li>
    </ol>

    <!-- Step 1: account -->
    <form v-if="step === 1" novalidate @submit.prevent="goToStep(2)">
      <h1 class="auth-title">Create your mentee account</h1>
      <p class="text-secondary mb-4">Start with your institute details. You'll tell us what you need guidance on next.</p>

      <div class="mb-3">
        <label class="form-label" for="email">Institute email</label>
        <div class="input-group has-validation">
          <span class="input-group-text bg-white d-none d-sm-flex"><i class="bi bi-envelope" aria-hidden="true"></i></span>
          <input maxlength="50" id="email" v-model="form.emailLocal" class="form-control" :class="{ 'is-invalid': show('emailLocal') }" placeholder="e.g. 21f1000123" autocomplete="username" />
          <span class="input-group-text">{{ EMAIL_DOMAIN }}</span>
          <div class="invalid-feedback">{{ errors.emailLocal }}</div>
        </div>
        <div class="field-hint">Only @ds.study.iitm.ac.in addresses can register.</div>
      </div>
      <div class="row g-3 mb-3">
        <div class="col-sm-6">
          <label class="form-label" for="full-name">Full name</label>
          <input maxlength="50" id="full-name" v-model="form.full_name" class="form-control" :class="{ 'is-invalid': show('full_name') }" placeholder="e.g. Priya Sharma" autocomplete="name" />
          <div class="invalid-feedback">{{ errors.full_name }}</div>
        </div>
        <div class="col-sm-6">
          <label class="form-label" for="roll">Student roll number</label>
          <input maxlength="50" id="roll" v-model="form.roll_number" class="form-control" :class="{ 'is-invalid': show('roll_number') }" placeholder="e.g. 21f1000123" />
          <div class="invalid-feedback">{{ errors.roll_number }}</div>
        </div>
        <div class="col-sm-6">
          <label class="form-label" for="password">Password</label>
          <div class="input-group has-validation">
            <input maxlength="50" id="password" v-model="form.password" :type="showPassword ? 'text' : 'password'" class="form-control" :class="{ 'is-invalid': show('password') }" autocomplete="new-password" aria-describedby="password-hint" />
            <button type="button" class="btn btn-neutral" :aria-label="showPassword ? 'Hide passwords' : 'Show passwords'" @click="showPassword = !showPassword">
              <i class="bi" :class="showPassword ? 'bi-eye-slash' : 'bi-eye'" aria-hidden="true"></i>
            </button>
            <div class="invalid-feedback">{{ errors.password }}</div>
          </div>
          <div v-if="!show('password')" id="password-hint" class="field-hint">At least 8 characters.</div>
        </div>
        <div class="col-sm-6">
          <label class="form-label" for="confirm">Confirm password</label>
          <input maxlength="50" id="confirm" v-model="form.confirm" :type="showPassword ? 'text' : 'password'" class="form-control" :class="{ 'is-invalid': show('confirm') }" autocomplete="new-password" />
          <div class="invalid-feedback">{{ errors.confirm }}</div>
        </div>
      </div>
      <div class="mb-3">
        <label class="form-label" for="level">Academic level</label>
        <select id="level" v-model="form.academic_level" class="form-select" :class="{ 'is-invalid': show('academic_level') }">
          <option value="" disabled>Select level</option>
          <option v-for="(label, key) in AcademicLevel" :key="key" :value="key">{{ label }}</option>
        </select>
        <div class="invalid-feedback">{{ errors.academic_level }}</div>
      </div>
      <div class="mb-4">
        <label class="form-label" for="document">Verification document (Student ID card)</label>
        <label
          class="dropzone d-block mb-0"
          :class="{ dragging, 'is-invalid': show('document') || documentError }"
          @dragover.prevent="dragging = true"
          @dragleave="dragging = false"
          @drop.prevent="onDrop"
        >
          <input id="document" type="file" class="visually-hidden" accept=".pdf,.jpg,.jpeg,.png" @change="pickFile($event.target.files[0])" />
          <template v-if="form.document">
            <i class="bi bi-file-earmark-check fs-4 text-success d-block" aria-hidden="true"></i>
            <span class="fw-semibold">{{ form.document }}</span>
            <span class="d-block small text-secondary">Click to replace</span>
          </template>
          <template v-else>
            <i class="bi bi-cloud-arrow-up fs-4 d-block" aria-hidden="true"></i>
            <span class="fw-semibold">Drag and drop your Student ID card here, or browse</span>
            <span class="d-block small text-secondary">PDF, JPG or PNG, max 5 MB</span>
          </template>
        </label>
        <div v-if="documentError || show('document')" class="text-danger small mt-1">{{ documentError || errors.document }}</div>
      </div>
      <button type="submit" class="btn btn-primary btn-lg w-100">Continue to guidance needs</button>
      <p class="text-center mt-4 mb-0">
        Already have an account? <RouterLink to="/login">Log in</RouterLink>
      </p>
      <p class="text-center small mt-2 mb-0">
        IITM BS graduate? <RouterLink to="/register/mentor">Join as a mentor</RouterLink>
      </p>
    </form>

    <!-- Step 2: guidance needs -->
    <form v-else-if="step === 2" novalidate @submit.prevent="goToStep(3)">
      <h1 class="auth-title">What do you need guidance on?</h1>
      <p class="text-secondary mb-4">This shapes the mentors we recommend. You can change it later in your profile.</p>

      <div class="mb-3">
        <label class="form-label" for="primary">Primary category</label>
        <select id="primary" v-model="form.primary" class="form-select" :class="{ 'is-invalid': show('primary') }">
          <option value="" disabled>Select a category</option>
          <option v-for="(label, key) in PrimaryCategory" :key="key" :value="key">{{ label }}</option>
        </select>
        <div class="invalid-feedback">{{ errors.primary }}</div>
      </div>

      <div v-if="form.primary && form.primary !== 'OTHER'" class="mb-3">
        <label class="form-label" for="secondary">Secondary category</label>
        <select id="secondary" v-model="form.secondary" class="form-select" :class="{ 'is-invalid': show('secondary') }">
          <option value="" disabled>Select a secondary category</option>
          <option v-for="option in secondaryOptions" :key="option" :value="option">{{ option }}</option>
        </select>
        <div class="invalid-feedback">{{ errors.secondary }}</div>
      </div>

      <template v-if="needsManualMatching">
        <div class="notice notice-warning fw-semibold mb-3" role="status">
          Automated matching will pause; an Administrator will manually pair you.
        </div>
        <div class="mb-3">
          <label class="form-label" for="requirement">Specify your mentoring requirement</label>
          <textarea
            id="requirement"
            v-model="form.other_description"
            rows="5"
            class="form-control"
            :class="{ 'is-invalid': show('other_description') }"
            :maxlength="REQUIREMENT_LIMIT"
            placeholder="e.g. I want to move into quantitative finance roles and need guidance on prep and networking."
          ></textarea>
          <div class="invalid-feedback">{{ errors.other_description }}</div>
          <div class="field-hint text-end">{{ form.other_description.length }} / {{ REQUIREMENT_LIMIT }}</div>
        </div>
      </template>

      <div v-if="formError" class="notice notice-danger small mt-3" role="alert">{{ formError }}</div>
      <div class="d-flex gap-2 mt-4">
        <button type="button" class="btn btn-neutral btn-lg" @click="setStep(1)">Back</button>
        <button type="submit" class="btn btn-primary btn-lg flex-grow-1" :disabled="submitting">
          {{ submitting ? 'Sending code...' : 'Continue to verification' }}
        </button>
      </div>
    </form>

    <!-- Step 3: OTP -->
    <form v-else novalidate @submit.prevent="submit">
      <h1 class="auth-title">Verify your institute email</h1>
      <p class="text-secondary mb-4">We sent a 6-digit code to <strong class="text-break">{{ email }}</strong></p>

      <label class="form-label">Enter 6-digit code</label>
      <OtpInput v-model="otp" :invalid="attempted && !codeComplete" />
      <div v-if="attempted && !codeComplete" class="text-danger small mt-2">Enter all 6 digits.</div>
      <p class="small text-secondary mt-2 mb-4">
        <template v-if="resend.running.value">Didn't get it? Resend OTP in {{ resend.label.value }}</template>
        <a v-else href="#" @click.prevent="resendOtp">Resend OTP</a>
      </p>
      <div v-if="formError" class="notice notice-danger small mb-3" role="alert">{{ formError }}</div>

      <div class="d-flex gap-2">
        <button type="button" class="btn btn-neutral btn-lg" @click="setStep(2)">Back</button>
        <button type="submit" class="btn btn-primary btn-lg flex-grow-1" :disabled="submitting">
          {{ submitting ? 'Verifying...' : 'Verify and submit for review' }}
        </button>
      </div>
    </form>
  </AuthSplit>
</template>

<style scoped>
.auth-title { font-size: 1.7rem; font-weight: 700; margin-bottom: 0.4rem; }

.reg-steps { display: grid; grid-template-columns: repeat(3, 1fr); list-style: none; padding: 0; margin: 0 0 2rem; }
.reg-steps li { position: relative; display: flex; flex-direction: column; align-items: center; gap: 0.35rem; text-align: center; font-size: 0.8rem; color: #555; }
/* The line joining each step to the one before it. */
.reg-steps li + li::before { content: ''; position: absolute; top: 0.9rem; right: calc(50% + 1.1rem); left: calc(-50% + 1.1rem); height: 2px; background: var(--line); }
.reg-steps li.done + li::before { background: var(--success-line); }
.reg-step-mark { display: inline-flex; align-items: center; justify-content: center; width: 1.8rem; height: 1.8rem; border: 2px solid var(--line-strong); border-radius: 50%; background: #fff; font-weight: 700; }
.reg-steps .current { color: var(--brand); font-weight: 600; }
.reg-steps .current .reg-step-mark { background: var(--brand); border-color: var(--brand); color: #fff; }
.reg-steps .done { color: var(--success-ink); font-weight: 600; }
.reg-steps .done .reg-step-mark { background: var(--success-tint); border-color: var(--success-line); }
</style>
