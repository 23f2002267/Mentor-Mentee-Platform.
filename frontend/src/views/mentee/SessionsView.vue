<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StatusPill from '@/components/StatusPill.vue'
import SessionFeedbackModal from '@/components/mentee/SessionFeedbackModal.vue'
import SessionPrepModal from '@/components/mentee/SessionPrepModal.vue'
import { usePlatformStore } from '@/stores/platform'
import { dateTimeRange, duration, shortDate } from '@/utils/format'

const store = usePlatformStore()
const route = useRoute()
const router = useRouter()
const tab = computed(() => (route.query.tab === 'history' ? 'history' : 'upcoming'))
const me = computed(() => store.currentUser)
const sessions = computed(() => store.sessionsForMentee(me.value.id))
const upcoming = computed(() => store.upcomingOf(sessions.value))
const history = computed(() => store.historyOf(sessions.value))
const feedbackFor = ref(null)
const prepFor = ref(null)
</script>

<template>
  <div class="fit-page from-tablet">
    <div class="tab-toggle" role="tablist" aria-label="Sessions">
      <button type="button" role="tab" class="btn" :class="tab === 'upcoming' ? 'btn-primary' : 'btn-neutral fw-normal'" :aria-selected="tab === 'upcoming'" @click="router.replace({ query: {} })">
        Upcoming ({{ upcoming.length }})
      </button>
      <button type="button" role="tab" class="btn" :class="tab === 'history' ? 'btn-primary' : 'btn-neutral fw-normal'" :aria-selected="tab === 'history'" @click="router.replace({ query: { tab: 'history' } })">
        History ({{ history.length }})
      </button>
    </div>

    <div v-if="tab === 'upcoming'" role="tabpanel" class="fit-fill stack has-chat-button">
      <div v-for="session in upcoming" :key="session.id" class="list-row">
        <div>
          <strong>{{ session.topic }}</strong>
          <span class="dot-sep">{{ store.sessionMentor(session).full_name }}</span>
          <span class="dot-sep">{{ dateTimeRange(session.scheduled_at, session.duration_mins) }}</span>
          <span class="dot-sep">{{ duration(session.duration_mins) }}</span>
          <div v-if="session.agenda" class="small text-secondary">Agenda: {{ session.agenda }}</div>
        </div>
        <div class="d-flex flex-wrap gap-2">
          <button type="button" class="btn btn-sm btn-soft-info" @click="prepFor = session">
            <i class="bi bi-stars" aria-hidden="true"></i> Prep questions
          </button>
          <a class="btn btn-sm btn-soft-info" :href="session.meeting_link" target="_blank" rel="noopener noreferrer">Join meet link</a>
        </div>
      </div>
      <p v-if="!upcoming.length" class="panel text-secondary mb-0">No upcoming sessions.</p>
    </div>

    <div v-else role="tabpanel" class="fit-fill stack has-chat-button">
      <div v-for="session in history" :key="session.id" class="list-row muted">
        <div>
          <strong>{{ session.topic }}</strong>
          <span class="dot-sep">{{ store.sessionMentor(session).full_name }}</span>
          <span class="dot-sep">{{ shortDate(session.scheduled_at) }}</span>
          <span class="dot-sep">{{ duration(session.duration_mins) }}</span>
          <span class="dot-sep">{{ session.status === 'CANCELLED' ? 'Cancelled' : 'Completed' }}</span>
          <div v-if="session.mentor_log"><strong>Mentor's Note:</strong> {{ session.mentor_log.notes }}</div>
          <div v-if="session.feedback" class="small text-secondary">You said: "{{ session.feedback.comment }}"</div>
        </div>
        <StatusPill v-if="session.feedback" :status="session.feedback.sentiment" />
        <button v-if="session.status !== 'CANCELLED' && !session.feedback && new Date(session.scheduled_at) <= new Date()" type="button" class="btn btn-sm btn-soft-warning" @click="feedbackFor = session">Give feedback</button>
        <span v-else class="small text-secondary">Feedback opens after the session</span>
      </div>
      <p v-if="!history.length" class="panel text-secondary mb-0">Your completed sessions will show up here.</p>
    </div>

    <SessionFeedbackModal v-if="feedbackFor" :session="feedbackFor" @close="feedbackFor = null" />
    <SessionPrepModal v-if="prepFor" :session="prepFor" @close="prepFor = null" />
  </div>
</template>
