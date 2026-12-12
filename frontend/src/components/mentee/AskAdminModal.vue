<script setup>
import { computed, ref } from 'vue'
import BaseModal from '@/components/BaseModal.vue'
import { usePlatformStore } from '@/stores/platform'
import { needsSummary } from '@/utils/profile'

const emit = defineEmits(['close'])
const store = usePlatformStore()
const me = computed(() => store.currentUser)
const topic = ref(needsSummary(me.value).at(-1) ?? '')
const message = ref(me.value.profile.other_description ?? '')
const attempted = ref(false)

const busy = ref(false)
async function submit() {
  attempted.value = true
  if (!topic.value.trim() || !message.value.trim() || busy.value) return
  busy.value = true
  await store.askAdminForMentor(me.value.id, topic.value.trim(), message.value.trim())
  busy.value = false
  emit('close')
}
</script>

<template>
  <BaseModal title="Ask Admin for a mentor" @close="emit('close')">
    <form id="ask-admin-form" novalidate @submit.prevent="submit">
      <p class="small text-secondary">An administrator will look for a suitable mentor and pair you manually.</p>
      <div class="mb-3">
        <label class="form-label" for="ask-topic">What do you want help with?</label>
        <input id="ask-topic" maxlength="50" v-model="topic" class="form-control" :class="{ 'is-invalid': attempted && !topic.trim() }" />
        <div class="invalid-feedback">Add a topic.</div>
      </div>
      <label class="form-label" for="ask-message">Message</label>
      <textarea maxlength="200"id="ask-message" v-model="message" rows="4" class="form-control" :class="{ 'is-invalid': attempted && !message.trim() }" placeholder="Share your goals and any mentor preferences."></textarea>
      <div class="invalid-feedback">Add a short message.</div>
    </form>
    <template #footer>
      <button type="button" class="btn btn-neutral" @click="emit('close')">Cancel</button>
      <button type="submit" form="ask-admin-form" class="btn btn-primary">Send to Admin</button>
    </template>
  </BaseModal>
</template>
