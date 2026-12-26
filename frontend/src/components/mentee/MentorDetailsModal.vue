<script setup>
import { computed, ref } from 'vue'
import BaseModal from '@/components/BaseModal.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { aiApi } from '@/api/ai'
import { MESSAGE_LIMIT, MentorTags } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'

const MAX_OPEN_REQUESTS = 3

const props = defineProps({ mentor: { type: Object, required: true } })
const emit = defineEmits(['close'])

const store = usePlatformStore()
const me = computed(() => store.currentUser)
const message = ref('')
const attempted = ref(false)

const hasMentor = computed(() => !!store.activeMentorshipForMentee(me.value.id))
const openRequests = computed(() => store.openRequestsForMentee(me.value.id))
const alreadyRequested = computed(() => openRequests.value.some((r) => r.mentor_id === props.mentor.id))
const blockedReason = computed(() => {
  if (hasMentor.value) return 'You already have an active mentor.'
  if (alreadyRequested.value) return 'You have already sent this mentor a request.'
  if (openRequests.value.length >= MAX_OPEN_REQUESTS) return `You can have up to ${MAX_OPEN_REQUESTS} open requests. Withdraw one to send another.`
  return ''
})

const tagsIn = (group) => props.mentor.profile.tags.filter((t) => MentorTags[group].includes(t)).join(', ') || 'none'

const busy = ref(false)
const aiBusy = ref(false)
const matchReasons = ref([])

async function draftWithAi() {
  if (aiBusy.value) return
  aiBusy.value = true
  try {
    const result = await aiApi.draftRequest(props.mentor.id)
    message.value = result.draft_message.slice(0, MESSAGE_LIMIT)
    matchReasons.value = result.match_reasons ?? []
  } catch (error) {
    store.toast(error.message, 'warning')
  } finally {
    aiBusy.value = false
  }
}

async function submit() {
  attempted.value = true
  if (blockedReason.value || !message.value.trim() || busy.value) return
  busy.value = true
  const sent = await store.requestMentor(me.value.id, props.mentor.id, message.value.trim())
  busy.value = false
  if (sent) emit('close')
}
</script>

<template>
  <BaseModal title="Mentor Details" @close="emit('close')">
    <div class="d-flex align-items-center gap-3 mb-3">
      <UserAvatar :user="mentor" :size="72" />
      <div>
        <div class="fw-bold">{{ mentor.full_name }}</div>
        <div class="small text-secondary">
          {{ mentor.profile.current_role }} &middot; Batch of {{ mentor.profile.graduation_year }} &middot; {{ mentor.profile.years_experience }} years experience
        </div>
      </div>
    </div>
    <div class="panel mb-3">
      <div class="panel-title">About</div>
      {{ mentor.profile.about || 'This mentor has not added a bio yet.' }}
    </div>
    <div class="panel mb-3">
      <div class="panel-title">Can help with</div>
      <div>Jobs: {{ tagsIn('jobs') }}</div>
      <div>Skills: {{ tagsIn('skills') }}</div>
      <div>Further study: {{ tagsIn('study') }}</div>
      <div>Availability: {{ mentor.profile.availability }}</div>
    </div>
    <div v-if="blockedReason" class="notice notice-info small">{{ blockedReason }}</div>
    <form v-else id="request-form" novalidate @submit.prevent="submit">
      <div class="d-flex align-items-center justify-content-between gap-2">
        <label class="form-label" for="request-message">Message (max {{ MESSAGE_LIMIT }} characters)</label>
        <button type="button" class="btn btn-sm btn-soft-info" :disabled="aiBusy" @click="draftWithAi">
          <span v-if="aiBusy" class="spinner-border spinner-border-sm" aria-hidden="true"></span>
          <i v-else class="bi bi-stars" aria-hidden="true"></i>
          Draft with AI
        </button>
      </div>
      <textarea
        id="request-message"
        v-model="message"
        rows="4"
        :maxlength="MESSAGE_LIMIT"
        class="form-control"
        :class="{ 'is-invalid': attempted && !message.trim() }"
        placeholder="e.g. Preparing for SDE internship interviews, need help with DSA and mock rounds."
      ></textarea>
      <div class="invalid-feedback">Tell the mentor what you need.</div>
      <div class="field-hint text-end">{{ message.length }} / {{ MESSAGE_LIMIT }}</div>
      <ul v-if="matchReasons.length" class="small text-secondary mt-2 mb-0">
        <li v-for="reason in matchReasons" :key="reason">{{ reason }}</li>
      </ul>
    </form>
    <template #footer>
      <button type="button" class="btn btn-neutral" @click="emit('close')">{{ blockedReason ? 'Close' : 'Cancel' }}</button>
      <button v-if="!blockedReason" type="submit" form="request-form" class="btn btn-soft-success px-4">Request</button>
    </template>
  </BaseModal>
</template>
