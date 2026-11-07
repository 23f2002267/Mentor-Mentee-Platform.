<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StatusPill from '@/components/StatusPill.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import AdminUserModal from '@/components/admin/AdminUserModal.vue'
import PaginationBar from '@/components/admin/PaginationBar.vue'
import { Industries } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'
import { timeAgo } from '@/utils/format'

const PAGE_SIZE = 8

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

const proofSummary = (mentor) => mentor.profile.proofs.find((p) => /\.(pdf|jpe?g|png)$/i.test(p)) ?? 'LinkedIn'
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
        <div class="col-md-8 col-lg-9">
          <input v-model="search" type="search" class="form-control" aria-label="Search mentors" placeholder="Search by name, industry or skill" />
        </div>
        <div class="col-md-4 col-lg-3">
          <select v-model="industry" class="form-select" aria-label="Filter by industry">
            <option value="">All industries</option>
            <option v-for="item in Industries" :key="item" :value="item">{{ item }}</option>
          </select>
        </div>
      </div>

      <div v-if="visible.length" class="data-table-wrap">
        <table class="table table-hover align-middle data-table">
          <thead>
            <tr>
              <th scope="col">Mentor</th>
              <th scope="col" class="d-none d-md-table-cell">Current role</th>
              <th scope="col" class="d-none d-lg-table-cell">Experience</th>
              <th scope="col" class="d-none d-sm-table-cell">Active mentees</th>
              <th scope="col" class="d-none d-xl-table-cell">Topics</th>
              <th scope="col" class="d-none d-md-table-cell">Status</th>
              <th scope="col"><span class="visually-hidden">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="mentor in visible" :key="mentor.id" @click="detailsFor = mentor.id">
              <td>
                <div class="d-flex align-items-center gap-2">
                  <UserAvatar :user="mentor" :size="34" />
                  <div style="min-width: 0">
                    <div class="fw-semibold">{{ mentor.full_name }}</div>
                    <div class="small text-secondary text-break d-md-none">{{ mentor.profile.current_role }}</div>
                  </div>
                </div>
              </td>
              <td class="d-none d-md-table-cell">{{ mentor.profile.current_role }}</td>
              <td class="d-none d-lg-table-cell text-nowrap">{{ mentor.profile.years_experience }} yrs</td>
              <td class="d-none d-sm-table-cell">{{ activeCount(mentor) }}</td>
              <td class="d-none d-xl-table-cell text-secondary">{{ mentor.profile.tags.slice(0, 3).join(', ') }}</td>
              <td class="d-none d-md-table-cell"><StatusPill :status="mentor.status" /></td>
              <td class="text-end">
                <button type="button" class="btn btn-neutral btn-sm" :aria-label="`View ${mentor.full_name}`" @click.stop="detailsFor = mentor.id">View</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="!visible.length" class="text-secondary mt-3">No mentors match your search.</p>
      <p v-else class="small text-secondary mt-2 mb-0">Click a row to view mentor details, feedback and mentorships.</p>
      <PaginationBar v-model="page" :pages="pages" />
    </template>

    <template v-else>
      <div v-if="store.pendingMentors.length" class="data-table-wrap">
        <table class="table table-hover align-middle data-table">
          <thead>
            <tr>
              <th scope="col">Applicant</th>
              <th scope="col" class="d-none d-sm-table-cell">Industry</th>
              <th scope="col" class="d-none d-md-table-cell">Experience</th>
              <th scope="col" class="d-none d-lg-table-cell">Proof</th>
              <th scope="col" class="d-none d-md-table-cell">Applied</th>
              <th scope="col"><span class="visually-hidden">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="mentor in store.pendingMentors" :key="mentor.id" @click="detailsFor = mentor.id">
              <td>
                <div class="d-flex align-items-center gap-2">
                  <UserAvatar :user="mentor" :size="34" />
                  <div style="min-width: 0">
                    <div class="fw-semibold">{{ mentor.full_name }}</div>
                    <div class="small text-secondary d-md-none">{{ mentor.profile.years_experience }} yrs &middot; {{ timeAgo(mentor.created_at) }}</div>
                  </div>
                </div>
              </td>
              <td class="d-none d-sm-table-cell">{{ mentor.profile.industry }}</td>
              <td class="d-none d-md-table-cell text-nowrap">{{ mentor.profile.years_experience }} yrs</td>
              <td class="d-none d-lg-table-cell">{{ proofSummary(mentor) }}</td>
              <td class="d-none d-md-table-cell text-nowrap">{{ timeAgo(mentor.created_at) }}</td>
              <td class="text-end">
                <button type="button" class="btn btn-neutral btn-sm" :aria-label="`Review ${mentor.full_name}`" @click.stop="detailsFor = mentor.id">Review</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="!store.pendingMentors.length" class="text-secondary">All caught up. No applications are waiting.</p>
      <p v-else class="small text-secondary mt-2 mb-0">Click a row to open the application, then accept or reject it. Reject opens the feedback modal.</p>
    </template>

    <AdminUserModal v-if="detailsFor" :user-id="detailsFor" @close="detailsFor = null" />
  </div>
</template>
