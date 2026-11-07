<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StatusPill from '@/components/StatusPill.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import AdminUserModal from '@/components/admin/AdminUserModal.vue'
import PaginationBar from '@/components/admin/PaginationBar.vue'
import { AcademicLevel } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'
import { timeAgo } from '@/utils/format'
import { levelLabel } from '@/utils/profile'

const PAGE_SIZE = 8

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
  return mentorship ? store.userById(mentorship.mentor_id).full_name : 'No mentor yet'
}
const sessionCount = (mentee) => store.sessionsForMentee(mentee.id).filter((s) => s.status === 'COMPLETED').length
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
        <div class="col-md-8 col-lg-9">
          <input v-model="search" type="search" class="form-control" aria-label="Search mentees" placeholder="Search by name, email or level" />
        </div>
        <div class="col-md-4 col-lg-3">
          <select v-model="level" class="form-select" aria-label="Filter by level">
            <option value="">All levels</option>
            <option v-for="(label, key) in AcademicLevel" :key="key" :value="key">{{ label }}</option>
          </select>
        </div>
      </div>

      <div v-if="visible.length" class="data-table-wrap">
        <table class="table table-hover align-middle data-table">
          <thead>
            <tr>
              <th scope="col">Mentee</th>
              <th scope="col" class="d-none d-xl-table-cell">Email</th>
              <th scope="col" class="d-none d-lg-table-cell">Level</th>
              <th scope="col" class="d-none d-sm-table-cell">Mentor</th>
              <th scope="col" class="d-none d-md-table-cell">Sessions</th>
              <th scope="col" class="d-none d-md-table-cell">Status</th>
              <th scope="col"><span class="visually-hidden">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="mentee in visible" :key="mentee.id" @click="detailsFor = mentee.id">
              <td>
                <div class="d-flex align-items-center gap-2">
                  <UserAvatar :user="mentee" :size="34" />
                  <div style="min-width: 0">
                    <div class="fw-semibold">{{ mentee.full_name }}</div>
                    <div class="small text-secondary d-sm-none">{{ mentorName(mentee) }}</div>
                    <div class="small text-secondary d-none d-sm-block d-lg-none">{{ levelLabel(mentee) }}</div>
                  </div>
                </div>
              </td>
              <td class="d-none d-xl-table-cell text-secondary">{{ mentee.email }}</td>
              <td class="d-none d-lg-table-cell">{{ levelLabel(mentee) }}</td>
              <td class="d-none d-sm-table-cell">{{ mentorName(mentee) }}</td>
              <td class="d-none d-md-table-cell">{{ sessionCount(mentee) }}</td>
              <td class="d-none d-md-table-cell"><StatusPill :status="mentee.status" /></td>
              <td class="text-end">
                <button type="button" class="btn btn-neutral btn-sm" :aria-label="`View ${mentee.full_name}`" @click.stop="detailsFor = mentee.id">View</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="!visible.length" class="text-secondary mt-3">No mentees match your search.</p>
      <p v-else class="small text-secondary mt-2 mb-0">Click a row to view mentee details, feedback and mentorships.</p>
      <PaginationBar v-model="page" :pages="pages" />
    </template>

    <template v-else>
      <div v-if="store.pendingMentees.length" class="data-table-wrap">
        <table class="table table-hover align-middle data-table">
          <thead>
            <tr>
              <th scope="col">Student</th>
              <th scope="col" class="d-none d-lg-table-cell">Email</th>
              <th scope="col" class="d-none d-sm-table-cell">Level</th>
              <th scope="col" class="d-none d-md-table-cell">Registered</th>
              <th scope="col"><span class="visually-hidden">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="mentee in store.pendingMentees" :key="mentee.id" @click="detailsFor = mentee.id">
              <td>
                <div class="d-flex align-items-center gap-2">
                  <UserAvatar :user="mentee" :size="34" />
                  <div style="min-width: 0">
                    <div class="fw-semibold">{{ mentee.full_name }}</div>
                    <div class="small text-secondary d-md-none">Registered {{ timeAgo(mentee.created_at) }}</div>
                  </div>
                </div>
              </td>
              <td class="d-none d-lg-table-cell text-secondary">{{ mentee.email }}</td>
              <td class="d-none d-sm-table-cell">{{ levelLabel(mentee) }}</td>
              <td class="d-none d-md-table-cell text-nowrap">{{ timeAgo(mentee.created_at) }}</td>
              <td class="text-end">
                <button type="button" class="btn btn-neutral btn-sm" :aria-label="`Review ${mentee.full_name}`" @click.stop="detailsFor = mentee.id">Review</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-if="!store.pendingMentees.length" class="text-secondary">All caught up. No registrations are waiting.</p>
      <p v-else class="small text-secondary mt-2 mb-0">Click a row for full registration details. Reject opens the feedback modal.</p>
    </template>

    <AdminUserModal v-if="detailsFor" :user-id="detailsFor" @close="detailsFor = null" />
  </div>
</template>
