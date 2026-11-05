<script setup>
import { computed, ref } from 'vue'
import UserAvatar from './UserAvatar.vue'
import { usePlatformStore } from '@/stores/platform'

const MAX_PHOTO_BYTES = 1024 * 1024

const photo = defineModel('photo', { type: String, default: null })
const props = defineProps({
  name: { type: String, required: true },
  subtitle: { type: String, required: true },
  verified: Boolean,
})

const store = usePlatformStore()
const input = ref(null)
const previewUser = computed(() => ({ full_name: props.name, photo: photo.value }))

function onPick(event) {
  const file = event.target.files[0]
  event.target.value = ''
  if (!file) return
  if (!file.type.startsWith('image/') || file.size > MAX_PHOTO_BYTES) {
    store.toast('Choose an image smaller than 1 MB.', 'warning')
    return
  }
  const reader = new FileReader()
  reader.onload = () => {
    photo.value = reader.result
  }
  reader.readAsDataURL(file)
}
</script>

<template>
  <div class="panel text-center h-100 d-flex flex-column align-items-center justify-content-center gap-2 py-4">
    <UserAvatar :user="previewUser" :size="100" />
    <div class="fw-bold mt-2">{{ name }}</div>
    <div :class="verified ? 'text-success' : 'text-secondary'">{{ subtitle }}</div>
    <input ref="input" type="file" accept="image/*" class="d-none" aria-label="Upload a photo" @change="onPick" />
    <button type="button" class="btn btn-neutral btn-sm mt-1" @click="input.click()">Change photo</button>
  </div>
</template>
