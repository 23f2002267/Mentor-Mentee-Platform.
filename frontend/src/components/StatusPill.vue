<script setup>
import { computed } from 'vue'

const props = defineProps({ status: { type: String, required: true } })

const display = {
  VERIFIED: ['Verified', 'pill-success', 'bi-patch-check-fill'],
  UNDER_REVIEW: ['Pending review', 'pill-warning', 'bi-hourglass-split'],
  REJECTED: ['Rejected', 'pill-danger', 'bi-x-circle'],
  RESTRICTED: ['Restricted', 'pill-danger', 'bi-slash-circle'],
  ACTIVE: ['Matched & Active', 'pill-success', 'bi-check-circle'],
  POSITIVE: ['Positive', 'pill-success', 'bi-emoji-smile'],
  NEUTRAL: ['Neutral', 'pill-warning', 'bi-emoji-neutral'],
  NEGATIVE: ['Negative', 'pill-danger', 'bi-emoji-frown'],
}
const item = computed(() => display[props.status] ?? [props.status, 'pill-neutral', ''])
</script>

<template>
  <span class="status-pill" :class="item[1]">
    <i v-if="item[2]" class="bi" :class="item[2]" aria-hidden="true"></i>{{ item[0] }}
  </span>
</template>
