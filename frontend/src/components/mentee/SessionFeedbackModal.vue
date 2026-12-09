<script setup>
import { ref } from 'vue'
import BaseModal from '@/components/BaseModal.vue'
import { Sentiment } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'
import { duration, shortDate } from '@/utils/format'

const props = defineProps({ session: { type: Object, required: true } })
const emit = defineEmits(['close'])

const store = usePlatformStore()
const sentiment = ref('')
const comment = ref('')
const attempted = ref(false)
const selectedClass = { POSITIVE: 'btn-soft-success', NEUTRAL: 'btn-soft-warning', NEGATIVE: 'btn-soft-danger' }

const busy = ref(false)
async function submit() {
  attempted.value = true
  if (!sentiment.value || !comment.value.trim() || busy.value) return
  busy.value = true
  const saved = await store.submitSessionFeedback(props.session.id, sentiment.value, comment.value.trim())
  busy.value = false
  if (saved) emit('close')
}
</script>

<template>
  <BaseModal title="How was your session?" @close="emit('close')">
    <form id="feedback-form" novalidate @submit.prevent="submit">
      <p class="small text-secondary">
        {{ session.topic }} with {{ store.sessionMentor(session).full_name }} &middot; {{ shortDate(session.scheduled_at) }} &middot; {{ duration(session.duration_mins) }}
      </p>
      <fieldset class="mb-3">
        <legend class="form-label">Overall experience</legend>
        <div class="d-flex gap-2">
          <button
            v-for="(label, key) in Sentiment"
            :key="key"
            type="button"
            class="btn flex-fill rounded-pill"
            :class="sentiment === key ? selectedClass[key] : 'btn-neutral fw-normal'"
            :aria-pressed="sentiment === key"
            @click="sentiment = key"
          >
            {{ label }}
          </button>
        </div>
        <div v-if="attempted && !sentiment" class="text-danger small mt-1">Choose one option.</div>
      </fieldset>
      <label class="form-label" for="feedback-comment">Your feedback</label>
      <textarea
        id="feedback-comment"
        v-model="comment"
        rows="4"
        class="form-control"
        :class="{ 'is-invalid': attempted && !comment.trim() }"
        placeholder="What went well? What could be better?"
      ></textarea>
      <div class="invalid-feedback">Write a short note.</div>
    </form>
    <template #footer>
      <button type="button" class="btn btn-neutral px-4" @click="emit('close')">Skip</button>
      <button type="submit" form="feedback-form" class="btn btn-soft-info px-4">Submit</button>
    </template>
  </BaseModal>
</template>
