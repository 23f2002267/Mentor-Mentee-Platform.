<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import EndMentorshipModal from '@/components/EndMentorshipModal.vue'
import SessionBanner from '@/components/SessionBanner.vue'
import StatusPill from '@/components/StatusPill.vue'
import UnderReviewPanel from '@/components/UnderReviewPanel.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import WeekChart from '@/components/WeekChart.vue'
import CreateSessionModal from '@/components/mentor/CreateSessionModal.vue'
import { useFitHeight } from '@/composables/useFitHeight'
import { usePlatformStore } from '@/stores/platform'
import { dateTime, firstName, shortDate, timeAgo } from '@/utils/format'
import { levelLabel, needsSummary } from '@/utils/profile'

const store = usePlatformStore()
// Taller screens get a larger chart instead of empty space.
const windowHeight = useFitHeight()
const chartHeight = computed(() => Math.min(260, Math.max(92, windowHeight.value - 688)))
const router = useRouter()

const me = computed(() => store.currentUser)
const verified = computed(() => me.value.status === 'VERIFIED')

const activeMentorships = computed(() => store.activeMentorshipsForMentor(me.value.id))
const requests = computed(() => store.requestsForMentor(me.value.id))
const hasCapacity = computed(() => store.hasCapacity(me.value))
const showAllRequests = ref(false)
const visibleRequests = computed(() => (showAllRequests.value ? requests.value : requests.value.slice(0, 1)))
const showCapacityBanner = computed(() => me.value.profile.capacity_prompt && activeMentorships.value.length > 0)
const capacityPercent = computed(() =>
  Math.min(100, (activeMentorships.value.length / me.value.profile.capacity) * 100),
)

const sessions = computed(() => store.sessionsForMentor(me.value.id))
const upcoming = computed(() => store.upcomingOf(sessions.value))
const history = computed(() => store.historyOf(sessions.value))
const toLog = computed(() => history.value.filter((s) => !s.mentor_log))
const unreadMessages = computed(() => store.totalUnread(me.value.id))
const chart = computed(() => store.weeklyCounts(sessions.value.map((s) => s.scheduled_at)))

const stats = computed(() => [
  { label: 'Active mentees', value: activeMentorships.value.length, icon: 'bi-people' },
  { label: 'Open requests', value: requests.value.length, icon: 'bi-inbox', alert: hasCapacity.value && requests.value.length > 0 },
  { label: 'Upcoming sessions', value: upcoming.value.length, icon: 'bi-calendar-event', to: '/mentor/sessions' },
  { label: 'Sessions to log', value: toLog.value.length, icon: 'bi-pencil-square', to: '/mentor/sessions?tab=previous', alert: toLog.value.length > 0 },
  { label: 'Unread messages', value: unreadMessages.value, icon: 'bi-chat-dots', to: '/mentor/chat', alert: unreadMessages.value > 0 },
])

const feedbackTotals = computed(() => {
  const totals = { POSITIVE: 0, NEUTRAL: 0, NEGATIVE: 0 }
  sessions.value.forEach((s) => {
    if (s.feedback) totals[s.feedback.sentiment] += 1
  })
  return totals
})
const latestFeedback = computed(() => history.value.find((s) => s.feedback))

const menteeOf = (mentorship) => store.userById(mentorship.mentee_id)
const completedFor = (mentorship) =>
  sessions.value.filter((s) => s.mentorship_id === mentorship.id && s.status === 'COMPLETED').length
const nextSessionFor = (mentorship) => upcoming.value.find((s) => s.mentorship_id === mentorship.id)
const endRequests = computed(() =>
  activeMentorships.value
    .map((mentorship) => ({ mentorship, request: store.pendingEndRequest(mentorship.id) }))
    .filter((item) => item.request),
)

const endingFor = ref(null)
function submitEnd({ reason, feedback }) {
  const request = store.requestEnd(endingFor.value.id, me.value.id, reason, feedback)
  endingFor.value = null
  router.push(`/mentor/end-mentorship/${request.id}`)
}

const schedulingFor = ref(null)
</script>

<template>
  <UnderReviewPanel v-if="!verified" />

  <div v-else class="dash-page">
    <!-- Welcome -->
    <section class="dash-hero maroon-dots">
      <div class="flex-grow-1" style="min-width: 0">
        <h1 class="h3 text-white mb-1">Welcome, {{ firstName(me.full_name) }}</h1>
        <p class="mb-2">{{ me.profile.current_role }} &middot; Batch of {{ me.profile.graduation_year }}</p>
        <div class="d-flex flex-wrap gap-2">
          <span v-for="domain in me.profile.domains.slice(0, 4)" :key="domain" class="hero-chip">{{ domain }}</span>
        </div>
      </div>
      <div class="hero-card">
        <div class="small fw-semibold">Mentee capacity</div>
        <div class="d-flex align-items-baseline gap-2">
          <span class="fs-5 fw-bold lh-sm">{{ activeMentorships.length }} of {{ me.profile.capacity }}</span>
          <span class="small text-secondary">{{ hasCapacity ? 'room for more' : 'at capacity' }}</span>
        </div>
        <div
          class="progress mt-1"
          role="progressbar"
          aria-label="Mentee slots in use"
          :aria-valuenow="activeMentorships.length"
          aria-valuemin="0"
          :aria-valuemax="me.profile.capacity"
          style="height: 0.45rem"
        >
          <div class="progress-bar" :style="{ width: `${capacityPercent}%`, background: 'var(--brand)' }"></div>
        </div>
      </div>
    </section>

    <!-- Things that need a response -->
    <div v-if="showCapacityBanner || endRequests.length" class="d-grid gap-2">
      <div v-if="showCapacityBanner" class="notice notice-warning py-2 d-flex flex-wrap justify-content-between align-items-center gap-2">
        <strong>Can you take another mentee? (Admin)</strong>
        <div class="d-flex gap-2">
          <button type="button" class="btn btn-primary btn-sm px-3" @click="store.optInForCapacity(me.id)">Opt-in</button>
          <button type="button" class="btn btn-neutral btn-sm px-3" @click="store.dismissCapacityPrompt(me.id)">Dismiss</button>
        </div>
      </div>
      <RouterLink
        v-for="{ mentorship, request } in endRequests"
        :key="request.id"
        :to="`/mentor/end-mentorship/${request.id}`"
        class="notice py-2 d-block text-decoration-none"
        :class="request.initiated_by === me.id ? 'notice-warning' : 'notice-danger'"
      >
        <template v-if="request.initiated_by === me.id">Your end request is waiting for {{ firstName(menteeOf(mentorship).full_name) }}. View request</template>
        <template v-else><strong>{{ menteeOf(mentorship).full_name }} asked to end this mentorship.</strong> Respond now</template>
      </RouterLink>
    </div>

    <!-- At a glance -->
    <div class="dash-stats">
      <component :is="stat.to ? 'RouterLink' : 'div'" v-for="stat in stats" :key="stat.label" :to="stat.to" class="stat-tile" :class="{ 'alert-tone': stat.alert }">
        <i class="bi float-end" :class="stat.icon" aria-hidden="true"></i>
        <strong>{{ stat.value }}</strong>{{ stat.label }}
      </component>
    </div>

    <div class="dash-body">
      <div class="dash-col">
        <!-- Active mentees -->
        <section>
          <h2 class="section-title mb-2">{{ activeMentorships.length > 1 ? 'Active mentees' : 'Active mentee' }}</h2>
          <div class="d-grid gap-3">
            <article v-for="mentorship in activeMentorships" :key="mentorship.id" class="panel panel-white mentee-card">
              <div class="d-flex align-items-center gap-3 mb-2">
                <UserAvatar :user="menteeOf(mentorship)" :size="48" />
                <div class="flex-grow-1" style="min-width: 0">
                  <div class="fw-bold fs-6">{{ menteeOf(mentorship).full_name }}</div>
                  <div class="small text-secondary">{{ levelLabel(menteeOf(mentorship)) }} &middot; Roll {{ menteeOf(mentorship).profile.roll_number }}</div>
                  <div class="small text-secondary">Mentoring since {{ shortDate(mentorship.started_at) }}</div>
                </div>
              </div>
              <div class="d-flex flex-wrap gap-2 mb-2">
                <span v-for="need in needsSummary(menteeOf(mentorship))" :key="need" class="chip">{{ need }}</span>
              </div>
              <dl class="fact-grid mentee-facts">
                <div>
                  <dt>Email</dt>
                  <dd class="text-break"><a :href="`mailto:${menteeOf(mentorship).email}`">{{ menteeOf(mentorship).email }}</a></dd>
                </div>
                <div>
                  <dt>Sessions logged</dt>
                  <dd>{{ completedFor(mentorship) }}</dd>
                </div>
                <div>
                  <dt>Next session</dt>
                  <dd>{{ nextSessionFor(mentorship) ? dateTime(nextSessionFor(mentorship).scheduled_at) : 'Not scheduled' }}</dd>
                </div>
              </dl>
              <div class="d-flex flex-wrap gap-2">
                <RouterLink class="btn btn-primary btn-sm" :to="{ path: '/mentor/chat', query: { with: mentorship.id } }">
                  <i class="bi bi-chat-dots" aria-hidden="true"></i> Message
                  <span v-if="store.unreadCount(mentorship.id, me.id)" class="badge rounded-pill bg-white text-primary ms-1">{{ store.unreadCount(mentorship.id, me.id) }}</span>
                </RouterLink>
                <button type="button" class="btn btn-neutral btn-sm" @click="schedulingFor = mentorship">
                  <i class="bi bi-calendar-plus" aria-hidden="true"></i> Schedule session
                </button>
                <button
                  v-if="!store.pendingEndRequest(mentorship.id)"
                  type="button"
                  class="btn btn-outline-primary btn-sm ms-sm-auto"
                  @click="endingFor = mentorship"
                >
                  End Mentorship
                </button>
              </div>
            </article>
            <div v-if="!activeMentorships.length" class="panel panel-dashed text-center">
              <i class="bi bi-person-plus" aria-hidden="true"></i>
              You don't have an active mentee yet. Accept a request to get started.
            </div>
          </div>
        </section>

        <!-- Requests appear only while the mentor has room; listed first if there is no mentee yet -->
        <section v-if="hasCapacity" :class="{ 'order-first': !activeMentorships.length }">
          <div class="d-flex justify-content-between align-items-baseline mb-2">
            <h2 class="section-title">Requests ({{ requests.length }})</h2>
            <a v-if="requests.length > 1" href="#" class="small" @click.prevent="showAllRequests = !showAllRequests">
              {{ showAllRequests ? 'Show less' : 'View all' }}
            </a>
          </div>
          <div class="d-grid gap-3">
            <article v-for="request in visibleRequests" :key="request.id" class="panel panel-brand p-3">
              <div class="d-flex align-items-center gap-3 mb-2">
                <UserAvatar :user="menteeOf(request)" :size="44" />
                <div>
                  <div class="fw-bold">{{ menteeOf(request).full_name }}</div>
                  <div class="small">{{ levelLabel(menteeOf(request)) }} &middot; Sent {{ timeAgo(request.requested_at) }}</div>
                </div>
              </div>
              <div class="small fw-bold">Stated career goals</div>
              <p class="small mb-2">"{{ request.message }}"</p>
              <div class="d-flex flex-wrap gap-2 mb-3">
                <span v-for="need in needsSummary(menteeOf(request))" :key="need" class="status-pill pill-brand fw-normal">{{ need }}</span>
              </div>
              <div class="d-flex gap-2">
                <button type="button" class="btn btn-primary btn-sm px-4" @click="store.acceptRequest(request.id)">Accept</button>
                <button type="button" class="btn btn-neutral btn-sm px-4" @click="store.declineRequest(request.id)">Reject</button>
              </div>
            </article>
            <div v-if="!requests.length" class="panel text-secondary">No requests right now. Mentees who pick you will appear here.</div>
          </div>
        </section>

        <section class="panel panel-white py-2 px-3">
          <p v-if="!sessions.length" class="small text-secondary py-1 mb-0">
            <i class="bi bi-bar-chart" aria-hidden="true"></i> Your weekly sessions chart will appear after your first session.
          </p>
          <WeekChart
            v-else
            caption="Sessions per week"
            :labels="chart.labels"
            :series="[{ name: 'Sessions', color: '#A31D33', values: chart.counts }]"
            :height="chartHeight"
          />
        </section>
      </div>

      <div class="dash-col has-chat-button">
        <!-- Upcoming sessions -->
        <section>
          <div class="d-flex justify-content-between align-items-baseline mb-2">
            <h2 class="section-title">Upcoming Sessions</h2>
            <RouterLink to="/mentor/sessions" class="small">View all</RouterLink>
          </div>
          <div class="d-grid gap-2">
            <SessionBanner v-if="upcoming[0]" :session="upcoming[0]" :counterpart="store.sessionMentee(upcoming[0])" to="/mentor/sessions" />
            <div v-for="session in upcoming.slice(1, 3)" :key="session.id" class="list-row">
              <div>
                <strong>{{ session.topic }}</strong>
                <span class="dot-sep">{{ store.sessionMentee(session).full_name }}</span>
                <div class="small text-secondary">{{ dateTime(session.scheduled_at) }}</div>
              </div>
            </div>
            <p v-if="!upcoming.length" class="panel text-secondary mb-0">Nothing scheduled yet.</p>
          </div>
        </section>

        <!-- Feedback -->
        <section>
          <h2 class="section-title mb-2">Mentee feedback so far</h2>
          <div class="panel panel-white">
            <div class="d-flex flex-wrap gap-3">
              <span v-for="(count, sentiment) in feedbackTotals" :key="sentiment" class="d-inline-flex align-items-center gap-2">
                <StatusPill :status="sentiment" /> <strong>{{ count }}</strong>
              </span>
            </div>
            <p v-if="latestFeedback" class="small text-secondary mt-2 mb-0">
              Latest: "{{ latestFeedback.feedback.comment }}" ({{ latestFeedback.topic }})
            </p>
            <p v-else class="small text-secondary mt-2 mb-0">Feedback will appear here after your first sessions.</p>
          </div>
        </section>
      </div>
    </div>

    <EndMentorshipModal v-if="endingFor" @close="endingFor = null" @submit="submitEnd" />
    <CreateSessionModal v-if="schedulingFor" :mentorship-id="schedulingFor.id" @close="schedulingFor = null" />
  </div>
</template>

<style scoped>
.mentee-card { padding: 0.85rem 1rem; }
.mentee-facts { grid-template-columns: minmax(0, 1.7fr) minmax(0, 0.8fr) minmax(0, 1fr); margin: 0 0 0.75rem; padding: 0.5rem 0; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); }

@media (max-width: 575.98px) {
  .mentee-facts { grid-template-columns: minmax(0, 1fr); }
}
</style>
