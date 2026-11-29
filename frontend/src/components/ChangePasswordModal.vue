<script setup>
import { computed, reactive, ref, watch } from 'vue'
import BaseModal from './BaseModal.vue'
import { usePlatformStore } from '@/stores/platform'

defineProps({ temporary: Boolean }) // the account still has the temporary password emailed at sign-up
const emit = defineEmits(['close'])
const store = usePlatformStore()
const form = reactive({ current: '', next: '', confirm: '' })
const attempted = ref(false)
const serverError = ref('')
const busy = ref(false)
const errors = computed(() => ({
  current: !form.current ? 'Enter your current password.' : serverError.value,
  next: form.next.length >= 8 ? '' : 'Use at least 8 characters.',
  confirm: form.confirm && form.confirm === form.next ? '' : 'Passwords do not match.',
}))

watch(() => form.current, () => (serverError.value = ''))

async function submit() {
  attempted.value = true
  if (Object.values(errors.value).some(Boolean) || busy.value) return
  busy.value = true
  try {
    await store.changePassword(form.current, form.next)
    emit('close')
  } catch (error) {
    if (error.code === 'WRONG_PASSWORD') serverError.value = error.message
    else store.toast(error.message, 'warning')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <BaseModal title="Change password" @close="emit('close')">
    <form id="password-form" novalidate @submit.prevent="submit">
      <p v-if="temporary" class="notice notice-info small">
        You signed up without choosing a password. Enter the temporary password we emailed you, then choose your own.
      </p>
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
      <button type="submit" form="password-form" class="btn btn-primary" :disabled="busy">Update password</button>
    </template>
  </BaseModal>
</template>
