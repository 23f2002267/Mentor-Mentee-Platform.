<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AppBrand from '@/components/AppBrand.vue'
import ThemeToggle from '@/components/ThemeToggle.vue'
import { usePlatformStore } from '@/stores/platform'

const route = useRoute()
const store = usePlatformStore()
const showFooter = computed(() => route.meta.footer)
</script>

<template>
  <div class="d-flex flex-column min-vh-100">
    <header class="app-header">
      <AppBrand />
      <nav class="ms-auto d-flex align-items-center gap-3 small">
        <ThemeToggle />
        <template v-if="store.currentUser">
          <RouterLink class="btn btn-outline-primary btn-sm" :to="store.homeRoute()">Dashboard</RouterLink>
        </template>
        <template v-else-if="route.name === 'landing'">
          <RouterLink class="text-secondary text-decoration-none d-none d-md-inline" :to="{ hash: '#about' }">About</RouterLink>
          <RouterLink class="text-secondary text-decoration-none d-none d-md-inline" :to="{ hash: '#how-it-works' }">How it works</RouterLink>
          <RouterLink class="text-secondary text-decoration-none d-none d-md-inline" :to="{ hash: '#faq' }">FAQ</RouterLink>
          <RouterLink class="btn btn-outline-primary btn-sm" to="/login">Log in</RouterLink>
        </template>
        <RouterLink v-else-if="route.name === 'login'" class="text-secondary" to="/help">Help</RouterLink>
        <template v-else>
          <RouterLink class="text-secondary" to="/help">Help</RouterLink>
          <RouterLink class="text-secondary" to="/login">Log in</RouterLink>
        </template>
      </nav>
    </header>
    <main class="flex-grow-1">
      <RouterView />
    </main>
    <footer v-if="showFooter" class="public-footer">
      <RouterLink to="/help">Help</RouterLink>
      <span class="mx-2">&middot;</span>
      <RouterLink to="/privacy">Privacy</RouterLink>
      <span class="mx-2">&middot;</span>
      <RouterLink :to="{ path: '/login', query: { email: 'admin@study.iitm.ac.in' } }">Admin login</RouterLink>
    </footer>
  </div>
</template>
