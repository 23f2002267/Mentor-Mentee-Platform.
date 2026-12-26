<script setup>
import { computed, onMounted, ref } from 'vue'
import BaseModal from '@/components/BaseModal.vue'
import ReasonModal from '@/components/ReasonModal.vue'
import StatusPill from '@/components/StatusPill.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { usePlatformStore } from '@/stores/platform'
import { shortDate, timeAgo } from '@/utils/format'
import { levelLabel, primaryNeedLabel, secondaryNeedNames } from '@/utils/profile'

// One modal for every admin view of a person: pending registration, pending application, or active account.
const props = defineProps({ userId: { type: String, required: true } })
const emit = defineEmits(['close'])

const store = usePlatformStore()
// The table row shows straight away; the full record (documents, mentorships, feedback) loads from the API.
const detail = ref(null)
const user = computed(() => detail.value ?? store.userById(props.userId))
async function loadDetail() {
  try {
    detail.value = await store.loadUserDetail(props.userId)
  } catch (error) {
    store.toast(error.message, 'warning')
  }
}
onMounted(loadDetail)
const isMentor = computed(() => user.value.role === 'MENTOR')
const isPending = computed(() => user.value.status === 'UNDER_REVIEW')
const isRestricted = computed(() => user.value.status === 'RESTRICTED')

const title = computed(() => {
  if (isPending.value) return isMentor.value ? 'New mentor application' : 'New mentee registration'
  return isMentor.value ? 'Mentor Details' : 'Mentee Details'
})
const joined = computed(() => `${isMentor.value ? 'Applied' : 'Registered'} ${timeAgo(user.value.created_at)}`)

const mentorships = computed(() => detail.value?.mentorships ?? [])
const counterpart = (m) => ({ full_name: m.counterpart_name })
const meetingCount = (m) => m.meeting_count

// Written feedback from both sides of this person's mentorships (US-13).
const pillByLabel = {
  Positive: 'pill-success', Confirmed: 'pill-success',
  Neutral: 'pill-warning',
  Negative: 'pill-danger', 'Needs Attention / Negative': 'pill-danger', Disputed: 'pill-danger',
  'Overall Progress Tracking': 'pill-neutral',
}
const feedback = computed(() =>
  (detail.value?.feedback ?? []).map((entry) => ({
    id: entry.id,
    author: { id: entry.author_id, full_name: entry.author_name, role: entry.author_role, photo: null },
    text: entry.text,
    at: entry.at,
    context: entry.context,
    pillLabel: entry.label,
    pillClass: pillByLabel[entry.label] ?? 'pill-warning',
  })),
)
const feedbackFilter = ref('ALL')
const filters = computed(() => [
  { key: 'ALL', label: 'All', count: feedback.value.length },
  { key: 'MENTEE', label: 'From mentee', count: feedback.value.filter((f) => f.author.role === 'MENTEE').length },
  { key: 'MENTOR', label: 'From mentor', count: feedback.value.filter((f) => f.author.role === 'MENTOR').length },
])
const visibleFeedback = computed(() =>
  feedbackFilter.value === 'ALL' ? feedback.value : feedback.value.filter((f) => f.author.role === feedbackFilter.value),
)

const dialog = ref(null) // 'reject' | 'restrict'

const busy = ref(false)
async function act(action) {
  if (busy.value) return
  busy.value = true
  const done = await action()
  busy.value = false
  if (done) emit('close')
}
const accept = () => act(() => store.approveUser(props.userId))
function onReason(payload) {
  const kind = dialog.value
  dialog.value = null
  act(() => (kind === 'reject' ? store.rejectUser(props.userId, payload) : store.restrictUser(props.userId, payload)))
}
const lift = () => act(() => store.liftRestriction(props.userId))

// Opens an uploaded file (by its name) through a short-lived signed link.
function previewFile(name) {
  const documents = detail.value?.documents ?? []
  const document = [...documents].reverse().find((d) => d.original_filename === name) ?? documents.at(-1)
  if (document) store.openDocument(document.id)
  else store.toast('No file has been uploaded.', 'warning')
}
const isLink = (proof) => !/\.(pdf|jpe?g|png)$/i.test(proof)
const proofHref = (proof) => (proof.startsWith('http') ? proof : `https://${proof}`)
</script>

<template>
  <BaseModal :title="title" :size="isPending ? '' : 'xl'" @close="emit('close')">
    <div class="details-layout" :class="{ 'two-columns': !isPending }">
      <div>
        <div class="d-flex align-items-center gap-3 mb-3">
          <UserAvatar :user="user" :size="64" />
          <div>
            <div class="fw-bold">{{ user.full_name }}</div>
            <div class="small text-secondary mb-1">{{ joined }}</div>
            <StatusPill :status="user.status" />
          </div>
        </div>

        <template v-if="isMentor">
          <div class="panel mb-3">
            <div class="panel-title">Profile</div>
            <div>Alumni email: {{ user.email }} (OTP verified)</div>
            <div>Graduation year: {{ user.profile.graduation_year }}</div>
            <div>Current role: {{ user.profile.current_role }}</div>
            <div>Years of experience: {{ user.profile.years_experience }}</div>
          </div>
          <div class="panel mb-3">
            <div class="panel-title">Mentoring domains</div>
            {{ user.profile.domains.join(', ') }}
          </div>
          <div class="form-label">Proofs</div>
          <div class="row g-2 mb-3">
            <div v-for="proof in user.profile.proofs" :key="proof" class="col-6">
              <a v-if="isLink(proof)" class="btn btn-neutral btn-sm fw-normal w-100 text-truncate" :href="proofHref(proof)" target="_blank" rel="noopener noreferrer">{{ proof }}</a>
              <button v-else type="button" class="btn btn-neutral btn-sm fw-normal w-100 text-truncate" @click="previewFile(proof)">{{ proof }}</button>
            </div>
          </div>
        </template>

        <template v-else>
          <div class="panel mb-3">
            <div class="panel-title">Account details</div>
            <div class="text-break">Email: {{ user.email }} (OTP verified)</div>
            <div>Roll number: {{ user.profile.roll_number }}</div>
            <div>Academic level: {{ levelLabel(user) }}</div>
          </div>
          <div class="panel mb-3">
            <div class="panel-title">Guidance needs</div>
            <div>Primary: {{ primaryNeedLabel(user) }}</div>
            <div v-if="secondaryNeedNames(user).length">Secondary: {{ secondaryNeedNames(user).join(', ') }}</div>
            <div v-if="user.profile.other_description">Requirement: {{ user.profile.other_description }}</div>
          </div>
          <div class="form-label">Verification document</div>
          <div v-if="user.profile.document" class="d-flex align-items-center gap-3 mb-3">
            <button type="button" class="btn btn-neutral btn-sm fw-normal flex-grow-1 text-truncate" style="min-width: 0" :title="user.profile.document" @click="previewFile(user.profile.document)">{{ user.profile.document }}</button>
            <a href="#" class="small" @click.prevent="previewFile(user.profile.document)">View file</a>
          </div>
          <div v-else class="text-secondary small mb-3">No document uploaded</div>
        </template>

        <div v-if="isRestricted && user.review_feedback" class="notice notice-danger small mb-3">
          <strong>Restricted:</strong> {{ user.review_feedback.feedback }}
        </div>

        <template v-if="!isPending && mentorships.length">
          <div class="form-label">Mentorships</div>
          <div v-for="m in mentorships" :key="m.id" class="list-row compact muted mb-2">
            <span>
              <strong>{{ isMentor ? 'Mentee' : 'Mentor' }}: {{ counterpart(m).full_name }}</strong>
              <span class="d-block small text-secondary">{{ m.status === 'ACTIVE' ? 'Active' : 'Ended' }} &middot; {{ meetingCount(m) }} {{ meetingCount(m) === 1 ? 'meeting' : 'meetings' }}</span>
            </span>
          </div>
        </template>
      </div>

      <!-- Feedback from both sides -->
      <section v-if="!isPending" class="feedback-column" aria-label="Feedback">
        <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
          <h3 class="section-title">Feedback</h3>
          <div class="d-flex flex-wrap gap-1" role="group" aria-label="Filter feedback">
            <button
              v-for="option in filters"
              :key="option.key"
              type="button"
              class="chip feedback-filter"
              :class="{ active: feedbackFilter === option.key }"
              :aria-pressed="feedbackFilter === option.key"
              @click="feedbackFilter = option.key"
            >
              {{ option.label }} ({{ option.count }})
            </button>
          </div>
        </div>

        <div class="feedback-list">
          <article v-for="entry in visibleFeedback" :key="entry.id" class="feedback-entry">
            <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-1">
              <span class="d-flex align-items-center gap-2">
                <UserAvatar :user="entry.author" :size="28" />
                <span class="fw-semibold small">{{ entry.author.full_name }}</span>
                <span class="status-pill pill-neutral feedback-role">{{ entry.author.role === 'MENTOR' ? 'Mentor' : 'Mentee' }}</span>
              </span>
              <span class="status-pill feedback-role" :class="entry.pillClass">{{ entry.pillLabel }}</span>
            </div>
            <p class="mb-1">"{{ entry.text }}"</p>
            <div class="small text-secondary">{{ entry.context }} &middot; {{ shortDate(entry.at) }}</div>
          </article>
          <p v-if="!visibleFeedback.length" class="panel text-secondary mb-0">No feedback here yet.</p>
        </div>
      </section>
    </div>

    <template #footer>
      <span v-if="!isRestricted" class="small text-secondary me-auto">{{ isPending ? 'Reject' : 'Restrict' }} asks for feedback</span>
      <template v-if="isPending">
        <button type="button" class="btn btn-soft-danger px-4" :disabled="busy" @click="dialog = 'reject'">Reject</button>
        <button type="button" class="btn btn-soft-success px-4" :disabled="busy" @click="accept">Accept</button>
      </template>
      <button v-else-if="isRestricted" type="button" class="btn btn-soft-success px-4" :disabled="busy" @click="lift">Lift restriction</button>
      <button v-else type="button" class="btn btn-soft-danger px-4" :disabled="busy" @click="dialog = 'restrict'">Restrict</button>
    </template>

    <ReasonModal
      v-if="dialog === 'reject'"
      title="Reject application?"
      :subject="user.full_name"
      confirm-label="Reject and send"
      @close="dialog = null"
      @submit="onReason"
    />
    <ReasonModal
      v-if="dialog === 'restrict'"
      title="Restrict account?"
      :subject="user.full_name"
      confirm-label="Restrict and send"
      placeholder="Tell them why this account is being restricted..."
      @close="dialog = null"
      @submit="onReason"
    />
  </BaseModal>
</template>

<style scoped>
.details-layout.two-columns { display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 6fr); gap: 1.5rem; }
.feedback-column { min-width: 0; }
.feedback-filter { padding: 0.05rem 0.6rem; font-size: 0.76rem; }
.feedback-list { display: grid; gap: 0.5rem; }
.feedback-entry { padding: 0.65rem 0.8rem; border: 1px solid var(--line); border-radius: 0.6rem; font-size: 0.9rem; }
.feedback-role { padding: 0 0.5rem; font-size: 0.7rem; }

@media (max-width: 991.98px) {
  .details-layout.two-columns { grid-template-columns: minmax(0, 1fr); }
  .feedback-filter { padding: 0.3rem 0.7rem; font-size: 0.8rem; }
}
</style>
