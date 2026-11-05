<script setup>
defineProps({
  title: { type: String, default: 'Student Mentoring & Career Support' },
  to: { type: String, default: '/' },
})
</script>

<template>
  <RouterLink :to="to" class="brand-link">
    <span class="brand-badge">IITM BS</span>
    <span class="brand-title">{{ title }}</span>
  </RouterLink>
</template>
