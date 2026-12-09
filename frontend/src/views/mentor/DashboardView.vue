<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import EndMentorshipModal from '@/components/EndMentorshipModal.vue'
import StatusPill from '@/components/StatusPill.vue'
import UnderReviewPanel from '@/components/UnderReviewPanel.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import WeekChart from '@/components/WeekChart.vue'
import CreateSessionModal from '@/components/mentor/CreateSessionModal.vue'
import { usePlatformStore } from '@/stores/platform'
import { dateTime, duration, firstName, shortDate, timeAgo } from '@/utils/format'
import { levelLabel, needsSummary } from '@/utils/profile'

const store = usePlatformStore()
const router = useRouter()

const me = computed(() => store.currentUser)
const verified = computed(() => me.value.status === 'VERIFIED')

const activeMentorships = computed(() => store.activeMentorshipsForMentor(me.value.id))
const requests = computed(() => store.requestsForMentor(me.value.id))
const hasCapacity = computed(() => store.hasCapacity(me.value))
// With no mentee yet, incoming requests take the main spot.
const hasMentees = computed(() => activeMentorships.value.length > 0)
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
  { label: 'Sessions to log', value: toLog.value.length, icon: 'bi-pencil-square', to: '/mentor/sessions?tab=history', alert: toLog.value.length > 0 },
  { label: 'Unread messages', value: unreadMessages.value, icon: 'bi-chat-dots', to: '/mentor/chat', alert: unreadMessages.value > 0 },
])

const feedbackTotals = computed(() => {
  const totals = { POSITIVE: 0, NEUTRAL: 0, NEGATIVE: 0 }
  sessions.value.forEach((s) => {
    if (s.feedback) totals[s.feedback.sentiment] += 1
  })
  return totals
})
const feedbackList = computed(() => history.value.filter((s) => s.feedback))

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
async function submitEnd({ reason, feedback }) {
  const request = await store.requestEnd(endingFor.value.id, me.value.id, reason, feedback)
  if (!request) return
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
        <strong>The admin team asks: can you take another mentee?</strong>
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

    <div class="dash-fill mentor-grid" :class="{ 'three-below': hasCapacity }">
      <section class="table-card" :class="hasMentees ? 'grid-primary order-1' : 'grid-below order-3'">
        <div class="table-card-head">
          <h2 class="section-title">{{ activeMentorships.length > 1 ? `Active mentees (${activeMentorships.length})` : 'Active mentee' }}</h2>
        </div>
        <div class="table-card-body">
          <div class="d-grid gap-3">
            <article v-for="mentorship in activeMentorships" :key="mentorship.id">
              <div class="d-flex flex-wrap align-items-center gap-2 mb-2">
                <UserAvatar :user="menteeOf(mentorship)" :size="44" />
                <div class="me-auto" style="min-width: 0">
                  <div class="fw-bold">{{ menteeOf(mentorship).full_name }}</div>
                  <div class="small text-secondary">{{ levelLabel(menteeOf(mentorship)) }} &middot; Roll {{ menteeOf(mentorship).profile.roll_number }}</div>
                  <div class="small text-secondary">Mentoring since {{ shortDate(mentorship.started_at) }}</div>
                </div>
                <span class="d-flex flex-wrap gap-1">
                  <span v-for="need in needsSummary(menteeOf(mentorship))" :key="need" class="chip need-chip">{{ need }}</span>
                </span>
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
                  <dd>{{ nextSessionFor(mentorship) ? `${dateTime(nextSessionFor(mentorship).scheduled_at)} · ${duration(nextSessionFor(mentorship).duration_mins)}` : 'Not scheduled' }}</dd>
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
            <div v-if="!hasMentees" class="text-secondary small">
              <i class="bi bi-person-plus" aria-hidden="true"></i>
              You don't have an active mentee yet. Accept a request to get started.
            </div>
          </div>
        </div>
      </section>

      <!-- Requests appear only while the mentor has room -->
      <section v-if="hasCapacity" class="table-card" :class="hasMentees ? 'grid-below order-3' : 'grid-primary order-1'">
        <div class="table-card-head">
          <h2 class="section-title">Requests ({{ requests.length }})</h2>
        </div>
        <div class="table-card-body">
          <div class="d-grid gap-2">
            <article v-for="request in requests" :key="request.id" class="panel panel-brand">
              <div class="d-flex flex-wrap align-items-center gap-2 mb-2">
                <UserAvatar :user="menteeOf(request)" :size="40" />
                <div class="me-auto" style="min-width: 0">
                  <div class="fw-bold">{{ menteeOf(request).full_name }}</div>
                  <div class="small">{{ levelLabel(menteeOf(request)) }} &middot; Sent {{ timeAgo(request.requested_at) }}</div>
                </div>
                <div class="d-flex gap-2">
                  <button type="button" class="btn btn-primary btn-sm px-3" @click="store.acceptRequest(request.id)">Accept</button>
                  <button type="button" class="btn btn-neutral btn-sm px-3" @click="store.declineRequest(request.id)">Reject</button>
                </div>
              </div>
              <div class="small fw-bold">Stated career goals</div>
              <p class="small mb-2">"{{ request.message }}"</p>
              <div class="d-flex flex-wrap gap-1">
                <span v-for="need in needsSummary(menteeOf(request))" :key="need" class="status-pill pill-brand fw-normal">{{ need }}</span>
              </div>
            </article>
            <div v-if="!requests.length" class="text-secondary small">No requests right now. Mentees who pick you will appear here.</div>
          </div>
        </div>
      </section>

      <section class="panel panel-white mentor-chart order-2">
        <WeekChart
          v-if="sessions.length"
          caption="Sessions per week"
          :labels="chart.labels"
          :series="[{ name: 'Sessions', color: '#A31D33', values: chart.counts }]"
          fill
        />
        <template v-else>
          <div class="fw-semibold small mb-1">Sessions per week</div>
          <p class="small text-secondary mb-0">
            <i class="bi bi-bar-chart" aria-hidden="true"></i> Your weekly sessions chart will appear after your first session.
          </p>
        </template>
      </section>

      <section class="table-card grid-below order-3">
        <div class="table-card-head">
          <h2 class="section-title">Upcoming Sessions ({{ upcoming.length }})</h2>
          <RouterLink to="/mentor/sessions" class="small text-nowrap">View all</RouterLink>
        </div>
        <div v-if="upcoming.length" class="data-table-wrap">
          <table class="table table-sm table-hover align-middle data-table">
            <thead>
              <tr>
                <th scope="col">Session</th>
                <th scope="col"><span class="visually-hidden">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(session, index) in upcoming" :key="session.id">
                <td>
                  <div class="d-flex flex-wrap align-items-center gap-1">
                    <span class="fw-semibold">{{ session.topic }}</span>
                    <span v-if="index === 0" class="status-pill pill-brand table-pill">Next</span>
                  </div>
                  <div class="small text-secondary">{{ store.sessionMentee(session).full_name }} &middot; {{ dateTime(session.scheduled_at) }} &middot; {{ duration(session.duration_mins) }}</div>
                </td>
                <td class="text-end">
                  <a class="btn btn-soft-info btn-sm" :href="session.meeting_link" target="_blank" rel="noopener noreferrer">Join</a>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="table-card-empty">Nothing scheduled yet.</p>
      </section>

      <section class="table-card grid-below order-3 has-chat-button">
        <div class="table-card-head">
          <h2 class="section-title">Mentee feedback so far</h2>
        </div>
        <div class="feedback-totals">
          <span v-for="(count, sentiment) in feedbackTotals" :key="sentiment" class="d-inline-flex align-items-center gap-1">
            <StatusPill :status="sentiment" /> <strong>{{ count }}</strong>
          </span>
        </div>
        <div v-if="feedbackList.length" class="data-table-wrap">
          <table class="table table-sm align-middle data-table static-rows">
            <thead>
              <tr>
                <th scope="col">Feedback</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="session in feedbackList" :key="session.id">
                <td>
                  <div>"{{ session.feedback.comment }}"</div>
                  <div class="small text-secondary">{{ session.topic }} &middot; {{ shortDate(session.scheduled_at) }}</div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="table-card-empty">Feedback will appear here after your first sessions.</p>
      </section>
    </div>

    <EndMentorshipModal v-if="endingFor" @close="endingFor = null" @submit="submitEnd" />
    <CreateSessionModal v-if="schedulingFor" :mentorship-id="schedulingFor.id" @close="schedulingFor = null" />
  </div>
</template>

<style scoped>
.mentee-facts { grid-template-columns: minmax(0, 1.7fr) minmax(0, 0.8fr) minmax(0, 1fr); margin: 0 0 0.6rem; padding: 0.4rem 0; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); }
.need-chip { padding: 0.05rem 0.6rem; font-size: 0.76rem; }
.feedback-totals { display: flex; flex-shrink: 0; flex-wrap: wrap; gap: 0.25rem 0.75rem; padding: 0 0.8rem 0.5rem; font-size: 0.85rem; }
.mentor-grid { display: grid; grid-template-columns: minmax(0, 1fr); gap: 0.75rem; }
.mentor-chart { position: relative; min-width: 0; padding: 0.6rem 0.9rem; }

/* Tablets: the main card on top, then two cards per row. */
@media (min-width: 768px) {
  .mentor-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .grid-primary, .mentor-chart { grid-column: 1 / -1; }
  .three-below .mentor-chart { grid-column: auto; }
}

/* Desktop: 12 columns, with the main card and chart on top and the rest below. */
@media (min-width: 992px) {
  .mentor-grid { grid-template-columns: repeat(12, minmax(0, 1fr)); }
  .mentor-grid > .grid-primary { grid-column: span 7; }
  .mentor-grid > .mentor-chart { grid-column: span 5; }
  .mentor-grid > .grid-below { grid-column: span 6; }
  .three-below > .grid-below { grid-column: span 4; }
}

@media (min-width: 768px) and (min-height: 620px) {
  .mentor-grid { grid-template-rows: minmax(0, 1.3fr) minmax(0, 1fr) minmax(0, 1fr); }
  .three-below { grid-template-rows: minmax(0, 1.3fr) repeat(2, minmax(0, 1fr)); }
}
@media (min-width: 992px) and (min-height: 620px) {
  .mentor-grid, .three-below { grid-template-rows: minmax(0, 1.25fr) minmax(0, 1fr); }
}

@media (max-width: 575.98px) {
  .mentee-facts { grid-template-columns: minmax(0, 1fr); }
}
</style>
