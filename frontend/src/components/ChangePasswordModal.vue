<script setup>
import { computed, reactive, ref } from 'vue'
import BaseModal from './BaseModal.vue'
import { usePlatformStore } from '@/stores/platform'

const emit = defineEmits(['close'])
const store = usePlatformStore()
const form = reactive({ current: '', next: '', confirm: '' })
const attempted = ref(false)
const errors = computed(() => ({
  current: form.current ? '' : 'Enter your current password.',
  next: form.next.length >= 8 ? '' : 'Use at least 8 characters.',
  confirm: form.confirm && form.confirm === form.next ? '' : 'Passwords do not match.',
}))

function submit() {
  attempted.value = true
  if (Object.values(errors.value).some(Boolean)) return
  store.toast('Password updated.')
  emit('close')
}
</script>

<template>
  <BaseModal title="Change password" @close="emit('close')">
    <form id="password-form" novalidate @submit.prevent="submit">
      <div v-for="(label, key) in { current: 'Current password', next: 'New password', confirm: 'Confirm new password' }" :key="key" class="mb-3">
        <label class="form-label" :for="`pw-${key}`">{{ label }}</label>
        <input
          :id="`pw-${key}`"
          v-model="form[key]"
          type="password"
          class="form-control"
          :class="{ 'is-invalid': attempted && errors[key] }"
          :autocomplete="key === 'current' ? 'current-password' : 'new-password'"
        />
        <div class="invalid-feedback">{{ errors[key] }}</div>
      </div>
    </form>
    <template #footer>
      <button type="button" class="btn btn-neutral" @click="emit('close')">Cancel</button>
      <button type="submit" form="password-form" class="btn btn-primary">Update password</button>
    </template>
  </BaseModal>
</template>
