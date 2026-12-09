<script setup>
import { computed, onMounted, ref } from 'vue'
import { MAX_DOCUMENT_BYTES } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'
import { shortDate } from '@/utils/format'

// The verification documents sent at sign-up. The API lets their owner open them once the account is
// verified or rejected, and change them only while it is rejected.
const ACCEPTED = ['application/pdf', 'image/jpeg', 'image/png']
const MAX_DOCUMENTS = 10
const TYPE_LABELS = {
  STUDENT_ID: 'Student ID card',
  ADMISSION_LETTER: 'Admission letter',
  DEGREE_CERTIFICATE: 'Degree certificate',
  ALUMNI_ID: 'Alumni ID',
  OFFER_LETTER: 'Offer letter',
  OTHER: 'Other document',
}

const store = usePlatformStore()
const me = computed(() => store.currentUser)
const canOpen = computed(() => ['VERIFIED', 'REJECTED'].includes(me.value.status))
const canChange = computed(() => me.value.status === 'REJECTED')
const note = computed(() => {
  if (canChange.value) return 'Your registration was rejected. Replace or add a document here, then send your request again from the dashboard.'
  if (me.value.status === 'VERIFIED') return 'Your account is verified, so these documents can only be viewed.'
  return 'An admin is reviewing these documents. You can open them once your account has been reviewed.'
})

const documents = ref([])
const loading = ref(true)
const busy = ref(false)
const fileError = ref('')
const picker = ref(null)
const replacing = ref(null) // the document a picked file replaces, or null to add a new one

// A mentee must keep at least one document for the admin to review.
const canDelete = computed(() => canChange.value && (me.value.role !== 'MENTEE' || documents.value.length > 1))

async function load() {
  try {
    documents.value = await store.loadMyDocuments()
  } catch (error) {
    store.toast(error.message, 'warning')
  } finally {
    loading.value = false
  }
}
onMounted(load)

function pick(document = null) {
  replacing.value = document
  fileError.value = ''
  picker.value.click()
}

async function onPicked(event) {
  const file = event.target.files[0]
  event.target.value = ''
  if (!file) return
  if (!ACCEPTED.includes(file.type)) return (fileError.value = 'Use a PDF, JPG or PNG file.')
  if (file.size > MAX_DOCUMENT_BYTES) return (fileError.value = 'That file is larger than 5 MB.')
  busy.value = true
  try {
    const old = replacing.value
    // Upload first, then remove the old one, so the account is never left without a document.
    await store.uploadDocument(file, old?.document_type)
    if (old) await store.deleteDocument(old.id)
    store.toast(old ? `${old.original_filename} replaced.` : 'Document uploaded.')
  } catch (error) {
    fileError.value = error.message
  } finally {
    busy.value = false
    replacing.value = null
    await load()
  }
}

async function remove(document) {
  busy.value = true
  try {
    await store.deleteDocument(document.id)
    store.toast(`${document.original_filename} deleted.`)
  } catch (error) {
    store.toast(error.message, 'warning')
  } finally {
    busy.value = false
    await load()
  }
}

function size(bytes) {
  return bytes >= 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`
}
</script>

<template>
  <section class="panel documents-card" aria-labelledby="documents-title">
    <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-1">
      <h2 id="documents-title" class="panel-title mb-0">Documents</h2>
      <button v-if="canChange && documents.length < MAX_DOCUMENTS" type="button" class="btn btn-sm btn-neutral" :disabled="busy" @click="pick()">
        <i class="bi bi-upload" aria-hidden="true"></i> Upload document
      </button>
    </div>
    <p class="small text-secondary mb-2">{{ note }}</p>

    <p v-if="loading" class="small text-secondary mb-0">Loading documents...</p>
    <p v-else-if="!documents.length" class="small text-secondary mb-0">No documents uploaded.</p>
    <ul v-else class="list-unstyled mb-0">
      <li v-for="doc in documents" :key="doc.id" class="document-row">
        <i class="bi fs-5" :class="doc.file_type === 'application/pdf' ? 'bi-file-earmark-pdf' : 'bi-file-earmark-image'" aria-hidden="true"></i>
        <div class="flex-grow-1 min-w-0">
          <div class="fw-semibold text-break">{{ doc.original_filename }}</div>
          <div class="small text-secondary">{{ TYPE_LABELS[doc.document_type] ?? doc.document_type }} &middot; {{ size(doc.size_bytes) }} &middot; Uploaded {{ shortDate(doc.uploaded_at) }}</div>
        </div>
        <div class="d-flex flex-wrap gap-2">
          <button v-if="canOpen" type="button" class="btn btn-sm btn-soft-info" :aria-label="`View ${doc.original_filename}`" @click="store.openDocument(doc.id)">View</button>
          <button v-if="canChange" type="button" class="btn btn-sm btn-neutral" :disabled="busy" :aria-label="`Replace ${doc.original_filename}`" @click="pick(doc)">Replace</button>
          <button v-if="canDelete" type="button" class="btn btn-sm btn-soft-danger" :disabled="busy" :aria-label="`Delete ${doc.original_filename}`" @click="remove(doc)">Delete</button>
        </div>
      </li>
    </ul>
    <div v-if="fileError" class="text-danger small mt-2" role="alert">{{ fileError }}</div>
    <input ref="picker" type="file" class="d-none" accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" aria-label="Choose a document" @change="onPicked" />
  </section>
</template>

<style scoped>
.documents-card h2.panel-title { font-size: inherit; }
.document-row { display: flex; align-items: center; gap: 0.75rem; padding: 0.6rem 0; }
.document-row + .document-row { border-top: 1px solid var(--line); }
.min-w-0 { min-width: 0; }
</style>
