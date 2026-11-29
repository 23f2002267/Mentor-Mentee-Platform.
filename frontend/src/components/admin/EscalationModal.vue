<script setup>
import { computed, onMounted, ref } from 'vue'
import BaseModal from '@/components/BaseModal.vue'
import ReasonModal from '@/components/ReasonModal.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { usePlatformStore } from '@/stores/platform'
import { levelLabel } from '@/utils/profile'

const props = defineProps({ escalation: { type: Object, required: true } })
const emit = defineEmits(['close'])

const store = usePlatformStore()
const isStalled = computed(() => props.escalation.type === 'STALLED')
const mentee = computed(() => props.escalation.mentee)
const author = computed(() => ({ full_name: props.escalation.author_name }))
const mentor = computed(() => (props.escalation.mentor_name ? { full_name: props.escalation.mentor_name } : null))

// Verified mentors with a free slot, to pick from when assigning.
const availableMentors = ref([])
onMounted(async () => {
  if (!isStalled.value) return
  try {
    availableMentors.value = await store.loadAvailableMentors()
  } catch (error) {
    store.toast(error.message, 'warning')
  }
})

const title = computed(() => (isStalled.value ? `Request from ${mentee.value.full_name}` : `Author : ${author.value.full_name}`))

const mentorId = ref('')
const attempted = ref(false)
const rejecting = ref(false)

const busy = ref(false)
async function resolve() {
  if (busy.value) return
  let done
  if (isStalled.value) {
    attempted.value = true
    if (!mentorId.value) return
    busy.value = true
    done = await store.assignMentorManually(props.escalation.id, availableMentors.value.find((m) => m.id === mentorId.value))
  } else {
    busy.value = true
    done = await store.resolveConflict(props.escalation.id)
  }
  busy.value = false
  if (done) emit('close')
}

async function onReject(payload) {
  if (busy.value) return
  busy.value = true
  const done = await store.rejectEscalation(props.escalation.id, payload)
  busy.value = false
  rejecting.value = false
  if (done) emit('close')
}
</script>

<template>
  <BaseModal :title="title" @close="emit('close')">
    <template v-if="isStalled">
      <div class="d-flex align-items-center gap-3 mb-3">
        <UserAvatar :user="mentee" :size="72" />
        <div class="fw-bold">{{ mentee.full_name }}</div>
      </div>
      <div class="panel mb-3">
        <div class="panel-title">Student</div>
        <div>{{ levelLabel(mentee) }}</div>
        <div>{{ mentee.email }}</div>
        <div>Interests: {{ mentee.profile.interests.join(', ') || 'Not added' }}</div>
      </div>
      <div class="panel mb-3">
        <div class="panel-title">Request message</div>
        <div>"{{ escalation.message }}"</div>
        <div>Why unassigned: {{ escalation.reason }}</div>
      </div>
      <label class="form-label" for="assign-mentor">Assign a mentor manually</label>
      <select id="assign-mentor" v-model="mentorId" class="form-select" :class="{ 'is-invalid': attempted && !mentorId }">
        <option value="" disabled>Select a verified mentor</option>
        <option v-for="m in availableMentors" :key="m.id" :value="m.id">
          {{ m.full_name }} ({{ m.profile.current_role }})
        </option>
      </select>
      <div class="invalid-feedback">Pick a mentor to resolve this request.</div>
    </template>

    <template v-else>
      <p class="mb-1"><strong>Mentor :</strong> {{ mentor?.full_name }}</p>
      <p class="mb-3"><strong>Mentee :</strong> {{ mentee.full_name }}</p>
      <div class="panel">
        <div class="panel-title">Feedback message</div>
        <div>"{{ escalation.message }}"</div>
        <div>Wants: {{ escalation.wants }}</div>
      </div>
    </template>

    <template #footer>
      <span class="small text-secondary me-auto">Reject asks for feedback</span>
      <button type="button" class="btn btn-soft-danger px-4" :disabled="busy" @click="rejecting = true">Reject</button>
      <button type="button" class="btn btn-soft-success px-4" :disabled="busy" @click="resolve">Resolve</button>
    </template>

    <ReasonModal
      v-if="rejecting"
      title="Reject request?"
      :subject="author.full_name"
      confirm-label="Reject and send"
      placeholder="Explain why this request is being rejected..."
      @close="rejecting = false"
      @submit="onReject"
    />
  </BaseModal>
</template>
