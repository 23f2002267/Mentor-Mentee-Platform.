<script setup>
import { computed, ref } from 'vue'
import WeekChart from '@/components/WeekChart.vue'
import AdminUserModal from '@/components/admin/AdminUserModal.vue'
import EscalationModal from '@/components/admin/EscalationModal.vue'
import { usePlatformStore } from '@/stores/platform'
import { daysWaiting } from '@/utils/format'
import { levelLabel } from '@/utils/profile'

const store = usePlatformStore()

const nonAdmins = computed(() => [...store.mentors, ...store.mentees])
const pendingCount = computed(() => store.pendingMentors.length + store.pendingMentees.length)
const stalled = computed(() => store.openEscalations('STALLED'))
const conflicts = computed(() => store.openEscalations('CONFLICT'))

const activeMentorships = computed(() => store.db.mentorships.filter((m) => m.status === 'ACTIVE').length)
const menteesWithoutMentor = computed(
  () => store.mentees.filter((m) => m.status === 'VERIFIED' && !store.activeMentorshipForMentee(m.id)).length,
)

const stats = computed(() => [
  { label: 'Total mentors', value: store.mentors.length, icon: 'bi-person-badge', to: '/admin/mentors' },
  { label: 'Total mentees', value: store.mentees.length, icon: 'bi-mortarboard', to: '/admin/mentees' },
  { label: 'Verified users', value: nonAdmins.value.filter((u) => u.status === 'VERIFIED').length, icon: 'bi-patch-check', to: '/admin/mentees' },
  { label: 'Unverified users', value: pendingCount.value, icon: 'bi-hourglass-split', to: '/admin/mentees?tab=new', alert: pendingCount.value > 0 },
  { label: 'Escalations', value: stalled.value.length + conflicts.value.length, icon: 'bi-exclamation-triangle', to: '/admin/escalations', alert: stalled.value.length + conflicts.value.length > 0 },
])

const signups = computed(() => store.weeklyCounts(nonAdmins.value.map((u) => u.created_at)))
const sessions = computed(() => store.weeklyCounts(store.db.sessions.map((s) => s.scheduled_at)))
const series = computed(() => [
  { name: 'Signups', color: '#A31D33', values: signups.value.counts },
  { name: 'Sessions', color: '#2F6DB5', values: sessions.value.counts },
])

// Longest wait first, so the oldest problems are handled first.
const escalations = computed(() =>
  [...stalled.value, ...conflicts.value].sort((a, b) => new Date(a.created_at) - new Date(b.created_at)),
)
const escalationTitle = (item) => {
  const mentee = store.userById(item.mentee_id).full_name
  if (item.type === 'STALLED') return mentee
  return `${mentee} / ${store.userById(store.mentorshipById(item.mentorship_id)?.mentor_id)?.full_name}`
}
const escalationDetail = (item) => (item.type === 'STALLED' ? `Wants: ${item.requested_topic}` : `Wants: ${item.wants}`)

const detailsFor = ref(null)
const escalationFor = ref(null)
</script>

<template>
  <div class="dash-page">
    <!-- Welcome -->
    <section class="dash-hero maroon-dots">
      <div class="flex-grow-1" style="min-width: 0">
        <h1 class="h3 text-white mb-1">Welcome, Admin</h1>
        <p class="mb-2">Here's how the IITM BS mentoring programme is doing</p>
        <div class="d-flex flex-wrap gap-2">
          <span class="hero-chip">{{ pendingCount }} {{ pendingCount === 1 ? 'account' : 'accounts' }} to review</span>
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

    <div class="dash-body">
      <div class="dash-col">
        <section class="panel panel-white py-2 px-3">
          <WeekChart caption="Signups and sessions per week" :labels="signups.labels" :series="series" :height="135" />
        </section>

        <section>
          <div class="d-flex justify-content-between align-items-baseline mb-2">
            <h2 class="section-title">Open escalations ({{ escalations.length }})</h2>
            <RouterLink to="/admin/escalations" class="small">View all</RouterLink>
          </div>
          <div class="d-grid gap-2">
            <div v-for="item in escalations.slice(0, 3)" :key="item.id" class="list-row compact">
              <div style="min-width: 0">
                <div class="d-flex flex-wrap align-items-center gap-2">
                  <strong>{{ escalationTitle(item) }}</strong>
                  <span class="status-pill" :class="item.type === 'STALLED' ? 'pill-warning' : 'pill-danger'">
                    {{ item.type === 'STALLED' ? 'Stalled' : 'Conflict' }}
                  </span>
                </div>
                <div class="small text-secondary">{{ escalationDetail(item) }} &middot; Waiting {{ daysWaiting(item.created_at) }}</div>
              </div>
              <button type="button" class="btn btn-neutral btn-sm" @click="escalationFor = item">Review</button>
            </div>
            <p v-if="!escalations.length" class="panel text-secondary mb-0">No open escalations. Everything is on track.</p>
          </div>
        </section>
      </div>

      <div class="dash-col">
        <section>
          <div class="d-flex justify-content-between align-items-baseline mb-2">
            <h2 class="section-title">New mentee verification ({{ store.pendingMentees.length }})</h2>
            <RouterLink to="/admin/mentees?tab=new" class="small">View all</RouterLink>
          </div>
          <div class="d-grid gap-2">
            <div v-for="user in store.pendingMentees.slice(0, 2)" :key="user.id" class="list-row compact">
              <div style="min-width: 0">
                <div class="fw-bold">{{ user.full_name }}</div>
                <div class="small text-secondary">{{ levelLabel(user) }}</div>
              </div>
              <button type="button" class="btn btn-neutral btn-sm" @click="detailsFor = user.id">View details</button>
            </div>
            <p v-if="!store.pendingMentees.length" class="panel text-secondary small mb-0">No registrations are waiting.</p>
          </div>
        </section>

        <section>
          <div class="d-flex justify-content-between align-items-baseline mb-2">
            <h2 class="section-title">New mentor verification ({{ store.pendingMentors.length }})</h2>
            <RouterLink to="/admin/mentors?tab=new" class="small">View all</RouterLink>
          </div>
          <div class="d-grid gap-2">
            <div v-for="user in store.pendingMentors.slice(0, 2)" :key="user.id" class="list-row compact">
              <div style="min-width: 0">
                <div class="fw-bold">{{ user.full_name }}</div>
                <div class="small text-secondary">{{ user.profile.industry }} &middot; {{ user.profile.years_experience }} yrs</div>
              </div>
              <button type="button" class="btn btn-neutral btn-sm" @click="detailsFor = user.id">View details</button>
            </div>
            <p v-if="!store.pendingMentors.length" class="panel text-secondary small mb-0">No applications are waiting.</p>
          </div>
        </section>
      </div>
    </div>

    <AdminUserModal v-if="detailsFor" :user-id="detailsFor" @close="detailsFor = null" />
    <EscalationModal v-if="escalationFor" :escalation="escalationFor" @close="escalationFor = null" />
  </div>
</template>
