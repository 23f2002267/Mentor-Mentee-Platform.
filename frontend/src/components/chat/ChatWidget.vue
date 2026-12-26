<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import ChatThread from './ChatThread.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { usePlatformStore } from '@/stores/platform'

// Floating chat button and popover, available on every signed-in mentor and mentee screen.
defineProps({ withAssistant: Boolean })

const store = usePlatformStore()
const router = useRouter()

const me = computed(() => store.currentUser)
const chatPath = computed(() => `/${me.value.role.toLowerCase()}/chat`)
const findPath = computed(() => (me.value.role === 'MENTEE' ? '/mentee/mentor' : '/mentor/dashboard'))
const conversations = computed(() => store.conversationsFor(me.value.id))
const unread = computed(() => store.totalUnread(me.value.id))

const open = ref(false)
const pickedId = ref(null)
const trigger = ref(null)

// With one conversation, go straight to it. With several, start from the list.
const selected = computed(() => {
  if (conversations.value.length === 1) return conversations.value[0]
  return conversations.value.find((c) => c.id === pickedId.value) ?? null
})
const other = computed(() => (selected.value ? store.chatPartner(selected.value, me.value.id) : null))
const title = computed(() => {
  if (other.value) return other.value.full_name
  return conversations.value.length ? 'Your conversations' : 'Chat'
})

function close() {
  open.value = false
  trigger.value?.focus()
}

function toggle() {
  if (open.value) close()
  else {
    open.value = true
    window.dispatchEvent(new Event('chat-widget-open'))
  }
}

function expand() {
  open.value = false
  router.push({ path: chatPath.value, query: selected.value ? { with: selected.value.id } : {} })
}

function onKeydown(event) {
  if (event.key === 'Escape' && open.value && !document.querySelector('.modal.d-block')) close()
}

watch(() => me.value?.id, () => {
  pickedId.value = null
})
function closeForAssistant() { open.value = false }
onMounted(() => {
  document.addEventListener('keydown', onKeydown)
  window.addEventListener('assistant-open', closeForAssistant)
})
onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKeydown)
  window.removeEventListener('assistant-open', closeForAssistant)
})
</script>

<template>
  <div class="chat-widget" :class="{ 'with-assistant': withAssistant }">
    <section v-if="open" class="widget-panel" role="dialog" aria-label="Chat">
      <header class="widget-header maroon-dots">
        <button
          v-if="selected && conversations.length > 1"
          type="button"
          class="widget-icon-btn"
          aria-label="Back to conversations"
          @click="pickedId = null"
        >
          <i class="bi bi-arrow-left" aria-hidden="true"></i>
        </button>
        <UserAvatar v-if="other" :user="other" :size="34" />
        <i v-else class="bi bi-chat-dots-fill fs-5" aria-hidden="true"></i>
        <div class="widget-title">
          <div class="fw-semibold text-truncate">{{ title }}</div>
          <div v-if="other" class="widget-subtitle text-truncate">
            {{ other.role === 'MENTOR' ? 'Your mentor' : 'Your mentee' }}
          </div>
        </div>
        <button type="button" class="widget-icon-btn" aria-label="Expand to full chat" title="Expand" @click="expand">
          <i class="bi bi-arrows-angle-expand" aria-hidden="true"></i>
        </button>
        <button type="button" class="widget-icon-btn" aria-label="Close chat" title="Close" @click="close">
          <i class="bi bi-x-lg" aria-hidden="true"></i>
        </button>
      </header>

      <ChatThread v-if="selected" :key="selected.id" :conversation="selected" autofocus />

      <div v-else-if="conversations.length" class="widget-list">
        <button
          v-for="conversation in conversations"
          :key="conversation.id"
          type="button"
          class="widget-list-item"
          @click="pickedId = conversation.id"
        >
          <UserAvatar :user="store.chatPartner(conversation, me.id)" :size="40" />
          <span class="flex-grow-1" style="min-width: 0">
            <span class="fw-semibold d-block text-truncate">{{ store.chatPartner(conversation, me.id).full_name }}</span>
            <span class="small text-secondary d-block text-truncate">
              {{ store.lastMessage(conversation.id)?.text ?? 'No messages yet' }}
            </span>
          </span>
          <span v-if="store.unreadCount(conversation.id, me.id)" class="badge rounded-pill text-bg-primary">
            {{ store.unreadCount(conversation.id, me.id) }}
          </span>
        </button>
      </div>

      <div v-else class="widget-empty">
        <i class="bi bi-chat-dots fs-2" aria-hidden="true"></i>
        <div class="fw-semibold mt-2">Chat opens once you're matched</div>
        <p class="small mb-3">
          {{ me.role === 'MENTEE'
            ? 'When a mentor accepts your request, you can message each other here.'
            : "Accept a mentee's request to start a conversation." }}
        </p>
        <RouterLink class="btn btn-primary btn-sm" :to="findPath" @click="open = false">
          {{ me.role === 'MENTEE' ? 'Find a mentor' : 'View requests' }}
        </RouterLink>
      </div>
    </section>

    <button
      ref="trigger"
      type="button"
      class="widget-trigger"
      :aria-label="open ? 'Close chat' : `Open chat, ${unread} unread`"
      :aria-expanded="open"
      @click="toggle"
    >
      <i class="bi" :class="open ? 'bi-chevron-down' : 'bi-chat-dots-fill'" aria-hidden="true"></i>
      <span v-if="unread && !open" class="widget-count">{{ unread }}</span>
    </button>
  </div>
</template>

<style scoped>
/* Sits under modals (1050+) and toasts, above page content. */
.chat-widget { position: fixed; right: 1.25rem; bottom: 1.25rem; z-index: 1040; display: flex; flex-direction: column; align-items: flex-end; gap: 0.75rem; }
.chat-widget.with-assistant { bottom: 5.25rem; }

.widget-trigger { position: relative; width: 3.5rem; height: 3.5rem; border: 0; border-radius: 50%; background: var(--brand); color: #fff; font-size: 1.45rem; box-shadow: 0 6px 18px rgba(0, 0, 0, 0.28); transition: background 0.12s; }
.widget-trigger:hover { background: var(--brand-dark); }
.widget-trigger:focus-visible { outline: 3px solid var(--info-ink); outline-offset: 2px; }
.widget-count { position: absolute; top: -0.2rem; right: -0.2rem; min-width: 1.35rem; padding: 0 0.3rem; border: 2px solid #fff; border-radius: 999px; background: var(--info-ink); font-size: 0.72rem; font-weight: 700; line-height: 1.15rem; }

.widget-panel { display: flex; flex-direction: column; width: 370px; height: min(540px, calc(100vh - 8rem)); overflow: hidden; background: #fff; border: 1px solid var(--line); border-radius: 0.9rem; box-shadow: 0 12px 36px rgba(0, 0, 0, 0.26); }
.widget-header { display: flex; align-items: center; gap: 0.6rem; padding: 0.65rem 0.75rem; color: #fff; }
.widget-title { flex: 1; min-width: 0; line-height: 1.25; }
.widget-subtitle { font-size: 0.75rem; color: #f3dfe0; }
.widget-icon-btn { flex-shrink: 0; width: 2rem; height: 2rem; border: 0; border-radius: 0.4rem; background: transparent; color: #fff; }
.widget-icon-btn:hover { background: rgba(255, 255, 255, 0.18); }
.widget-icon-btn:focus-visible { outline: 2px solid #fff; outline-offset: -2px; }

.widget-list { flex: 1; overflow-y: auto; }
.widget-list-item { display: flex; align-items: center; gap: 0.65rem; width: 100%; padding: 0.75rem; text-align: left; color: inherit; background: #fff; border: 0; border-bottom: 1px solid var(--line); }
.widget-list-item:hover, .widget-list-item:focus-visible { background: var(--brand-tint); outline: none; }
.widget-empty { display: flex; flex: 1; flex-direction: column; align-items: center; justify-content: center; padding: 1.5rem; text-align: center; color: #555; }

@media (prefers-reduced-motion: reduce) {
  .widget-trigger { transition: none; }
}

@media (max-width: 575.98px) {
  .chat-widget { right: 0.75rem; bottom: 0.75rem; }
  .chat-widget.with-assistant { bottom: 5.25rem; }
  .widget-panel { width: calc(100vw - 1.5rem); height: calc(100dvh - 7rem); }
}
</style>
