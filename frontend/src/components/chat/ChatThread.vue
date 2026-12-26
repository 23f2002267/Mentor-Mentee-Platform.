<script>
import { reactive } from 'vue'

// Shared by every thread, so a draft follows you from the chat widget to the full chat page.
const drafts = reactive({})
</script>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { aiApi } from '@/api/ai'
import { usePlatformStore } from '@/stores/platform'
import { clockTime, dayLabel, firstName } from '@/utils/format'

const MESSAGE_MAX = 1000

const props = defineProps({
  conversation: { type: Object, required: true },
  autofocus: Boolean,
})

const store = usePlatformStore()
const me = computed(() => store.currentUser)
const other = computed(() => store.chatPartner(props.conversation, me.value.id))
const isActive = computed(() => props.conversation.status === 'ACTIVE')
const isMentor = computed(() => me.value.role === 'MENTOR')
const lastMessageId = computed(() => messages.value.at(-1)?.id)

const messages = computed(() => store.messagesFor(props.conversation.id))
const days = computed(() => {
  const groups = []
  messages.value.forEach((message) => {
    const label = dayLabel(message.created_at)
    if (groups.at(-1)?.label !== label) groups.push({ label, messages: [] })
    groups.at(-1).messages.push(message)
  })
  return groups
})

const draftKey = computed(() => `${props.conversation.id}:${me.value.id}`)
const draft = computed({
  get: () => drafts[draftKey.value] ?? '',
  set: (value) => {
    drafts[draftKey.value] = value
  },
})
const canSend = computed(() => isActive.value && draft.value.trim().length > 0)

const log = ref(null)
const composer = ref(null)
const smartKey = computed(() => `smart_replies:${props.conversation.id}`)
const smartReplies = ref(JSON.parse(sessionStorage.getItem(smartKey.value)) || [])
const smartBusy = ref(false)

async function loadSmartReplies() {
  if (!isMentor.value || !isActive.value) return
  smartBusy.value = true
  try {
    const result = await aiApi.smartReplies(props.conversation.id)
    smartReplies.value = result.replies
    sessionStorage.setItem(smartKey.value, JSON.stringify(result.replies))
  } catch (error) {
    store.toast(error.message, 'warning')
  } finally {
    smartBusy.value = false
  }
}

function scrollToLatest() {
  if (log.value) log.value.scrollTop = log.value.scrollHeight
}

async function send() {
  if (!canSend.value) return
  const text = draft.value.trim()
  draft.value = ''
  composer.value?.focus()
  const sent = await store.sendMessage(props.conversation.id, me.value.id, text)
  if (!sent && !draft.value) draft.value = text // keep the message so it can be sent again
}

// Fetch this conversation's messages now and every few seconds while it is open.
let stopWatching = null
watch(
  () => props.conversation.id,
  (id) => {
    stopWatching?.()
    stopWatching = store.watchConversation(id)
  },
  { immediate: true },
)
onBeforeUnmount(() => stopWatching?.())

watch(smartKey, (key) => {
  smartReplies.value = JSON.parse(sessionStorage.getItem(key)) || []
})

function onEnter(event) {
  if (!event.isComposing) send()
}

watch(
  [() => props.conversation.id, () => messages.value.length],
  async () => {
    await nextTick()
    scrollToLatest()
  },
  { immediate: true },
)
onMounted(() => {
  scrollToLatest()
  if (props.autofocus) composer.value?.focus()
})
</script>

<template>
  <div class="chat-thread">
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
      <div v-if="isMentor" class="smart-replies">
        <button type="button" class="btn btn-sm btn-neutral" :disabled="smartBusy" @click="loadSmartReplies">
          {{ smartBusy ? 'Loading...' : 'Smart replies' }}
        </button>
        <span v-if="smartBusy" class="small text-secondary"><span class="spinner-border spinner-border-sm"></span> Smart replies...</span>
        <button v-for="reply in smartReplies" :key="reply" type="button" class="btn btn-sm btn-soft-info" @click="draft = reply">
          {{ reply }}
        </button>
      </div>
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
  </div>
</template>

<style scoped>
.chat-thread { display: flex; flex-direction: column; flex: 1; min-height: 0; }

.chat-log { flex: 1; min-height: 0; overflow-y: auto; padding: 1rem; background: #fafafa; }
.chat-log:focus-visible { outline: 2px solid var(--brand); outline-offset: -2px; }
.chat-empty { display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100%; text-align: center; color: #555; }

.chat-day { display: flex; align-items: center; gap: 0.75rem; margin: 0.75rem 0; color: #666; font-size: 0.75rem; font-weight: 600; }
.chat-day::before, .chat-day::after { content: ''; flex: 1; border-top: 1px solid var(--line); }

.chat-message { display: flex; flex-direction: column; max-width: min(80%, 560px); margin-bottom: 0.65rem; }
.chat-message.mine { margin-left: auto; align-items: flex-end; }
.chat-message.theirs { align-items: flex-start; }
.chat-bubble { padding: 0.5rem 0.8rem; border-radius: 0.9rem; font-size: 0.92rem; line-height: 1.4; white-space: pre-wrap; overflow-wrap: anywhere; }
.mine .chat-bubble { background: var(--brand); color: #fff; border-bottom-right-radius: 0.25rem; }
.theirs .chat-bubble { background: #fff; border: 1px solid var(--line); border-bottom-left-radius: 0.25rem; }
.chat-time { margin-top: 0.15rem; font-size: 0.7rem; color: #666; }

/* .chat-composer { display: flex; align-items: flex-end; gap: 0.6rem; padding: 0.75rem; border-top: 1px solid var(--line); background: #fff; } */
.chat-composer { display: flex !important; flex-wrap: wrap !important; align-items: flex-end !important; gap: 8px; padding: 8px;  }
.smart-replies { flex: 1 1 100% !important; margin-bottom: 8px; }
.chat-composer textarea { flex: 1 !important; min-width:  200px; }
.chat-composer button { flex-shrink: 0; }
.chat-send { width: 3rem; height: 3rem; flex-shrink: 0; }
.chat-closed { padding: 0.9rem; border-top: 1px solid var(--line); background: var(--surface-muted); color: #555; font-size: 0.88rem; text-align: center; }
</style>
