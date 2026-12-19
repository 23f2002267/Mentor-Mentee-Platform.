<script setup>
import { computed, onMounted, ref } from 'vue'
import BaseModal from '@/components/BaseModal.vue'
import ReasonModal from '@/components/ReasonModal.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { aiApi } from '@/api/ai'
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
const aiBrief = ref(null)
const aiRecommendations = ref([])
const aiBusy = ref(false)
onMounted(async () => {
  const cacheKey = `ai_escalation:${props.escalation.id}`
  const cached = JSON.parse(sessionStorage.getItem(cacheKey) || 'null')
  if (isStalled.value) {
    store.loadAvailableMentors().then(res => {
      availableMentors.value = res
    }).catch(err => store.toast(err.message, 'warning'))
  }
  if (cached) {
    aiRecommendations.value = cached.recommendations || []
    aiBrief.value = cached.brief || null
    return
  }
  aiBusy.value = true
  try {
    if (isStalled.value) {
      try {
        availableMentors.value = await store.loadAvailableMentors()
      } catch (error) {
        store.toast(error.message, 'warning')
      }
      try {
        const result = await aiApi.recommendMentors(props.escalation.id)
        aiRecommendations.value = result.recommendations
        sessionStorage.setItem(cacheKey, JSON.stringify({ recommendations: result.recommendations }))
      } catch (error) {
        store.toast(error.message, 'warning')
      }
    } else {
      aiBrief.value = await aiApi.escalationBrief(props.escalation.id)
      sessionStorage.setItem(cacheKey, JSON.stringify({ brief: aiBrief.value }))
    }
  } catch (error) {
    store.toast(error.message, 'warning')
  } finally {
    aiBusy.value = false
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
        <div>Topic: {{ escalation.requested_topic }}</div>
        <div>"{{ escalation.message }}"</div>
      </div>
      <div v-if="aiBusy" class="panel mb-3 text-secondary">
        <span class="spinner-border spinner-border-sm" aria-hidden="true"></span> Finding AI recommendations...
      </div>
      <div v-else-if="aiRecommendations.length" class="panel mb-3">
        <div class="panel-title">AI recommended mentors</div>
        <button
          v-for="recommendation in aiRecommendations"
          :key="recommendation.mentor_id"
          type="button"
          class="btn btn-soft-info w-100 text-start mb-2"
          @click="mentorId = recommendation.mentor_id"
        >
          <strong>{{ recommendation.full_name }}</strong><br />
          <span class="small">{{ recommendation.match_reason }}</span>
        </button>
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
      <div v-if="aiBusy" class="panel mt-3 text-secondary">
        <span class="spinner-border spinner-border-sm" aria-hidden="true"></span> Building AI case brief...
      </div>
      <div v-else-if="aiBrief" class="panel mt-3">
        <div class="panel-title">AI case brief · {{ aiBrief.recommended_action }}</div>
        <ul class="mb-2"><li v-for="bullet in aiBrief.summary_bullets" :key="bullet">{{ bullet }}</li></ul>
        <div class="small">{{ aiBrief.rationale }}</div>
      </div>
    </template>

    <template #footer>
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
