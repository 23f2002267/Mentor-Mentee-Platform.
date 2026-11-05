<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import OtpInput from '@/components/OtpInput.vue'
import { useCountdown } from '@/composables/useCountdown'
import { AcademicLevel, MAX_DOCUMENT_BYTES, PrimaryCategory, REQUIREMENT_LIMIT, SecondaryCategories } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'

const EMAIL_DOMAIN = '@ds.study.iitm.ac.in'
const ACCEPTED_TYPES = ['application/pdf', 'image/jpeg', 'image/png']

const store = usePlatformStore()
const router = useRouter()

const step = ref(1)
const attempted = ref(false)
const dragging = ref(false)
const documentError = ref('')
const otp = ref('')
const resend = useCountdown()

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

const email = computed(() => `${form.emailLocal.trim().toLowerCase()}${EMAIL_DOMAIN}`)
const secondaryOptions = computed(() => [...(SecondaryCategories[form.primary] ?? []), 'Other'])
const needsManualMatching = computed(() => form.primary === 'OTHER' || form.secondary === 'Other')

watch(() => form.primary, () => {
  form.secondary = ''
})

const errors = computed(() => ({
  emailLocal: !/^[a-z0-9._-]+$/i.test(form.emailLocal.trim())
    ? 'Enter the part of your email before @.'
    : store.emailTaken(email.value)
      ? 'An account with this email already exists.'
      : '',
  full_name: form.full_name.trim() ? '' : 'Enter your full name.',
  roll_number: form.roll_number.trim() ? '' : 'Enter your roll number.',
  password: form.password.length >= 8 ? '' : 'Use at least 8 characters.',
  confirm: form.confirm === form.password && form.confirm ? '' : 'Passwords do not match.',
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

function goToStep(next) {
  attempted.value = true
  if (stepFields[step.value].some((f) => errors.value[f])) return
  attempted.value = false
  step.value = next
  if (next === 3) {
    resend.start()
    store.toast('Demo mode: any 6 digits will work as the code.')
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
  }
}

function onDrop(event) {
  dragging.value = false
  pickFile(event.dataTransfer.files[0])
}

function submit() {
  attempted.value = true
  if (otp.value.length !== 6) return
  const needs = [{ primary: form.primary, name: form.primary === 'OTHER' ? 'Other' : form.secondary, is_primary: true }]
  store.registerMentee({
    full_name: form.full_name.trim(),
    email: email.value,
    roll_number: form.roll_number.trim(),
    academic_level: form.academic_level,
    document: form.document,
    needs,
    other_description: needsManualMatching.value ? form.other_description.trim() : '',
  })
  router.push('/mentee/dashboard')
}
</script>

<template>
  <div class="auth-card">
    <h1 v-if="step === 1" class="h4 mb-3">Create your mentee account</h1>
    <h1 v-else-if="step === 2" class="h4 mb-3">What do you need guidance on?</h1>

    <div class="stepper" aria-label="Registration progress">
      <span :class="step === 1 ? 'current' : 'done'"><template v-if="step > 1">&#10003;</template><template v-else>1</template> Account</span>
      <span :class="step === 2 ? 'current' : step > 2 ? 'done' : ''"><template v-if="step > 2">&#10003;</template><template v-else>2</template> Guidance needs</span>
      <span :class="step === 3 ? 'current' : ''">3 Verify OTP</span>
    </div>

    <!-- Step 1: account -->
    <form v-if="step === 1" novalidate @submit.prevent="goToStep(2)">
      <div class="mb-3">
        <label class="form-label" for="email">Institute email</label>
        <div class="input-group has-validation">
          <input id="email" v-model="form.emailLocal" class="form-control" :class="{ 'is-invalid': show('emailLocal') }" placeholder="21f1000123" autocomplete="username" />
          <span class="input-group-text fw-semibold">{{ EMAIL_DOMAIN }}</span>
          <div class="invalid-feedback">{{ errors.emailLocal }}</div>
        </div>
        <div class="field-hint">Only @ds.study.iitm.ac.in addresses can register.</div>
      </div>
      <div class="row g-3 mb-3">
        <div class="col-sm-6">
          <label class="form-label" for="full-name">Full name</label>
          <input id="full-name" v-model="form.full_name" class="form-control" :class="{ 'is-invalid': show('full_name') }" placeholder="e.g. Priya Sharma" autocomplete="name" />
          <div class="invalid-feedback">{{ errors.full_name }}</div>
        </div>
        <div class="col-sm-6">
          <label class="form-label" for="roll">Student roll number</label>
          <input id="roll" v-model="form.roll_number" class="form-control" :class="{ 'is-invalid': show('roll_number') }" placeholder="e.g. 21f1000123" />
          <div class="invalid-feedback">{{ errors.roll_number }}</div>
        </div>
        <div class="col-sm-6">
          <label class="form-label" for="password">Password</label>
          <input id="password" v-model="form.password" type="password" class="form-control" :class="{ 'is-invalid': show('password') }" autocomplete="new-password" />
          <div class="invalid-feedback">{{ errors.password }}</div>
        </div>
        <div class="col-sm-6">
          <label class="form-label" for="confirm">Confirm password</label>
          <input id="confirm" v-model="form.confirm" type="password" class="form-control" :class="{ 'is-invalid': show('confirm') }" autocomplete="new-password" />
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
          <template v-if="form.document"><i class="bi bi-file-earmark-check text-success" aria-hidden="true"></i> {{ form.document }} (click to replace)</template>
          <template v-else>Drag and drop your Student ID card here, or browse (PDF, JPG, PNG, max 5 MB)</template>
        </label>
        <div v-if="documentError || show('document')" class="text-danger small mt-1">{{ documentError || errors.document }}</div>
      </div>
      <button type="submit" class="btn btn-primary btn-lg w-100">Continue to guidance needs</button>
      <p class="text-center small mt-3 mb-0">
        Are you an alumnus? <RouterLink to="/register/mentor">Join as a mentor</RouterLink>
      </p>
    </form>

    <!-- Step 2: guidance needs -->
    <form v-else-if="step === 2" novalidate @submit.prevent="goToStep(3)">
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
            rows="6"
            class="form-control"
            :class="{ 'is-invalid': show('other_description') }"
            :maxlength="REQUIREMENT_LIMIT"
            placeholder="e.g. I want to move into quantitative finance roles and need guidance on prep and networking."
          ></textarea>
          <div class="invalid-feedback">{{ errors.other_description }}</div>
          <div class="field-hint text-end">{{ form.other_description.length }} / {{ REQUIREMENT_LIMIT }}</div>
        </div>
      </template>

      <div class="row g-3 mt-2">
        <div class="col-4"><button type="button" class="btn btn-neutral btn-lg w-100" @click="step = 1; attempted = false">Back</button></div>
        <div class="col-8"><button type="submit" class="btn btn-primary btn-lg w-100">Continue to verification</button></div>
      </div>
    </form>

    <!-- Step 3: OTP -->
    <form v-else class="text-center py-2" novalidate @submit.prevent="submit">
      <h1 class="h4">Verify your institute email</h1>
      <p class="text-secondary">We sent a 6-digit code to {{ email }}</p>
      <div class="d-flex justify-content-center mb-3">
        <OtpInput v-model="otp" :invalid="attempted && otp.length !== 6" />
      </div>
      <div v-if="attempted && otp.length !== 6" class="text-danger small mb-2">Enter all 6 digits.</div>
      <p class="small text-secondary">
        <template v-if="resend.running.value">Didn't get it? Resend OTP in {{ resend.label.value }}</template>
        <a v-else href="#" @click.prevent="resend.start()">Resend OTP</a>
      </p>
      <div class="d-flex justify-content-center gap-2">
        <button type="button" class="btn btn-neutral btn-lg" @click="step = 2; attempted = false">Back</button>
        <button type="submit" class="btn btn-primary btn-lg px-5">Verify and submit for review</button>
      </div>
    </form>
  </div>
</template>
