<script setup>
import { ref, computed, watch, nextTick } from 'vue'
import { getMatch, messagesFor, sendMessage, findUser, fullName } from '../usermentoring.js'

const props = defineProps({
  matchId: String,
  me: Object, // { role, id }
  compact: Boolean
})

const match = computed(() => getMatch(props.matchId))
const locked = computed(() => !match.value || match.value.status !== 'approved')
const msgs = computed(() => messagesFor(props.matchId))
const other = computed(() => {
  if (!match.value) return ''
  return props.me.role === 'student' ? fullName(findUser('mentor', match.value.mentorId)) : fullName(findUser('student', match.value.studentId))
})
const text = ref('')
const box = ref(null)

watch(() => msgs.value.length, () => nextTick(() => { if (box.value) box.value.scrollTop = box.value.scrollHeight }), { immediate: true })

function send() {
  const t = text.value.trim()
  if (!t) return
  if (sendMessage(props.matchId, props.me.role, props.me.id, t).ok) text.value = ''
}
const time = (ts) => new Date(ts).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' })
</script>

<template>
  <div class="chat" :class="{ full: !compact }">
    <div v-if="locked" class="locked">
      <p><strong>Chat is locked</strong></p>
      <p>It opens once a mentorship request is approved.</p>
    </div>
    <template v-else>
      <div v-if="!compact" class="chat-head">Chat with {{ other }}</div>
      <div ref="box" class="msgs" aria-live="polite">
        <p v-if="!msgs.length" class="muted small" style="text-align:center">No messages yet. Say hello to {{ other }}.</p>
        <div v-for="m in msgs" :key="m.id" class="bubble" :class="{ me: m.fromId === me.id }">
          {{ m.text }}<small>{{ time(m.ts) }}</small>
        </div>
      </div>
      <form class="chat-form" @submit.prevent="send">
        <input v-model="text" type="text" placeholder="Type a message" aria-label="Message" maxlength="500" />
        <button class="btn primary sm" type="submit">Send</button>
      </form>
    </template>
  </div>
</template>