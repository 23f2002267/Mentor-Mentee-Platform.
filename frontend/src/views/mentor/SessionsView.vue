<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import SessionBanner from '@/components/SessionBanner.vue'
import StatusPill from '@/components/StatusPill.vue'
import CreateSessionModal from '@/components/mentor/CreateSessionModal.vue'
import MentorLogModal from '@/components/mentor/MentorLogModal.vue'
import { usePlatformStore } from '@/stores/platform'
import { dateTimeRange, duration, shortDate } from '@/utils/format'
import { onMounted, onUnmounted } from 'vue'

let autoLogTimer = null

onMounted(() => {
  autoLogTimer = setInterval(() => {
    const now = Date.now()
    const expired = upcoming.value.find(s => {
      const endTime = new Date(s.scheduled_at).getTime() + (s.duration_mins * 60000)
      return now > endTime
    })
    
    if (expired && !logFor.value) {
      logFor.value = expired
      // Optionally trigger the store action directly if you want it silent
      // store.logSession(expired.id, { notes: 'Auto-logged' })
    }
  }, 30000) // Check every 30 seconds
})

onUnmounted(() => clearInterval(autoLogTimer))
const store = usePlatformStore()
const route = useRoute()
const router = useRouter()
const tab = computed(() => (route.query.tab === 'history' ? 'history' : 'upcoming'))
const me = computed(() => store.currentUser)
const sessions = computed(() => store.sessionsForMentor(me.value.id))
const upcoming = computed(() => store.upcomingOf(sessions.value))
const history = computed(() => store.historyOf(sessions.value))
const canCreate = computed(() => store.activeMentorshipsForMentor(me.value.id).length > 0)

const stats = computed(() => {
  const count = (sentiment) => history.value.filter((s) => s.feedback?.sentiment === sentiment).length
  return [
    { label: 'Total Sessions', value: history.value.length },
    { label: 'Positive', value: count('POSITIVE') },
    { label: 'Neutral', value: count('NEUTRAL') },
    { label: 'Pending', value: history.value.filter((s) => !s.mentor_log).length, alert: true },
    { label: 'Negative', value: count('NEGATIVE'), alert: true },
  ]
})

const showCreate = ref(false)
const logFor = ref(null)
</script>

<template>
  <div class="fit-page from-tablet">
    <h1 class="page-title">Overview</h1>
    <div class="dash-stats">
      <div v-for="stat in stats" :key="stat.label" class="stat-tile" :class="{ 'alert-tone': stat.alert }">
        <strong>{{ stat.value }}</strong>{{ stat.label }}
      </div>
    </div>

    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2">
      <div class="tab-toggle mb-0" role="tablist" aria-label="Sessions">
        <button type="button" role="tab" class="btn" :class="tab === 'upcoming' ? 'btn-primary' : 'btn-neutral fw-normal'" :aria-selected="tab === 'upcoming'" @click="router.replace({ query: {} })">
          Upcoming ({{ upcoming.length }})
        </button>
        <button type="button" role="tab" class="btn" :class="tab === 'history' ? 'btn-primary' : 'btn-neutral fw-normal'" :aria-selected="tab === 'history'" @click="router.replace({ query: { tab: 'history' } })">
          History ({{ history.length }})
        </button>
      </div>
      <button v-if="canCreate" type="button" class="btn btn-soft-info btn-sm" @click="showCreate = true">+ New Session</button>
      <span v-else class="small text-secondary">Accept a mentee to schedule sessions</span>
    </div>

    <div v-if="tab === 'upcoming'" role="tabpanel" class="fit-fill stack has-chat-button">
      <SessionBanner v-if="upcoming[0]" :session="upcoming[0]" :counterpart="store.sessionMentee(upcoming[0])">
        <a class="btn btn-sm btn-light" :href="upcoming[0].meeting_link" target="_blank" rel="noopener noreferrer">Join</a>
        <button type="button" class="btn btn-sm btn-danger" @click="logFor = upcoming[0]">End meeting</button>
      </SessionBanner>
      <div v-for="session in upcoming.slice(1)" :key="session.id" class="list-row">
        <div>
          <strong>{{ session.topic }}</strong>
          <span class="dot-sep">{{ store.sessionMentee(session).full_name }}</span>
          <span class="dot-sep">{{ dateTimeRange(session.scheduled_at, session.duration_mins) }}</span>
          <span class="dot-sep">{{ duration(session.duration_mins) }}</span>
        </div>
        <div class="d-flex gap-2">
          <!-- <a class="btn btn-sm btn-soft-info" :href="session.meeting_link" target="_blank" rel="noopener noreferrer">Join</a>
          <button type="button" class="btn btn-sm btn-danger" @click="logFor = session">End meeting</button> -->
        </div>
      </div>
      <p v-if="!upcoming.length" class="panel text-secondary mb-0">No upcoming sessions.</p>
    </div>

    <div v-else role="tabpanel" class="fit-fill stack has-chat-button">
      <div v-for="session in history" :key="session.id" class="list-row muted">
        <div>
          <strong>{{ session.topic }}</strong>
          <span class="dot-sep">{{ store.sessionMentee(session).full_name }}</span>
          <span class="dot-sep">{{ shortDate(session.scheduled_at) }}</span>
          <span class="dot-sep">{{ duration(session.duration_mins) }}</span>
          <div v-if="session.feedback">"{{ session.feedback.comment }}"</div>
          <div v-else class="text-secondary">Awaiting mentee feedback</div>
          <div v-if="session.mentor_log" class="small text-secondary"><strong>Your note:</strong> {{ session.mentor_log.notes }}</div>
        </div>
        <div class="d-flex flex-wrap gap-2 align-items-center">
          <StatusPill v-if="session.feedback" :status="session.feedback.sentiment" />
          <button v-if="!session.mentor_log" type="button" class="btn btn-sm btn-soft-warning" @click="logFor = session">Give feedback</button>
        </div>
      </div>
      <p v-if="!history.length" class="panel text-secondary mb-0">Completed sessions will show up here.</p>
    </div>

    <CreateSessionModal v-if="showCreate" @close="showCreate = false" />
    <MentorLogModal v-if="logFor" :session="logFor" @close="logFor = null" />
  </div>
</template>
