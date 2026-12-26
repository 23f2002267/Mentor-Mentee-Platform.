<script setup>
import { ref } from 'vue'
import BaseModal from './BaseModal.vue'
import { EndReason } from '@/constants/enums'

const emit = defineEmits(['close', 'submit'])

const reason = ref('')
const feedback = ref('')
const attempted = ref(false)

function submit() {
  attempted.value = true
  if (reason.value && feedback.value.trim()) {
    emit('submit', { reason: reason.value, feedback: feedback.value.trim() })
  }
}
</script>

<template>
  <BaseModal title="End this mentorship?" @close="emit('close')">
    <form id="end-form" novalidate @submit.prevent="submit">
      <div class="mb-3">
        <label class="form-label" for="end-reason">Reason for ending</label>
        <select id="end-reason" v-model="reason" class="form-select" :class="{ 'is-invalid': attempted && !reason }">
          <option value="" disabled>Select a reason</option>
          <option v-for="(label, key) in EndReason" :key="key" :value="key">{{ label }}</option>
        </select>
        <div class="invalid-feedback">Select a reason.</div>
      </div>
      <div class="mb-3">
        <label class="form-label" for="end-feedback">Exit feedback (required)</label>
        <textarea
          maxlength="200"
          id="end-feedback"
          v-model="feedback"
          rows="4"
          class="form-control"
          :class="{ 'is-invalid': attempted && !feedback.trim() }"
          placeholder="Summarise outcomes and why the mentorship is ending..."
        ></textarea>
        <div class="invalid-feedback">Exit feedback is required.</div>
      </div>
      <div class="notice notice-warning small">
        <i class="bi bi-info-circle" aria-hidden="true"></i>
        The other person must confirm. Mentor-initiated requests wait for mentee verification; mentee-initiated requests give the mentor 5 days.
      </div>
    </form>
    <template #footer>
      <button type="button" class="btn btn-neutral" @click="emit('close')">Cancel</button>
      <button type="submit" form="end-form" class="btn btn-primary">Submit request</button>
    </template>
  </BaseModal>
</template>
