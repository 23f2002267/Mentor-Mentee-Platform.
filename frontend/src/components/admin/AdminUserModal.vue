<script setup>
import { computed, ref } from 'vue'
import BaseModal from '@/components/BaseModal.vue'
import ReasonModal from '@/components/ReasonModal.vue'
import StatusPill from '@/components/StatusPill.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { Sentiment } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'
import { shortDate, timeAgo } from '@/utils/format'
import { levelLabel, primaryNeedLabel, secondaryNeedNames } from '@/utils/profile'

// One modal for every admin view of a person: pending registration, pending application, or active account.
const props = defineProps({ userId: { type: String, required: true } })
const emit = defineEmits(['close'])

const store = usePlatformStore()
const user = computed(() => store.userById(props.userId))
const isMentor = computed(() => user.value.role === 'MENTOR')
const isPending = computed(() => user.value.status === 'UNDER_REVIEW')
const isRestricted = computed(() => user.value.status === 'RESTRICTED')

const title = computed(() => {
  if (isPending.value) return isMentor.value ? 'New mentor application' : 'New mentee registration'
  return isMentor.value ? 'Mentor Details' : 'Mentee Details'
})
const joined = computed(() => `${isMentor.value ? 'Applied' : 'Registered'} ${timeAgo(user.value.created_at)}`)

const mentorships = computed(() =>
  store.db.mentorships.filter(
    (m) => (isMentor.value ? m.mentor_id : m.mentee_id) === props.userId && ['ACTIVE', 'ENDED'].includes(m.status),
  ),
)
const counterpart = (m) => store.userById(isMentor.value ? m.mentee_id : m.mentor_id)
const sessionsOf = (m) =>
  store.db.sessions
    .filter((s) => s.mentorship_id === m.id && s.status === 'COMPLETED')
    .sort((a, b) => new Date(b.scheduled_at) - new Date(a.scheduled_at))

const dialog = ref(null) // 'reject' | 'restrict'

function accept() {
  store.approveUser(props.userId)
  emit('close')
}
function onReason(payload) {
  if (dialog.value === 'reject') store.rejectUser(props.userId, payload)
  else store.restrictUser(props.userId, payload)
  dialog.value = null
  emit('close')
}
function lift() {
  store.liftRestriction(props.userId)
  emit('close')
}
function previewFile() {
  store.toast('Demo mode: uploaded files are not stored yet.', 'warning')
}
const isLink = (proof) => !/\.(pdf|jpe?g|png)$/i.test(proof)
const proofHref = (proof) => (proof.startsWith('http') ? proof : `https://${proof}`)
</script>

<template>
  <BaseModal :title="title" @close="emit('close')">
    <div class="d-flex align-items-center gap-3 mb-3">
      <UserAvatar :user="user" :size="72" />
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
          <a v-if="isLink(proof)" class="btn btn-neutral fw-normal w-100 text-truncate" :href="proofHref(proof)" target="_blank" rel="noopener noreferrer">{{ proof }}</a>
          <button v-else type="button" class="btn btn-neutral fw-normal w-100 text-truncate" @click="previewFile">{{ proof }}</button>
        </div>
      </div>
    </template>

    <template v-else>
      <div class="panel mb-3">
        <div class="panel-title">Account details</div>
        <div>Email: {{ user.email }} (OTP verified)</div>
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
      <div class="d-flex align-items-center gap-3 mb-3">
        <button type="button" class="btn btn-neutral fw-normal flex-grow-1" @click="previewFile">{{ user.profile.document }}</button>
        <a href="#" class="small" @click.prevent="previewFile">View file</a>
      </div>
    </template>

    <div v-if="isRestricted && user.review_feedback" class="notice notice-danger small mb-3">
      <strong>Restricted:</strong> {{ user.review_feedback.feedback }}
    </div>

    <!-- Meeting counts and qualitative feedback from both sides (US-13) -->
    <div v-if="!isPending && mentorships.length" class="mb-1">
      <div class="form-label">Mentorship and session history</div>
      <div v-for="m in mentorships" :key="m.id" class="panel mb-2">
        <div class="panel-title">
          {{ isMentor ? 'Mentee' : 'Mentor' }}: {{ counterpart(m).full_name }}
          <span class="fw-normal text-secondary">
            &middot; {{ m.status === 'ACTIVE' ? 'Active' : 'Ended' }} &middot; {{ sessionsOf(m).length }} meetings
          </span>
        </div>
        <div v-for="s in sessionsOf(m)" :key="s.id" class="small border-top pt-1 mt-1">
          <strong>{{ s.topic }}</strong> &middot; {{ shortDate(s.scheduled_at) }}
          <div v-if="s.feedback">Mentee ({{ Sentiment[s.feedback.sentiment] }}): "{{ s.feedback.comment }}"</div>
          <div v-if="s.mentor_log">Mentor: "{{ s.mentor_log.notes }}"</div>
          <div v-if="!s.feedback && !s.mentor_log" class="text-secondary">No feedback yet</div>
        </div>
      </div>
    </div>

    <template #footer>
      <span v-if="!isRestricted" class="small text-secondary me-auto">{{ isPending ? 'Reject' : 'Restrict' }} asks for feedback</span>
      <template v-if="isPending">
        <button type="button" class="btn btn-soft-danger px-4" @click="dialog = 'reject'">Reject</button>
        <button type="button" class="btn btn-soft-success px-4" @click="accept">Accept</button>
      </template>
      <button v-else-if="isRestricted" type="button" class="btn btn-soft-success px-4" @click="lift">Lift restriction</button>
      <button v-else type="button" class="btn btn-soft-danger px-4" @click="dialog = 'restrict'">Restrict</button>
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
