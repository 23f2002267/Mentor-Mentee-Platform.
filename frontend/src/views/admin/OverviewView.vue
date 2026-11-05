<script setup>
import { computed, ref } from 'vue'
import WeekChart from '@/components/WeekChart.vue'
import AdminUserModal from '@/components/admin/AdminUserModal.vue'
import { usePlatformStore } from '@/stores/platform'
import { levelLabel } from '@/utils/profile'

const store = usePlatformStore()

const nonAdmins = computed(() => [...store.mentors, ...store.mentees])
const stats = computed(() => [
  { label: 'Total mentors', value: store.mentors.length, to: '/admin/mentors' },
  { label: 'Total mentees', value: store.mentees.length, to: '/admin/mentees' },
  { label: 'Verified users', value: nonAdmins.value.filter((u) => u.status === 'VERIFIED').length, to: '/admin/mentees' },
  {
    label: 'Unverified users',
    value: store.pendingMentors.length + store.pendingMentees.length,
    to: '/admin/mentees?tab=new',
    alert: true,
  },
  {
    label: 'Escalations',
    value: store.openEscalations('STALLED').length + store.openEscalations('CONFLICT').length,
    to: '/admin/escalations',
    alert: true,
  },
])

const signups = computed(() => store.weeklyCounts(nonAdmins.value.map((u) => u.created_at)))
const sessions = computed(() => store.weeklyCounts(store.db.sessions.map((s) => s.scheduled_at)))
const series = computed(() => [
  { name: 'Signups', color: '#A31D33', values: signups.value.counts },
  { name: 'Sessions', color: '#2F6DB5', values: sessions.value.counts },
])

const detailsFor = ref(null)
</script>

<template>
  <div>
    <h1 class="page-title">Overview</h1>
    <div class="row row-cols-2 row-cols-md-5 g-2 mb-3">
      <div v-for="stat in stats" :key="stat.label" class="col">
        <RouterLink :to="stat.to" class="stat-tile" :class="{ 'alert-tone': stat.alert }">
          <strong>{{ stat.value }}</strong>{{ stat.label }}
        </RouterLink>
      </div>
    </div>

    <div class="panel panel-white p-3 mb-4">
      <WeekChart caption="Signups and sessions per week" :labels="signups.labels" :series="series" />
    </div>

    <div class="row g-4">
      <div class="col-lg-6">
        <div class="d-flex justify-content-between align-items-baseline mb-2">
          <h2 class="section-title">New mentee verification</h2>
          <RouterLink to="/admin/mentees?tab=new" class="small">View all</RouterLink>
        </div>
        <div class="d-grid gap-2">
          <div v-for="user in store.pendingMentees.slice(0, 2)" :key="user.id" class="list-row">
            <div>
              <div class="fw-bold">{{ user.full_name }}</div>
              <div class="small text-secondary">{{ levelLabel(user) }}</div>
            </div>
            <button type="button" class="btn btn-neutral btn-sm" @click="detailsFor = user.id">View details</button>
          </div>
          <p v-if="!store.pendingMentees.length" class="text-secondary small mb-0">No registrations are waiting.</p>
        </div>
      </div>
      <div class="col-lg-6">
        <div class="d-flex justify-content-between align-items-baseline mb-2">
          <h2 class="section-title">New mentor verification</h2>
          <RouterLink to="/admin/mentors?tab=new" class="small">View all</RouterLink>
        </div>
        <div class="d-grid gap-2">
          <div v-for="user in store.pendingMentors.slice(0, 2)" :key="user.id" class="list-row">
            <div>
              <div class="fw-bold">{{ user.full_name }}</div>
              <div class="small text-secondary">{{ user.profile.industry }} &middot; {{ user.profile.years_experience }} yrs</div>
            </div>
            <button type="button" class="btn btn-neutral btn-sm" @click="detailsFor = user.id">View details</button>
          </div>
          <p v-if="!store.pendingMentors.length" class="text-secondary small mb-0">No applications are waiting.</p>
        </div>
      </div>
    </div>

    <AdminUserModal v-if="detailsFor" :user-id="detailsFor" @close="detailsFor = null" />
  </div>
</template>
