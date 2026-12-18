<script setup>
import { usePlatformStore } from '@/stores/platform'

const store = usePlatformStore()
</script>

<template>
  <RouterView v-slot="{ Component }">
    <transition name="fade" mode="out-in" >
      <component :is="Component" />
    </transition>
  </RouterView>
  <div class="toast-host" aria-live="polite">
    <div
      v-for="t in store.toasts"
      :key="t.id"
      class="notice shadow-sm bg-white"
      :class="t.variant === 'warning' ? 'notice-warning' : 'notice-success'"
    >
      {{ t.text }}
    </div>
  </div>
</template>
