<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StatusPill from '@/components/StatusPill.vue'
import AdminUserModal from '@/components/admin/AdminUserModal.vue'
import PaginationBar from '@/components/admin/PaginationBar.vue'
import { AcademicLevel } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'
import { timeAgo } from '@/utils/format'
import { levelLabel } from '@/utils/profile'

const PAGE_SIZE = 6

const store = usePlatformStore()
const route = useRoute()
const router = useRouter()

const tab = computed(() => (route.query.tab === 'new' ? 'new' : 'active'))
const search = ref('')
const level = ref('')
const page = ref(1)
const detailsFor = ref(null)

const filtered = computed(() => {
  const term = search.value.trim().toLowerCase()
  return store.manageableMentees
    .filter((m) => !level.value || m.profile.academic_level === level.value)
    .filter((m) => !term || [m.full_name, m.email, levelLabel(m)].join(' ').toLowerCase().includes(term))
})
const pages = computed(() => Math.max(1, Math.ceil(filtered.value.length / PAGE_SIZE)))
const visible = computed(() => filtered.value.slice((page.value - 1) * PAGE_SIZE, page.value * PAGE_SIZE))
watch([search, level], () => {
  page.value = 1
})

const mentorName = (mentee) => {
  const mentorship = store.activeMentorshipForMentee(mentee.id)
  return mentorship ? `Mentor: ${store.userById(mentorship.mentor_id).full_name}` : 'No mentor yet'
}
const sessionCount = (mentee) => {
  const count = store.sessionsForMentee(mentee.id).filter((s) => s.status === 'COMPLETED').length
  return `${count} ${count === 1 ? 'session' : 'sessions'}`
}
</script>

<template>
  <div>
    <h1 class="page-title">Mentees</h1>
    <div class="tab-toggle" role="tablist">
      <button type="button" role="tab" class="btn" :class="tab === 'active' ? 'btn-primary' : 'btn-neutral fw-normal'" :aria-selected="tab === 'active'" @click="router.replace({ query: {} })">
        Active ({{ store.manageableMentees.length }})
      </button>
      <button type="button" role="tab" class="btn" :class="tab === 'new' ? 'btn-primary' : 'btn-neutral fw-normal'" :aria-selected="tab === 'new'" @click="router.replace({ query: { tab: 'new' } })">
        New registrations ({{ store.pendingMentees.length }})
      </button>
    </div>

    <template v-if="tab === 'active'">
      <div class="row g-2 mb-3">
        <div class="col-md-9">
          <input v-model="search" type="search" class="form-control" aria-label="Search mentees" placeholder="Search by name, email or level" />
        </div>
        <div class="col-md-3">
          <select v-model="level" class="form-select" aria-label="Filter by level">
            <option value="">All levels</option>
            <option v-for="(label, key) in AcademicLevel" :key="key" :value="key">{{ label }}</option>
          </select>
        </div>
      </div>
      <div class="row row-cols-1 row-cols-sm-2 row-cols-xl-3 g-3">
        <div v-for="mentee in visible" :key="mentee.id" class="col">
          <button type="button" class="tile" @click="detailsFor = mentee.id">
            <div class="tile-title d-flex justify-content-between align-items-center gap-2">
              {{ mentee.full_name }}
              <StatusPill v-if="mentee.status === 'RESTRICTED'" status="RESTRICTED" />
            </div>
            <div>{{ levelLabel(mentee) }}</div>
            <div>{{ mentorName(mentee) }}</div>
            <div class="text-secondary">{{ sessionCount(mentee) }}</div>
          </button>
        </div>
      </div>
      <p v-if="!visible.length" class="text-secondary mt-3">No mentees match your search.</p>
      <p v-else class="small text-secondary mt-3 mb-0">Click a tile to view mentee details, mentors and session history.</p>
      <PaginationBar v-model="page" :pages="pages" />
    </template>

    <template v-else>
      <div class="row row-cols-1 row-cols-sm-2 row-cols-xl-3 g-3">
        <div v-for="mentee in store.pendingMentees" :key="mentee.id" class="col">
          <button type="button" class="tile" @click="detailsFor = mentee.id">
            <div class="tile-title">{{ mentee.full_name }}</div>
            <div>{{ levelLabel(mentee) }}</div>
            <div class="text-break">{{ mentee.email }}</div>
            <div class="text-secondary">Registered {{ timeAgo(mentee.created_at) }}</div>
          </button>
        </div>
      </div>
      <p v-if="!store.pendingMentees.length" class="text-secondary">All caught up. No registrations are waiting.</p>
      <p v-else class="small text-secondary mt-3">Click a tile for full registration details. Reject opens the feedback modal.</p>
    </template>

    <AdminUserModal v-if="detailsFor" :user-id="detailsFor" @close="detailsFor = null" />
  </div>
</template>
