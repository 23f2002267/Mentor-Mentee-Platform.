<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StatusPill from '@/components/StatusPill.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import AdminUserModal from '@/components/admin/AdminUserModal.vue'
import { Industries } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'
import { timeAgo } from '@/utils/format'

const store = usePlatformStore()
const route = useRoute()
const router = useRouter()

const tab = computed(() => (route.query.tab === 'new' ? 'new' : 'active'))
const search = ref('')
const industry = ref('')
const detailsFor = ref(null)

const filtered = computed(() => {
  const term = search.value.trim().toLowerCase()
  return store.manageableMentors
    .filter((m) => !industry.value || m.profile.industry === industry.value)
    .filter((m) => !term || [m.full_name, m.profile.industry, m.profile.current_role, ...m.profile.tags].join(' ').toLowerCase().includes(term))
})

const proofSummary = (mentor) => mentor.profile.proofs.find((p) => /\.(pdf|jpe?g|png)$/i.test(p)) ?? 'LinkedIn'
// The backend adds each mentor's active mentee count to their row.
const activeCount = (mentor) => mentor.active_mentees ?? 0
</script>

<template>
  <div class="fit-page">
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
      <div class="row g-2">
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

      <div v-if="filtered.length" class="data-table-wrap">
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
            <tr v-for="mentor in filtered" :key="mentor.id" @click="detailsFor = mentor.id">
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
      <p v-if="!filtered.length" class="panel text-secondary mb-0">No mentors match your search.</p>
      <p v-else class="small text-secondary mb-0">Click a row to view mentor details, feedback and mentorships.</p>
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
      <p v-if="!store.pendingMentors.length" class="panel text-secondary mb-0">All caught up. No applications are waiting.</p>
      <p v-else class="small text-secondary mb-0">Click a row to open the application, then accept or reject it. Reject opens the feedback modal.</p>
    </template>

    <AdminUserModal v-if="detailsFor" :user-id="detailsFor" @close="detailsFor = null" />
  </div>
</template>
