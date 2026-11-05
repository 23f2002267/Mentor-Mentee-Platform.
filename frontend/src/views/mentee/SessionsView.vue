<script setup>
import { computed, ref } from 'vue'
import StatusPill from '@/components/StatusPill.vue'
import SessionFeedbackModal from '@/components/mentee/SessionFeedbackModal.vue'
import { usePlatformStore } from '@/stores/platform'
import { dateTimeRange, shortDate } from '@/utils/format'

const store = usePlatformStore()
const me = computed(() => store.currentUser)
const sessions = computed(() => store.sessionsForMentee(me.value.id))
const upcoming = computed(() => store.upcomingOf(sessions.value))
const history = computed(() => store.historyOf(sessions.value))
const feedbackFor = ref(null)
</script>

<template>
  <div>
    <h1 class="page-title">My sessions</h1>

    <h2 class="section-title mb-2">Upcoming</h2>
    <div class="d-grid gap-2 mb-4">
      <div v-for="session in upcoming" :key="session.id" class="list-row">
        <div>
          <strong>{{ session.topic }}</strong>
          <span class="dot-sep">{{ store.sessionMentor(session).full_name }}</span>
          <span class="dot-sep">{{ dateTimeRange(session.scheduled_at, session.duration_mins) }}</span>
          <div v-if="session.agenda" class="small text-secondary">Agenda: {{ session.agenda }}</div>
        </div>
        <a class="btn btn-soft-info" :href="session.meeting_link" target="_blank" rel="noopener noreferrer">Join meet link</a>
      </div>
      <p v-if="!upcoming.length" class="text-secondary mb-0">No upcoming sessions.</p>
    </div>

    <h2 class="section-title mb-2">History</h2>
    <div class="d-grid gap-2">
      <div v-for="session in history" :key="session.id" class="list-row muted">
        <div>
          <strong>{{ session.topic }}</strong>
          <span class="dot-sep">{{ store.sessionMentor(session).full_name }}</span>
          <span class="dot-sep">{{ shortDate(session.scheduled_at) }}</span>
          <span class="dot-sep">Completed</span>
          <div v-if="session.mentor_log"><strong>Mentor's Note:</strong> {{ session.mentor_log.notes }}</div>
          <div v-if="session.feedback" class="small text-secondary">You said: "{{ session.feedback.comment }}"</div>
        </div>
        <StatusPill v-if="session.feedback" :status="session.feedback.sentiment" />
        <button v-else type="button" class="btn btn-soft-warning" @click="feedbackFor = session">Give feedback</button>
      </div>
      <p v-if="!history.length" class="text-secondary mb-0">Your completed sessions will show up here.</p>
    </div>

    <SessionFeedbackModal v-if="feedbackFor" :session="feedbackFor" @close="feedbackFor = null" />
  </div>
</template>
