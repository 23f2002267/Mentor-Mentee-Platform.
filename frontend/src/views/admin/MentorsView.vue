<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StatusPill from '@/components/StatusPill.vue'
import AdminUserModal from '@/components/admin/AdminUserModal.vue'
import PaginationBar from '@/components/admin/PaginationBar.vue'
import { Industries } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'
import { timeAgo } from '@/utils/format'

const PAGE_SIZE = 6

const store = usePlatformStore()
const route = useRoute()
const router = useRouter()

const tab = computed(() => (route.query.tab === 'new' ? 'new' : 'active'))
const search = ref('')
const industry = ref('')
const page = ref(1)
const detailsFor = ref(null)

const filtered = computed(() => {
  const term = search.value.trim().toLowerCase()
  return store.manageableMentors
    .filter((m) => !industry.value || m.profile.industry === industry.value)
    .filter((m) => !term || [m.full_name, m.profile.industry, m.profile.current_role, ...m.profile.tags].join(' ').toLowerCase().includes(term))
})
const pages = computed(() => Math.max(1, Math.ceil(filtered.value.length / PAGE_SIZE)))
const visible = computed(() => filtered.value.slice((page.value - 1) * PAGE_SIZE, page.value * PAGE_SIZE))
watch([search, industry], () => {
  page.value = 1
})

const proofSummary = (mentor) => {
  const file = mentor.profile.proofs.find((p) => /\.(pdf|jpe?g|png)$/i.test(p))
  return file ?? 'LinkedIn'
}
const activeCount = (mentor) => store.activeMentorshipsForMentor(mentor.id).length
</script>

<template>
  <div>
    <h1 class="page-title">Mentors</h1>
    <div class="tab-toggle" role="tablist">
      <button type="button" role="tab" class="btn" :class="tab === 'active' ? 'btn-primary' : 'btn-neutral fw-normal'" :aria-selected="tab === 'active'" @click="router.replace({ query: {} })">
        Verified / Active ({{ store.manageableMentors.length }})
      </button>
      <button type="button" role="tab" class="btn" :class="tab === 'new' ? 'btn-primary' : 'btn-neutral fw-normal'" :aria-selected="tab === 'new'" @click="router.replace({ query: { tab: 'new' } })">
        New applications ({{ store.pendingMentors.length }})
      </button>
    </div>

    <template v-if="tab === 'active'">
      <div class="row g-2 mb-3">
        <div class="col-md-9">
          <input v-model="search" type="search" class="form-control" aria-label="Search mentors" placeholder="Search by name, industry or skill" />
        </div>
        <div class="col-md-3">
          <select v-model="industry" class="form-select" aria-label="Filter by industry">
            <option value="">All industries</option>
            <option v-for="item in Industries" :key="item" :value="item">{{ item }}</option>
          </select>
        </div>
      </div>
      <div class="row row-cols-1 row-cols-sm-2 row-cols-xl-3 g-3">
        <div v-for="mentor in visible" :key="mentor.id" class="col">
          <button type="button" class="tile" @click="detailsFor = mentor.id">
            <div class="tile-title d-flex justify-content-between align-items-center gap-2">
              {{ mentor.full_name }}
              <StatusPill v-if="mentor.status === 'RESTRICTED'" status="RESTRICTED" />
            </div>
            <div>{{ mentor.profile.current_role }}</div>
            <div>{{ mentor.profile.years_experience }} yrs &middot; {{ activeCount(mentor) }} active {{ activeCount(mentor) === 1 ? 'mentee' : 'mentees' }}</div>
            <div class="text-secondary">{{ mentor.profile.tags.slice(0, 2).join(', ') }}</div>
          </button>
        </div>
      </div>
      <p v-if="!visible.length" class="text-secondary mt-3">No mentors match your search.</p>
      <p v-else class="small text-secondary mt-3 mb-0">Click a tile to view mentor details, assigned mentees and session history.</p>
      <PaginationBar v-model="page" :pages="pages" />
    </template>

    <template v-else>
      <div class="row row-cols-1 row-cols-sm-2 row-cols-xl-3 g-3">
        <div v-for="mentor in store.pendingMentors" :key="mentor.id" class="col">
          <button type="button" class="tile" @click="detailsFor = mentor.id">
            <div class="tile-title">{{ mentor.full_name }}</div>
            <div>{{ mentor.profile.industry }} &middot; {{ mentor.profile.years_experience }} yrs</div>
            <div>Proof: {{ proofSummary(mentor) }}</div>
            <div class="text-secondary">Applied {{ timeAgo(mentor.created_at) }}</div>
          </button>
        </div>
      </div>
      <p v-if="!store.pendingMentors.length" class="text-secondary">All caught up. No applications are waiting.</p>
      <p v-else class="small text-secondary mt-3">Click a tile to open the application, then accept or reject it. Reject opens the feedback modal.</p>
    </template>

    <AdminUserModal v-if="detailsFor" :user-id="detailsFor" @close="detailsFor = null" />
  </div>
</template>
