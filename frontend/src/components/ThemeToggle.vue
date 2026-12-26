<script setup>
import { ref } from 'vue'

const dark = ref(document.documentElement.dataset.bsTheme === 'dark')

function toggle() {
  dark.value = !dark.value
  document.documentElement.dataset.bsTheme = dark.value ? 'dark' : 'light'
  localStorage.setItem('mentoring.theme', dark.value ? 'dark' : 'light')
}
</script>

<template>
  <button type="button" class="btn btn-sm btn-neutral theme-toggle" :title="dark ? 'Use light mode' : 'Use dark mode'"
    :aria-label="dark ? 'Use light mode' : 'Use dark mode'" @click="toggle">
    <i class="bi" :class="dark ? 'bi-sun' : 'bi-moon'" aria-hidden="true"></i>
  </button>
</template>
