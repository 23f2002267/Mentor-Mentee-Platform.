<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StatusPill from '@/components/StatusPill.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import ChatThread from '@/components/chat/ChatThread.vue'
import { usePlatformStore } from '@/stores/platform'
import { levelLabel } from '@/utils/profile'

const store = usePlatformStore()
const route = useRoute()
const router = useRouter()

const me = computed(() => store.currentUser)
const basePath = computed(() => `/${me.value.role.toLowerCase()}`)
const conversations = computed(() => store.conversationsFor(me.value.id))
const selected = computed(
  () => conversations.value.find((c) => c.id === route.query.with) ?? conversations.value[0] ?? null,
)

const otherPerson = (conversation) => store.chatPartner(conversation, me.value.id)
const other = computed(() => (selected.value ? otherPerson(selected.value) : null))
const otherDetail = computed(() => {
  if (!other.value) return ''
  if (other.value.role === 'MENTOR') return other.value.profile?.current_role ? `Your mentor · ${other.value.profile.current_role}` : 'Your mentor'
  return other.value.profile?.academic_level ? `Your mentee · ${levelLabel(other.value)}` : 'Your mentee'
})
const isActive = computed(() => selected.value?.status === 'ACTIVE')
const lastMessage = (conversation) => store.lastMessage(conversation.id)

function openConversation(conversation) {
  router.replace({ query: { with: conversation.id } })
}
</script>

<template>
  <div v-if="!selected" class="panel panel-dashed text-center py-5">
    <i class="bi bi-chat-dots fs-3" aria-hidden="true"></i>
    <h1 class="h5 mt-2">Chat opens once you're matched</h1>
    <template v-if="me.role === 'MENTEE'">
      <p class="mb-3">When a mentor accepts your request, you can message each other here.</p>
      <RouterLink class="btn btn-primary" to="/mentee/mentor">Find a mentor</RouterLink>
    </template>
    <template v-else>
      <p class="mb-3">Accept a mentee's request to start a conversation.</p>
      <RouterLink class="btn btn-primary" to="/mentor/dashboard">View requests</RouterLink>
    </template>
  </div>

  <div v-else class="chat-shell" :class="{ 'has-list': conversations.length > 1 }">
    <nav v-if="conversations.length > 1" class="chat-list" aria-label="Conversations">
      <button
        v-for="conversation in conversations"
        :key="conversation.id"
        type="button"
        class="chat-list-item"
        :class="{ active: conversation.id === selected.id }"
        :aria-current="conversation.id === selected.id ? 'true' : undefined"
        @click="openConversation(conversation)"
      >
        <UserAvatar :user="otherPerson(conversation)" :size="40" />
        <span class="chat-list-text">
          <span class="fw-semibold d-block text-truncate">{{ otherPerson(conversation).full_name }}</span>
          <span class="small text-secondary d-block text-truncate">
            {{ lastMessage(conversation)?.text ?? 'No messages yet' }}
          </span>
        </span>
        <span v-if="store.unreadCount(conversation.id, me.id)" class="badge rounded-pill text-bg-primary">
          {{ store.unreadCount(conversation.id, me.id) }}
        </span>
      </button>
    </nav>

    <section class="chat-pane" :aria-label="`Conversation with ${other.full_name}`">
      <header class="chat-header">
        <UserAvatar :user="other" :size="44" />
        <div class="flex-grow-1" style="min-width: 0">
          <h1 class="h6 fw-bold mb-0 text-truncate">{{ other.full_name }}</h1>
          <div class="small text-secondary text-truncate">{{ otherDetail }}</div>
        </div>
        <StatusPill v-if="isActive" status="ACTIVE" class="d-none d-sm-inline-flex" />
        <span v-else class="status-pill pill-neutral">Ended</span>
        <RouterLink class="btn btn-neutral btn-sm text-nowrap" :to="`${basePath}/sessions`">Sessions</RouterLink>
      </header>
      <ChatThread :key="selected.id" :conversation="selected" />
    </section>
  </div>
</template>

<style scoped>
.chat-shell {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  height: calc(100vh - 61px - 2.5rem);
  min-height: 460px;
  border: 1px solid var(--line);
  border-radius: 0.75rem;
  overflow: hidden;
  background: #fff;
}
.chat-shell.has-list { grid-template-columns: 280px minmax(0, 1fr); }

.chat-list { border-right: 1px solid var(--line); background: var(--surface-muted); overflow-y: auto; }
.chat-list-item { display: flex; align-items: center; gap: 0.65rem; width: 100%; padding: 0.75rem; text-align: left; color: inherit; background: none; border: 0; border-bottom: 1px solid var(--line); }
.chat-list-item:hover { background: #ebebeb; }
.chat-list-item.active { background: var(--brand-tint); box-shadow: inset 3px 0 0 var(--brand); }
.chat-list-text { flex: 1; min-width: 0; }

.chat-pane { display: flex; flex-direction: column; min-width: 0; min-height: 0; }
.chat-header { display: flex; align-items: center; gap: 0.75rem; padding: 0.75rem 1rem; border-bottom: 1px solid var(--line); }

@media (max-width: 767.98px) {
  .chat-shell { height: calc(100dvh - 190px); }
  .chat-shell.has-list { grid-template-columns: minmax(0, 1fr); grid-template-rows: auto minmax(0, 1fr); }
  .chat-list { display: flex; overflow-x: auto; border-right: 0; border-bottom: 1px solid var(--line); }
  .chat-list-item { width: auto; min-width: 170px; border-bottom: 0; border-right: 1px solid var(--line); }
  .chat-list-item.active { box-shadow: inset 0 -3px 0 var(--brand); }
}
</style>
