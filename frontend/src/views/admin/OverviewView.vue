<script setup>
import { computed, onMounted, ref } from 'vue'
import { aiApi } from '@/api/ai'
import PieChart from '@/components/PieChart.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import WeekChart from '@/components/WeekChart.vue'
import AdminUserModal from '@/components/admin/AdminUserModal.vue'
import EscalationModal from '@/components/admin/EscalationModal.vue'
import { usePlatformStore } from '@/stores/platform'
import { daysWaiting, timeAgo } from '@/utils/format'
import { levelLabel } from '@/utils/profile'

const store = usePlatformStore()

// Counts and charts come from the backend's /admin/overview and /admin/analytics.
const overview = computed(() => store.db.overview ?? {})
const completedCount = computed(() => overview.value.mentorships_completed ?? 0)
const failedCount = computed(() => overview.value.mentorships_failed ?? 0)
const analytics = computed(() => store.db.analytics)
const pendingCount = computed(() => overview.value.under_review ?? 0)
const stalled = computed(() => store.openEscalations('STALLED'))
const conflicts = computed(() => store.openEscalations('CONFLICT'))

const activeMentorships = computed(() => overview.value.active_mentorships ?? 0)
const menteesWithoutMentor = computed(() => overview.value.mentees_without_mentor ?? 0)

const stats = computed(() => {
  const open = (overview.value.open_stalled ?? 0) + (overview.value.open_conflicts ?? 0)
  return [
    { label: 'Total mentors', value: overview.value.mentors ?? 0, icon: 'bi-person-badge', to: '/admin/mentors' },
    { label: 'Total mentees', value: overview.value.mentees ?? 0, icon: 'bi-mortarboard', to: '/admin/mentees' },
    { label: 'Verified users', value: overview.value.verified_users ?? 0, icon: 'bi-patch-check', to: '/admin/mentees' },
    // { label: 'Mentorships not completed', value: overview.value.mentorships_failed ?? 0, icon: 'bi-patch-check', to: '/admin/mentees' },
    // { label: 'Mentorships completed', value: overview.value.mentorships_completed ?? 0, icon: 'bi-patch-check', to: '/admin/mentees' },
    { label: 'Unverified users', value: pendingCount.value, icon: 'bi-hourglass-split', to: '/admin/mentees?tab=new', alert: pendingCount.value > 0 },
    { label: 'Escalations', value: open, icon: 'bi-exclamation-triangle', to: '/admin/escalations', alert: open > 0 },
  ]
})

const weekLabel = (day) => new Date(`${day}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })
const signups = computed(() => ({
  labels: (analytics.value?.week_starts ?? []).map(weekLabel),
  counts: analytics.value?.signups ?? [],
}))
const series = computed(() => [
  { name: 'Signups', color: '#A31D33', values: analytics.value?.signups ?? [] },
  { name: 'Sessions', color: '#2F6DB5', values: analytics.value?.sessions ?? [] },
])

// Longest wait first, so the oldest problems are handled first.
const escalations = computed(() =>
  [...stalled.value, ...conflicts.value].sort((a, b) => new Date(a.created_at) - new Date(b.created_at)),
)
const escalationTitle = (item) => {
  const mentee = item.mentee.full_name
  if (item.type === 'STALLED') return mentee
  return `${mentee} / ${item.mentor_name}`
}
const escalationDetail = (item) => (item.type === 'STALLED' ? `Wants: ${item.requested_topic}` : `Wants: ${item.wants}`)

const menteeSlices = computed(() => {
  const counts = analytics.value?.mentee_status ?? {}
  return [
    { label: 'Matched', value: counts.matched ?? 0, color: '#A31D33' },
    { label: 'Looking for a mentor', value: counts.looking_for_mentor ?? 0, color: '#2F6DB5' },
    { label: 'Under review', value: counts.under_review ?? 0, color: '#D08700' },
    { label: 'Rejected or restricted', value: counts.rejected_or_restricted ?? 0, color: '#16A37C' },
  ]
})

const verificationTables = computed(() => [
  {
    title: 'New mentee verification',
    link: '/admin/mentees?tab=new',
    heading: 'Student',
    users: store.pendingMentees,
    detail: levelLabel,
    empty: 'No registrations are waiting.',
  },
  {
    title: 'New mentor verification',
    link: '/admin/mentors?tab=new',
    heading: 'Applicant',
    users: store.pendingMentors,
    detail: (user) => `${user.profile.industry} · ${user.profile.years_experience} yrs`,
    empty: 'No applications are waiting.',
  },
])

const detailsFor = ref(null)
const escalationFor = ref(null)
const insights = ref(JSON.parse(sessionStorage.getItem('admin_insights') || 'null'))
const insightsBusy = ref(false)

async function loadInsights() {
  insightsBusy.value = true
  try {
    const data = await aiApi.adminInsights()
    insights.value = data
    sessionStorage.setItem('admin_insights', JSON.stringify(data))
  } catch (error) {
    store.toast(error.message, 'warning')
  } finally {
    insightsBusy.value = false
  }
}

onMounted(() => {
  if (!insights.value) {
    loadInsights()
  }
})
</script>

<template>
  <div class="dash-page">
    <!-- Welcome -->
    <section class="dash-hero maroon-dots">
      <div class="flex-grow-1" style="min-width: 0">
        <h1 class="h3 text-white mb-1">Welcome, Admin</h1>
        <p class="mb-2">Here's how the IITM BS mentoring programme is doing</p>
        <div class="d-flex flex-wrap gap-2">
          <span class="hero-chip">{{ completedCount }} Mentorships completed</span>
          <span class="hero-chip">{{ failedCount }} Mentorships failed</span>
          <span class="hero-chip">{{ stalled.length }} stalled {{ stalled.length === 1 ? 'request' : 'requests' }}</span>
          <span class="hero-chip">{{ conflicts.length }} {{ conflicts.length === 1 ? 'conflict' : 'conflicts' }}</span>
        </div>
      </div>
      <div class="hero-card">
        <div class="small fw-semibold">Active mentorships</div>
        <div class="fs-4 fw-bold lh-sm">{{ activeMentorships }}</div>
        <div class="small text-secondary">{{ menteesWithoutMentor }} {{ menteesWithoutMentor === 1 ? 'mentee' : 'mentees' }} without a mentor</div>
      </div>
    </section>

    <!-- At a glance -->
    <div class="dash-stats">
      <RouterLink v-for="stat in stats" :key="stat.label" :to="stat.to" class="stat-tile" :class="{ 'alert-tone': stat.alert }">
        <i class="bi float-end" :class="stat.icon" aria-hidden="true"></i>
        <strong>{{ stat.value }}</strong>{{ stat.label }}
      </RouterLink>
    </div>

    <div class="dash-fill admin-grid">
      <section class="panel panel-white admin-chart admin-bar">
        <WeekChart caption="Signups and sessions per week" :labels="signups.labels" :series="series" fill />
      </section>
      <section class="panel panel-white admin-chart admin-pie">
        <PieChart caption="Mentee status" :slices="menteeSlices" unit="mentees" />
      </section>

      <section class="panel panel-white admin-insights">
        <div class="d-flex align-items-center justify-content-between gap-2 mb-2">
          <h2 class="section-title mb-0">AI programme insights</h2>
          <button type="button" class="btn btn-sm btn-soft-info" :disabled="insightsBusy" @click="loadInsights">
            <span v-if="insightsBusy" class="spinner-border spinner-border-sm" aria-hidden="true"></span>
            <i v-else class="bi bi-arrow-clockwise" aria-hidden="true"></i>
            Refresh
          </button>
        </div>
        <div v-if="insightsBusy && !insights" class="text-secondary small">Building the latest programme digest...</div>
        <div v-else-if="insights" class="row g-3">
          <div class="col-md-4">
            <div class="fw-semibold small text-secondary">Highlights</div>
            <ul class="small mb-0"><li v-for="item in insights.highlights" :key="item">{{ item }}</li></ul>
          </div>
          <div class="col-md-4">
            <div class="fw-semibold small text-secondary">Top topics</div>
            <ul class="small mb-0"><li v-for="item in insights.top_topics" :key="item">{{ item }}</li></ul>
          </div>
          <div class="col-md-4">
            <div class="fw-semibold small text-secondary">Risk flags</div>
            <ul class="small mb-0"><li v-for="item in insights.risk_flags" :key="item">{{ item }}</li></ul>
          </div>
        </div>
        <p v-else class="text-secondary small mb-0">No insight digest is available yet. Refresh to see the latest insights.</p>
      </section>

      <section class="table-card">
        <div class="table-card-head">
          <h2 class="section-title">Open escalations ({{ escalations.length }})</h2>
          <RouterLink to="/admin/escalations" class="small text-nowrap">View all</RouterLink>
        </div>
        <div v-if="escalations.length" class="data-table-wrap">
          <table class="table table-sm table-hover align-middle data-table">
            <thead>
              <tr>
                <th scope="col">Request</th>
                <th scope="col"><span class="visually-hidden">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in escalations" :key="item.id" @click="escalationFor = item">
                <td>
                  <div class="d-flex flex-wrap align-items-center gap-1">
                    <span class="fw-semibold">{{ escalationTitle(item) }}</span>
                    <span class="status-pill table-pill" :class="item.type === 'STALLED' ? 'pill-warning' : 'pill-danger'">
                      {{ item.type === 'STALLED' ? 'Stalled' : 'Conflict' }}
                    </span>
                  </div>
                  <div class="small text-secondary">{{ escalationDetail(item) }} &middot; Waiting {{ daysWaiting(item.created_at) }}</div>
                </td>
                <td class="text-end">
                  <button type="button" class="btn btn-neutral btn-sm" :aria-label="`Review ${escalationTitle(item)}`" @click.stop="escalationFor = item">Review</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="table-card-empty">No open escalations. Everything is on track.</p>
      </section>

      <section v-for="table in verificationTables" :key="table.title" class="table-card">
        <div class="table-card-head">
          <h2 class="section-title">{{ table.title }} ({{ table.users.length }})</h2>
          <RouterLink :to="table.link" class="small text-nowrap">View all</RouterLink>
        </div>
        <div v-if="table.users.length" class="data-table-wrap">
          <table class="table table-sm table-hover align-middle data-table">
            <thead>
              <tr>
                <th scope="col">{{ table.heading }}</th>
                <th scope="col"><span class="visually-hidden">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="user in table.users" :key="user.id" @click="detailsFor = user.id">
                <td>
                  <div class="d-flex align-items-center gap-2">
                    <UserAvatar :user="user" :size="30" />
                    <div style="min-width: 0">
                      <div class="fw-semibold">{{ user.full_name }}</div>
                      <div class="small text-secondary">{{ table.detail(user) }} &middot; {{ timeAgo(user.created_at) }}</div>
                    </div>
                  </div>
                </td>
                <td class="text-end">
                  <button type="button" class="btn btn-neutral btn-sm" :aria-label="`View details for ${user.full_name}`" @click.stop="detailsFor = user.id">View</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="table-card-empty">{{ table.empty }}</p>
      </section>
    </div>

    <AdminUserModal v-if="detailsFor" :user-id="detailsFor" @close="detailsFor = null" />
    <EscalationModal v-if="escalationFor" :escalation="escalationFor" @close="escalationFor = null" />
  </div>
</template>

<style scoped>
.admin-grid { display: grid; grid-template-columns: minmax(0, 1fr); gap: 0.75rem; }
.admin-chart { position: relative; min-width: 0; padding: 0.6rem 0.9rem; }
.admin-insights { grid-column: 1 / -1; }

/* Tablets: charts on top, then an even two-column grid. */
@media (min-width: 768px) {
  .admin-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .admin-bar { grid-column: 1 / -1; }
}

/* Desktop: 12 columns. Large charts on top and three equal tables below, filling the window. */
@media (min-width: 992px) {
  .admin-grid { grid-template-columns: repeat(12, minmax(0, 1fr)); }
  .admin-bar { grid-column: span 8; }
  .admin-pie { grid-column: span 4; }
  .table-card { grid-column: span 4; }
}
@media (min-width: 768px) and (min-height: 620px) {
  .admin-grid { grid-template-rows: minmax(0, 1.2fr) repeat(2, minmax(0, 1fr)); }
}
@media (min-width: 992px) and (min-height: 620px) {
  .admin-grid { grid-template-rows: minmax(0, 11fr) minmax(0, 9fr); }
}
</style>
