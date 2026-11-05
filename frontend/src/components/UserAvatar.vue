<script setup>
import { computed } from 'vue'
import { initials } from '@/utils/format'

const props = defineProps({
  user: { type: Object, required: true },
  size: { type: Number, default: 64 },
})
const style = computed(() => ({
  width: `${props.size}px`,
  height: `${props.size}px`,
  fontSize: `${Math.max(11, props.size * 0.28)}px`,
}))
</script>

<template>
  <span class="avatar" :style="style">
    <img v-if="user.photo" :src="user.photo" :alt="`${user.full_name}'s photo`" />
    <template v-else>{{ initials(user.full_name) }}</template>
  </span>
</template>
