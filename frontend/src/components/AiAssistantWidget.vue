<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { aiApi } from '@/api/ai'
import { usePlatformStore } from '@/stores/platform'
import { marked } from 'marked'
import DOMPurify from 'isomorphic-dompurify'
import { useRouter } from 'vue-router'

const store = usePlatformStore()
const router = useRouter()
const isChatPage = computed(() => router.currentRoute.value.path.endsWith('/chat'))
const open = ref(false)
const message = ref('')
const history = ref([])
const busy = ref(false)
const canSend = computed(() => message.value.trim().length > 0 && !busy.value)

function closeForChat() { open.value = false }
function toggleAssistant() {
  open.value = !open.value
  if (open.value) window.dispatchEvent(new Event('assistant-open'))
}
window.addEventListener('chat-widget-open', closeForChat)
onBeforeUnmount(() => window.removeEventListener('chat-widget-open', closeForChat))

async function send(text = message.value) {
  const content = text.trim()
  if (!content || busy.value) return
  const previous = history.value.slice(-20).map((item) => ({ role: item.role, content: item.content.slice(0, 2000) }))
  history.value.push({ role: 'user', content })
  message.value = ''
  busy.value = true
  try {
    const result = await aiApi.chatAssistant(content, previous)
    history.value.push({ role: 'assistant', content: result.reply, actions: result.suggested_actions })
  } catch (error) {
    store.toast(error.message, 'warning')
  } finally {
    busy.value = false
  }
}

const renderMarkdown = (content) => DOMPurify.sanitize(marked.parse(content))

function chooseAction(action) {
  message.value = action
  send(action)
}
</script>

<template>
  <div class="assistant-widget" :class="{ 'on-chat-page': isChatPage }">
    <transition name="pop">
    <section v-if="open" class="assistant-panel" role="dialog" aria-label="AI platform assistant">
      <header class="assistant-header">
        <div>
          <div class="fw-semibold">AI platform assistant</div>
          <div class="small">Ask about matching, sessions, feedback and programme rules.</div>
        </div>
        <button type="button" class="assistant-close" aria-label="Close AI assistant" @click="open = false">
          <i class="bi bi-x-lg" aria-hidden="true"></i>
        </button>
      </header>
      <div class="assistant-log" aria-live="polite">
        <div v-if="!history.length" class="assistant-empty">Ask a question about this platform.</div>
        <div v-for="(item, index) in history" :key="index" class="assistant-message" :class="item.role">
          <div class="assistant-bubble" v-html="renderMarkdown(item.content)"></div>
          <div v-if="item.actions?.length" class="assistant-actions">
            <button v-for="action in item.actions" :key="action" type="button" class="btn btn-sm btn-soft-info" @click="chooseAction(action)">
              {{ action }}
            </button>
          </div>
        </div>
        <div v-if="busy" class="assistant-busy"><span class="spinner-border spinner-border-sm"></span> Thinking...</div>
      </div>
      <form class="assistant-composer" @submit.prevent="send()">
        <input v-model="message" class="form-control" maxlength="2000" placeholder="Ask a question..." />
        <button type="submit" class="btn btn-primary" :disabled="!canSend" aria-label="Send question">
          <i class="bi bi-send-fill" aria-hidden="true"></i>
        </button>
      </form>
    </section>
    </transition>
    <button type="button" class="assistant-trigger" :aria-expanded="open" aria-label="Open AI platform assistant"
      @click="toggleAssistant">
      <i class="bi" :class="open ? 'bi-chevron-down' : 'bi-stars'" aria-hidden="true"></i>
    </button>
  </div>
</template>

<style scoped>
.assistant-widget { position: fixed; right: 1.25rem; bottom: 1.25rem; z-index: 1040; display: flex; flex-direction: column; align-items: flex-end; gap: 0.75rem; transition: 0.3s; }
.assistant-widget.on-chat-page { bottom: 5.25rem; }
.assistant-trigger { width: 3.5rem; height: 3.5rem; border: 0; border-radius: 50%; background: var(--brand); color: #fff; font-size: 1.45rem; box-shadow: 0 6px 18px rgba(0,0,0,.28); }
.assistant-panel { width: 370px; height: min(540px, calc(100vh - 8rem)); display: flex; flex-direction: column; overflow: hidden; background: #fff; border: 1px solid var(--line); border-radius: .9rem; box-shadow: 0 12px 36px rgba(0,0,0,.26); }
.assistant-header { display: flex; justify-content: space-between; gap: .75rem; padding: .75rem; background: var(--brand); color: #fff; }
.assistant-close { border: 0; background: transparent; color: #fff; }
.assistant-log { flex: 1; overflow-y: auto; padding: .75rem; background: #fafafa; }
.assistant-empty { padding: 2rem 1rem; text-align: center; color: #666; }
.assistant-message { display: flex; flex-direction: column; margin-bottom: .65rem; }
.assistant-message.user { align-items: flex-end; }
.assistant-bubble { max-width: 85%; padding: .55rem .75rem; border-radius: .8rem; background: #fff; border: 1px solid var(--line); white-space: pre-wrap; overflow-wrap: anywhere; }
.assistant-message.user .assistant-bubble { background: var(--brand); color: #fff; }
.assistant-actions { display: flex; flex-wrap: wrap; gap: .35rem; margin-top: .35rem; }
.assistant-busy { color: #666; font-size: .85rem; }
.assistant-composer { display: flex; gap: .5rem; padding: .75rem; border-top: 1px solid var(--line); }

@media (max-width: 575.98px) {
  .assistant-widget { right: .75rem; bottom: .75rem; }
  .assistant-widget.on-chat-page { bottom: 5.25rem; }
  .assistant-panel { width: calc(100vw - 1.5rem); height: calc(100dvh - 7rem); }
}
</style>
