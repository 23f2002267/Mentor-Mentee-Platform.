<script setup>
import { computed } from 'vue'
import { initials } from '@/utils/format'

const props = defineProps({
  user: { type: Object, required: true },
  size: { type: Number, default: 64 },
})

const photoUrl = computed(() => {
  if (!props.user.photo) return null
  if (props.user.photo.startsWith('http')) {
    const path = props.user.photo.replace(/^https?:\/\/localhost:8000/, '')
    if (!path.startsWith('http')) {
      const baseUrl = (import.meta.env.VITE_API_URL || '').replace(/\/api\/?$/, '')
      return `${baseUrl}${path}`
    }
    return props.user.photo
  }
  const baseUrl = (import.meta.env.VITE_API_URL || '').replace(/\/api\/?$/, '')
  return `${baseUrl}${props.user.photo}`
})

const style = computed(() => ({
  width: `${props.size}px`,
  height: `${props.size}px`,
  fontSize: `${Math.max(11, props.size * 0.28)}px`,
}))
</script>

<template>
  <span class="avatar" :style="style">
    <img v-if="photoUrl" :src="photoUrl" :alt="`${user.full_name}'s photo`" />
    <template v-else>{{ initials(user.full_name) }}</template>
  </span>
</template>
