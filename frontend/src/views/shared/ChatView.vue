<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StatusPill from '@/components/StatusPill.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import { usePlatformStore } from '@/stores/platform'
import { clockTime, dayLabel, firstName } from '@/utils/format'
import { levelLabel } from '@/utils/profile'

const MESSAGE_MAX = 1000

const store = usePlatformStore()
const route = useRoute()
const router = useRouter()

const me = computed(() => store.currentUser)
const basePath = computed(() => `/${me.value.role.toLowerCase()}`)
const conversations = computed(() => store.conversationsFor(me.value.id))
const selected = computed(
  () => conversations.value.find((c) => c.id === route.query.with) ?? conversations.value[0] ?? null,
)

const otherPerson = (conversation) =>
  store.userById(conversation.mentor_id === me.value.id ? conversation.mentee_id : conversation.mentor_id)
const other = computed(() => (selected.value ? otherPerson(selected.value) : null))
const otherDetail = computed(() => {
  if (!other.value) return ''
  return other.value.role === 'MENTOR' ? `Your mentor · ${other.value.profile.current_role}` : `Your mentee · ${levelLabel(other.value)}`
})
const isActive = computed(() => selected.value?.status === 'ACTIVE')

const messages = computed(() => (selected.value ? store.messagesFor(selected.value.id) : []))
const days = computed(() => {
  const groups = []
  messages.value.forEach((message) => {
    const label = dayLabel(message.created_at)
    if (groups.at(-1)?.label !== label) groups.push({ label, messages: [] })
    groups.at(-1).messages.push(message)
  })
  return groups
})
const lastMessage = (conversation) => store.messagesFor(conversation.id).at(-1)

// Keep an unsent draft per conversation when switching between them.
const drafts = reactive({})
const draft = computed({
  get: () => drafts[selected.value?.id] ?? '',
  set: (value) => {
    drafts[selected.value.id] = value
  },
})
const canSend = computed(() => isActive.value && draft.value.trim().length > 0)

const log = ref(null)
const composer = ref(null)

function scrollToLatest() {
  if (log.value) log.value.scrollTop = log.value.scrollHeight
}

function openConversation(conversation) {
  router.replace({ query: { with: conversation.id } })
}

function send() {
  if (!canSend.value) return
  store.sendMessage(selected.value.id, me.value.id, draft.value.trim())
  draft.value = ''
  composer.value?.focus()
}

function onEnter(event) {
  if (!event.isComposing) send()
}

watch(
  [() => selected.value?.id, () => messages.value.length],
  async () => {
    if (selected.value) store.markConversationRead(selected.value.id, me.value.id)
    await nextTick()
    scrollToLatest()
  },
  { immediate: true },
)
onMounted(scrollToLatest)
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
        <div class="min-w-0 flex-grow-1">
          <h1 class="h6 fw-bold mb-0 text-truncate">{{ other.full_name }}</h1>
          <div class="small text-secondary text-truncate">{{ otherDetail }}</div>
        </div>
        <StatusPill v-if="isActive" status="ACTIVE" class="d-none d-sm-inline-flex" />
        <span v-else class="status-pill pill-neutral">Ended</span>
        <RouterLink class="btn btn-neutral btn-sm text-nowrap" :to="`${basePath}/sessions`">Sessions</RouterLink>
      </header>

      <div ref="log" class="chat-log" role="log" aria-live="polite" tabindex="0" aria-label="Messages">
        <div v-if="!messages.length" class="chat-empty">
          <i class="bi bi-chat-heart fs-3" aria-hidden="true"></i>
          <div class="fw-semibold mt-2">Say hello to {{ firstName(other.full_name) }}</div>
          <div class="small">Introduce yourself and share what you'd like to focus on.</div>
        </div>
        <template v-for="day in days" :key="day.label">
          <div class="chat-day"><span>{{ day.label }}</span></div>
          <div
            v-for="message in day.messages"
            :key="message.id"
            class="chat-message"
            :class="message.sender_id === me.id ? 'mine' : 'theirs'"
          >
            <div class="chat-bubble">{{ message.text }}</div>
            <div class="chat-time">
              {{ clockTime(message.created_at) }}
              <template v-if="message.sender_id === me.id && message.read"> · Read</template>
            </div>
          </div>
        </template>
      </div>

      <form v-if="isActive" class="chat-composer" @submit.prevent="send">
        <textarea
          ref="composer"
          v-model="draft"
          rows="2"
          class="form-control"
          :maxlength="MESSAGE_MAX"
          :aria-label="`Message ${other.full_name}`"
          :placeholder="`Message ${firstName(other.full_name)}...`"
          @keydown.enter.exact.prevent="onEnter"
        ></textarea>
        <button type="submit" class="btn btn-primary chat-send" :disabled="!canSend" aria-label="Send message">
          <i class="bi bi-send-fill" aria-hidden="true"></i>
        </button>
      </form>
      <div v-else class="chat-closed">This mentorship has ended, so this chat is read-only.</div>
    </section>
  </div>
</template>

<style scoped>
.chat-shell {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  height: calc(100vh - 61px - 4.5rem);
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
.min-w-0 { min-width: 0; }

.chat-log { flex: 1; min-height: 0; overflow-y: auto; padding: 1rem; background: #fafafa; }
.chat-log:focus-visible { outline: 2px solid var(--brand); outline-offset: -2px; }
.chat-empty { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%; text-align: center; color: #555; }

.chat-day { display: flex; align-items: center; gap: 0.75rem; margin: 0.75rem 0; color: #666; font-size: 0.75rem; font-weight: 600; }
.chat-day::before, .chat-day::after { content: ''; flex: 1; border-top: 1px solid var(--line); }

.chat-message { display: flex; flex-direction: column; max-width: min(75%, 560px); margin-bottom: 0.65rem; }
.chat-message.mine { margin-left: auto; align-items: flex-end; }
.chat-message.theirs { align-items: flex-start; }
.chat-bubble { padding: 0.5rem 0.8rem; border-radius: 0.9rem; font-size: 0.92rem; line-height: 1.4; white-space: pre-wrap; overflow-wrap: anywhere; }
.mine .chat-bubble { background: var(--brand); color: #fff; border-bottom-right-radius: 0.25rem; }
.theirs .chat-bubble { background: #fff; border: 1px solid var(--line); border-bottom-left-radius: 0.25rem; }
.chat-time { margin-top: 0.15rem; font-size: 0.7rem; color: #666; }

.chat-composer { display: flex; align-items: flex-end; gap: 0.6rem; padding: 0.75rem; border-top: 1px solid var(--line); }
.chat-composer textarea { resize: none; }
.chat-send { width: 3rem; height: 3rem; flex-shrink: 0; }
.chat-closed { padding: 0.9rem; border-top: 1px solid var(--line); background: var(--surface-muted); color: #555; font-size: 0.88rem; text-align: center; }

@media (max-width: 767.98px) {
  .chat-shell { height: calc(100dvh - 190px); }
  .chat-shell.has-list { grid-template-columns: minmax(0, 1fr); grid-template-rows: auto minmax(0, 1fr); }
  .chat-list { display: flex; overflow-x: auto; border-right: 0; border-bottom: 1px solid var(--line); }
  .chat-list-item { width: auto; min-width: 170px; border-bottom: 0; border-right: 1px solid var(--line); }
  .chat-list-item.active { box-shadow: inset 0 -3px 0 var(--brand); }
  .chat-message { max-width: 88%; }
}
</style>
