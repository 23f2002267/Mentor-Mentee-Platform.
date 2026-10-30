<script setup>
import { ref, computed } from 'vue'
import { notificationsFor, markRead, fmtDate } from '../usermentoring.js'

const props = defineProps({
  items: Array, // [{ key, label }]
  active: String,
  name: String,
  uid: String, // user id, or 'admin'
  role: { type: String, default: '' }
})
const emit = defineEmits(['select', 'logout'])

const icons = {
  overview: 'M3 3h7v7H3z M14 3h7v7h-7z M14 14h7v7h-7z M3 14h7v7H3z',
  profile: 'M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2 M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z',
  mentors: 'M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2 M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z M23 21v-2a4 4 0 0 0-3-3.87 M16 3.13a4 4 0 0 1 0 7.75',
  mymentor: 'M16 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2 M8.5 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z M17 11l2 2 4-4',
  chat: 'M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 8 8v.5z',
  feedback: 'M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z',
  requests: 'M22 12h-6l-2 3h-4l-2-3H2 M5.45 5.11L2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z',
  mentees: 'M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2 M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z M23 21v-2a4 4 0 0 0-3-3.87 M16 3.13a4 4 0 0 1 0 7.75',
  verification: 'M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z M9 12l2 2 4-4',
  pairings: 'M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71 M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71',
  participation: 'M18 20V10 M12 20V4 M6 20v-6'
}

const open = ref(window.innerWidth > 800)
const bell = ref(false)
const notes = computed(() => notificationsFor(props.uid))
const unread = computed(() => notes.value.filter((n) => !n.read).length)
const initial = computed(() => (props.name || '?')[0].toUpperCase())

function toggleBell() {
  bell.value = !bell.value
  if (!bell.value) markRead(props.uid)
}
function choose(key) {
  emit('select', key)
  if (window.innerWidth <= 800) open.value = false
}
</script>

<template>
  <div class="shell">
    <aside class="side" :class="{ closed: !open }" aria-label="Sidebar">
      <button class="side-toggle" :aria-label="open ? 'Collapse sidebar' : 'Expand sidebar'" :aria-expanded="open" @click="open = !open">{{ open ? '‹' : '›' }}</button>
      <div class="logo"><span class="mark">M</span><span>Mentor<em>Connect</em></span></div>
      <nav aria-label="Main">
        <button v-for="i in items" :key="i.key" :class="{ on: i.key === active }" :aria-current="i.key === active ? 'page' : null" @click="choose(i.key)">
          <svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path :d="icons[i.key]" /></svg>{{ i.label }}
        </button>
      </nav>
      <div class="side-foot"><span class="ava">{{ initial }}</span><div><strong>{{ name }}</strong><small>{{ role }}</small></div></div>
    </aside>

    <div class="main">
      <header class="top">
        <h1>Hello, <em class="accent">{{ name }}</em></h1>
        <div class="row">
          <div class="bell-wrap" @keydown.esc="bell && toggleBell()">
            <button class="bell" aria-label="Notifications" :aria-expanded="bell" @click="toggleBell">
              <svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9 M13.73 21a2 2 0 0 1-3.46 0" /></svg>
              <span v-if="unread" class="dot">{{ unread }}</span>
            </button>
            <div v-if="bell" class="dropdown" role="region" aria-label="Notifications">
              <p v-if="!notes.length" class="muted small" style="padding:.7rem">No notifications yet.</p>
              <div v-for="n in notes.slice(0, 20)" :key="n.id" class="note" :class="{ new: !n.read }">
                {{ n.text }}<br /><span class="muted small">{{ fmtDate(n.ts) }}</span>
              </div>
            </div>
          </div>
          <button class="btn sm" @click="emit('logout')">Log out</button>
        </div>
      </header>
      <main class="content"><slot /></main>
    </div>
    <slot name="chat" />
  </div>
</template>