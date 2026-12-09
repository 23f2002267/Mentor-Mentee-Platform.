<script setup>
import { dateTime, duration } from '@/utils/format'

defineProps({
  session: { type: Object, required: true },
  counterpart: { type: Object, required: true },
  to: { type: String, default: '' },
})
</script>

<template>
  <component :is="to ? 'RouterLink' : 'div'" :to="to || undefined" class="session-banner">
    <div class="d-flex flex-wrap align-items-center justify-content-between gap-2">
      <div>
        <strong>Next session</strong>
        <span class="dot-sep">{{ session.topic }} with {{ counterpart.full_name }}</span>
        <span class="dot-sep">{{ dateTime(session.scheduled_at) }}</span>
        <span class="dot-sep">{{ duration(session.duration_mins) }}</span>
      </div>
      <div v-if="$slots.default" class="d-flex gap-2"><slot /></div>
    </div>
  </component>
</template>
