<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { usePlatformStore } from '@/stores/platform'
import { timeAgo } from '@/utils/format'

const store = usePlatformStore()
const root = ref(null)
const open = ref(false)

const items = computed(() => store.notificationsFor(store.currentUser.id))
const unread = computed(() => items.value.filter((n) => !n.read).length)
// Keep the unread highlight visible while the menu is open; clear it on close.
function toggle() {
  if (open.value) store.markNotificationsRead(store.currentUser.id)
  open.value = !open.value
}
function close() {
  if (!open.value) return
  store.markNotificationsRead(store.currentUser.id)
  open.value = false
}
function onDocumentClick(event) {
  if (!root.value?.contains(event.target)) close()
}
onMounted(() => document.addEventListener('click', onDocumentClick))
onBeforeUnmount(() => document.removeEventListener('click', onDocumentClick))
</script>

<template>
  <div ref="root" class="position-relative">
    <button
      type="button"
      class="bell-btn"
      :aria-label="`Notifications, ${unread} unread`"
      :aria-expanded="open"
      @click="toggle"
    >
      <i class="bi bi-bell-fill" aria-hidden="true"></i>
      <span v-if="unread" class="bell-count">{{ unread }}</span>
    </button>
    <div v-if="open" class="bell-menu">
      <div v-if="!items.length" class="bell-item text-secondary">You're all caught up.</div>
      <template v-for="item in items" :key="item.id">
        <RouterLink v-if="item.link" :to="item.link" :class="{ unread: !item.read }" @click="close">
          {{ item.text }}
          <div class="text-secondary small">{{ timeAgo(item.created_at) }}</div>
        </RouterLink>
        <div v-else class="bell-item" :class="{ unread: !item.read }">
          {{ item.text }}
          <div class="text-secondary small">{{ timeAgo(item.created_at) }}</div>
        </div>
      </template>
    </div>
  </div>
</template>
