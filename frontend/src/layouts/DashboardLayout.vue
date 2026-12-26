<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppBrand from '@/components/AppBrand.vue'
import ChangePasswordModal from '@/components/ChangePasswordModal.vue'
import ChatWidget from '@/components/chat/ChatWidget.vue'
import AiAssistantWidget from '@/components/AiAssistantWidget.vue'
import NotificationBell from '@/components/NotificationBell.vue'
import StatusPill from '@/components/StatusPill.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import ThemeToggle from '@/components/ThemeToggle.vue'
import { usePlatformStore } from '@/stores/platform'

const store = usePlatformStore()
const route = useRoute()
const router = useRouter()

const user = computed(() => store.currentUser)
const isVerified = computed(() => user.value?.status === 'VERIFIED')
const isAdmin = computed(() => user.value?.role === 'ADMIN')
// The chat page already shows the conversation, so the floating widget steps aside there.
// A mentor who signed up without a password is asked to replace the emailed temporary one (once per visit).
const passwordPromptDismissed = ref(false)
const showPasswordPrompt = computed(() => Boolean(user.value?.must_change_password) && !passwordPromptDismissed.value)
const showChatWidget = computed(() => !isAdmin.value && isVerified.value && !route.name?.toString().endsWith('-chat'))

const navItems = computed(() => {
  if (!user.value) return []
  if (user.value.role === 'ADMIN') {
    const escalations = store.openEscalations('STALLED').length + store.openEscalations('CONFLICT').length
    return [
      { to: '/admin/dashboard', label: 'Dashboard', icon: 'bi-speedometer2' },
      { to: '/admin/mentors', label: 'Mentors', icon: 'bi-person-badge' },
      { to: '/admin/mentees', label: 'Mentees', icon: 'bi-mortarboard' },
      { to: '/admin/escalations', label: 'Escalation', icon: 'bi-exclamation-triangle', count: escalations },
    ]
  }
  // Until an admin approves the account, only Dashboard and Profile are reachable.
  if (!isVerified.value) {
    const base = user.value.role === 'MENTOR' ? '/mentor' : '/mentee'
    return [
      { to: `${base}/dashboard`, label: 'Dashboard', icon: 'bi-speedometer2' },
      { to: `${base}/profile`, label: 'Profile', icon: 'bi-person' },
    ]
  }
  // Before a match, the chat page explains that it opens once someone is assigned.
  const chat = (base) => [{ to: `${base}/chat`, label: 'Chat', icon: 'bi-chat-dots', count: store.totalUnread(user.value.id) }]
  if (user.value.role === 'MENTOR') {
    return [
      { to: '/mentor/dashboard', label: 'Dashboard', icon: 'bi-speedometer2' },
      ...chat('/mentor'),
      { to: '/mentor/sessions', label: 'Sessions', icon: 'bi-calendar-event' },
      { to: '/mentor/profile', label: 'Profile', icon: 'bi-person' },
    ]
  }
  return [
    { to: '/mentee/dashboard', label: 'Dashboard', icon: 'bi-speedometer2' },
    { to: '/mentee/mentor', label: 'Mentor', icon: 'bi-people' },
    ...chat('/mentee'),
    { to: '/mentee/sessions', label: 'Sessions', icon: 'bi-calendar-event' },
    { to: '/mentee/profile', label: 'Profile', icon: 'bi-person' },
  ]
})

// Tablets and small laptops start collapsed so the content keeps its width.
const sidebarCollapsed = ref(window.innerWidth >= 768 && window.innerWidth < 1200)

async function logout() {
  await store.logout()
  router.push('/')
}
</script>

<template>
  <div v-if="user">
    <header class="app-header">
      <AppBrand :title="isAdmin ? 'Program Administrator Console' : undefined" :to="store.homeRoute()" />
      <div class="ms-auto d-flex align-items-center gap-3 small">
        <ThemeToggle />
        <StatusPill v-if="!isAdmin && isVerified" status="VERIFIED" />
        <NotificationBell />
        <RouterLink
          v-if="!isAdmin"
          :to="`/${user.role.toLowerCase()}/profile`"
          class="d-flex align-items-center gap-2 text-reset text-decoration-none"
        >
          <UserAvatar :user="user" :size="30" />
          <span class="d-none d-sm-inline header-user-name" :title="user.full_name">{{ user.full_name }}</span>
        </RouterLink>
        <span v-else>Admin</span>
        <a href="#" class="link-primary" @click.prevent="logout">Logout</a>
      </div>
    </header>

    <div class="app-shell">
      <nav v-if="!route.meta.hideSidebar" class="app-sidebar" :class="{ collapsed: sidebarCollapsed }" aria-label="Main">
        <button
          type="button"
          class="sidebar-toggle"
          :aria-expanded="!sidebarCollapsed"
          :aria-label="sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'"
          :title="sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'"
          @click="sidebarCollapsed = !sidebarCollapsed"
        >
          <i class="bi" :class="sidebarCollapsed ? 'bi-chevron-double-right' : 'bi-chevron-double-left'" aria-hidden="true"></i>
        </button>
        <RouterLink v-for="item in navItems" :key="item.to" :to="item.to" :title="sidebarCollapsed ? item.label : undefined">
          <i class="bi" :class="item.icon" aria-hidden="true"></i>
          <span class="nav-label">{{ item.label }}</span>
          <span v-if="item.count" class="nav-count">{{ item.count }}</span>
        </RouterLink>
      </nav>
      <main class="app-main">
        <RouterView v-slot="{ Component }">
          <transition name="slide-fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </RouterView>
      </main>
    </div>
    <ChatWidget v-if="showChatWidget" with-assistant />
    <AiAssistantWidget />
    <ChangePasswordModal v-if="showPasswordPrompt" temporary @close="passwordPromptDismissed = true" />
  </div>
</template>
