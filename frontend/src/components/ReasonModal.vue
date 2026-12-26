<script setup>
import { computed, ref } from 'vue'
import BaseModal from './BaseModal.vue'
import { RejectReasons } from '@/constants/enums'

// Reject / restrict dialog: a reason and required feedback sent to the person affected.
defineProps({
  title: { type: String, required: true },
  subject: { type: String, required: true },
  confirmLabel: { type: String, required: true },
  placeholder: { type: String, default: 'Tell the applicant what to fix before reapplying...' },
})
const emit = defineEmits(['close', 'submit'])

const reason = ref('')
const feedback = ref('')
const attempted = ref(false)
const valid = computed(() => reason.value && feedback.value.trim())

function submit() {
  attempted.value = true
  if (valid.value) emit('submit', { reason: reason.value, feedback: feedback.value.trim() })
}
</script>

<template>
  <BaseModal :title="title" @close="emit('close')">
    <form id="reason-form" novalidate @submit.prevent="submit">
      <p class="small text-secondary">{{ subject }} will be notified by email with your feedback.</p>
      <div class="mb-3">
        <label class="form-label" for="reason-select">Reason</label>
        <select id="reason-select" v-model="reason" class="form-select" :class="{ 'is-invalid': attempted && !reason }">
          <option value="" disabled>Select a reason</option>
          <option v-for="r in RejectReasons" :key="r" :value="r">{{ r }}</option>
        </select>
        <div class="invalid-feedback">Select a reason.</div>
      </div>
      <div>
        <label class="form-label" for="reason-feedback">Feedback (required)</label>
        <textarea 
          maxlength="100"
          id="reason-feedback"
          v-model="feedback"
          rows="4"
          class="form-control"
          :class="{ 'is-invalid': attempted && !feedback.trim() }"
          :placeholder="placeholder"
        ></textarea>
        <div class="invalid-feedback">Feedback is required.</div>
      </div>
    </form>
    <template #footer>
      <button type="button" class="btn btn-neutral" @click="emit('close')">Cancel</button>
      <button type="submit" form="reason-form" class="btn btn-primary">{{ confirmLabel }}</button>
    </template>
  </BaseModal>
</template>
