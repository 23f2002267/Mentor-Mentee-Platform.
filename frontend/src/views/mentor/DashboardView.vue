<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import EndMentorshipModal from '@/components/EndMentorshipModal.vue'
import SessionBanner from '@/components/SessionBanner.vue'
import StatusPill from '@/components/StatusPill.vue'
import UnderReviewPanel from '@/components/UnderReviewPanel.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import WeekChart from '@/components/WeekChart.vue'
import { usePlatformStore } from '@/stores/platform'
import { firstName } from '@/utils/format'
import { levelLabel, needsSummary, primaryNeedLabel, secondaryNeedNames } from '@/utils/profile'

const store = usePlatformStore()
const router = useRouter()

const me = computed(() => store.currentUser)
const verified = computed(() => me.value.status === 'VERIFIED')

const activeMentorships = computed(() => store.activeMentorshipsForMentor(me.value.id))
const requests = computed(() => store.requestsForMentor(me.value.id))
const hasCapacity = computed(() => store.hasCapacity(me.value))
const showAllRequests = ref(false)
const visibleRequests = computed(() => (showAllRequests.value ? requests.value : requests.value.slice(0, 1)))
const showCapacityBanner = computed(() => me.value.profile.capacity_prompt && activeMentorships.value.length > 0)

const sessions = computed(() => store.sessionsForMentor(me.value.id))
const nextSession = computed(() => store.upcomingOf(sessions.value)[0])
const chart = computed(() => store.weeklyCounts(sessions.value.map((s) => s.scheduled_at)))
const feedbackTotals = computed(() => {
  const totals = { POSITIVE: 0, NEUTRAL: 0, NEGATIVE: 0 }
  sessions.value.forEach((s) => {
    if (s.feedback) totals[s.feedback.sentiment] += 1
  })
  return totals
})
const latestFeedback = computed(() => store.historyOf(sessions.value).find((s) => s.feedback))

const menteeOf = (mentorship) => store.userById(mentorship.mentee_id)
const sessionsLogged = (mentorship) =>
  sessions.value.filter((s) => s.mentorship_id === mentorship.id && s.status === 'COMPLETED').length

const endingFor = ref(null)
function submitEnd({ reason, feedback }) {
  const request = store.requestEnd(endingFor.value.id, me.value.id, reason, feedback)
  endingFor.value = null
  router.push(`/mentor/end-mentorship/${request.id}`)
}
</script>

<template>
  <UnderReviewPanel v-if="!verified" />

  <div v-else>
    <div v-if="showCapacityBanner" class="notice notice-warning d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4">
      <strong>Can you take another mentee? (Admin)</strong>
      <div class="d-flex gap-2">
        <button type="button" class="btn btn-primary btn-sm px-3" @click="store.optInForCapacity(me.id)">Opt-in</button>
        <button type="button" class="btn btn-neutral btn-sm px-3" @click="store.dismissCapacityPrompt(me.id)">Dismiss</button>
      </div>
    </div>

    <div class="row g-4 mb-4">
      <!-- Incoming requests appear only while the mentor has room -->
      <div v-if="hasCapacity" class="col-lg-6">
        <div class="d-flex justify-content-between align-items-baseline mb-2">
          <h2 class="section-title">Requests ({{ requests.length }})</h2>
          <a v-if="requests.length > 1" href="#" class="small" @click.prevent="showAllRequests = !showAllRequests">
            {{ showAllRequests ? 'Show less' : 'View all' }}
          </a>
        </div>
        <div class="d-grid gap-3">
          <div v-for="request in visibleRequests" :key="request.id" class="panel panel-brand p-3">
            <div class="fw-bold mb-1">{{ menteeOf(request).full_name }}</div>
            <div class="small mb-2">Academic level: {{ levelLabel(menteeOf(request)) }}</div>
            <div class="small fw-bold">Stated career goals</div>
            <p class="small mb-2">"{{ request.message }}"</p>
            <div class="small fw-bold mb-1">Needs</div>
            <div class="d-flex flex-wrap gap-2 mb-3">
              <span v-for="need in needsSummary(menteeOf(request))" :key="need" class="status-pill pill-brand fw-normal">{{ need }}</span>
            </div>
            <div class="row g-2">
              <div class="col-6"><button type="button" class="btn btn-primary btn-sm w-100" @click="store.acceptRequest(request.id)">Accept</button></div>
              <div class="col-6"><button type="button" class="btn btn-neutral btn-sm w-100" @click="store.declineRequest(request.id)">Reject</button></div>
            </div>
          </div>
          <div v-if="!requests.length" class="panel text-secondary">No requests right now. Mentees who pick you will appear here.</div>
        </div>
      </div>

      <div class="col-lg-6">
        <h2 class="section-title mb-2">Active mentee</h2>
        <div class="d-grid gap-3">
          <div v-for="mentorship in activeMentorships" :key="mentorship.id" class="panel p-3">
            <div class="d-flex align-items-center gap-3 mb-3">
              <UserAvatar :user="menteeOf(mentorship)" :size="52" />
              <div>
                <div class="fw-bold">{{ menteeOf(mentorship).full_name }}</div>
                <div class="small text-secondary">{{ levelLabel(menteeOf(mentorship)) }} &middot; Roll {{ menteeOf(mentorship).profile.roll_number }}</div>
              </div>
            </div>
            <div class="small">Goal: {{ primaryNeedLabel(menteeOf(mentorship)) }}<template v-if="secondaryNeedNames(menteeOf(mentorship)).length">, {{ secondaryNeedNames(menteeOf(mentorship)).join(', ') }}</template></div>
            <div class="small">Email: <a :href="`mailto:${menteeOf(mentorship).email}`">{{ menteeOf(mentorship).email }}</a></div>
            <div class="small mb-3">Sessions logged: {{ sessionsLogged(mentorship) }}</div>

            <RouterLink class="btn btn-soft-info btn-sm mb-2" :to="{ path: '/mentor/chat', query: { with: mentorship.id } }">
              <i class="bi bi-chat-dots" aria-hidden="true"></i> Message
              <span v-if="store.unreadCount(mentorship.id, me.id)" class="badge rounded-pill text-bg-primary ms-1">{{ store.unreadCount(mentorship.id, me.id) }}</span>
            </RouterLink>
            <RouterLink
              v-if="store.pendingEndRequest(mentorship.id)"
              :to="`/mentor/end-mentorship/${store.pendingEndRequest(mentorship.id).id}`"
              class="notice notice-danger d-block small text-decoration-none"
            >
              <template v-if="store.pendingEndRequest(mentorship.id).initiated_by === me.id">Your end request is waiting for {{ firstName(menteeOf(mentorship).full_name) }}. View request</template>
              <template v-else><strong>{{ menteeOf(mentorship).full_name }} asked to end this mentorship.</strong> Respond now</template>
            </RouterLink>
            <div v-else class="text-end">
              <button type="button" class="btn btn-outline-primary btn-sm" @click="endingFor = mentorship">End Mentorship</button>
            </div>
          </div>
          <div v-if="!activeMentorships.length" class="panel text-secondary">
            You don't have an active mentee yet. Accept a request to get started.
          </div>
        </div>
      </div>
    </div>

    <div class="d-flex justify-content-between align-items-baseline mb-2">
      <h2 class="section-title">Upcoming Sessions</h2>
      <RouterLink to="/mentor/sessions" class="small">View all</RouterLink>
    </div>
    <SessionBanner v-if="nextSession" class="mb-4" :session="nextSession" :counterpart="store.sessionMentee(nextSession)" to="/mentor/sessions" />
    <p v-else class="text-secondary mb-4">Nothing scheduled yet.</p>

    <div class="panel panel-white p-3">
      <WeekChart
        caption="Sessions per week"
        :labels="chart.labels"
        :series="[{ name: 'Sessions', color: '#A31D33', values: chart.counts }]"
      />
      <hr />
      <div class="d-flex flex-wrap align-items-center gap-2 small">
        <span class="fw-semibold">Mentee feedback so far:</span>
        <StatusPill status="POSITIVE" /> {{ feedbackTotals.POSITIVE }}
        <StatusPill status="NEUTRAL" /> {{ feedbackTotals.NEUTRAL }}
        <StatusPill status="NEGATIVE" /> {{ feedbackTotals.NEGATIVE }}
      </div>
      <p v-if="latestFeedback" class="small text-secondary mt-2 mb-0">
        Latest: "{{ latestFeedback.feedback.comment }}" ({{ latestFeedback.topic }})
      </p>
    </div>

    <EndMentorshipModal v-if="endingFor" @close="endingFor = null" @submit="submitEnd" />
  </div>
</template>
