<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import EndMentorshipModal from '@/components/EndMentorshipModal.vue'
import SessionBanner from '@/components/SessionBanner.vue'
import StatusPill from '@/components/StatusPill.vue'
import UnderReviewPanel from '@/components/UnderReviewPanel.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import AskAdminModal from '@/components/mentee/AskAdminModal.vue'
import MentorDetailsModal from '@/components/mentee/MentorDetailsModal.vue'
import { usePlatformStore } from '@/stores/platform'
import { firstName } from '@/utils/format'
import { levelLabel, needsSummary } from '@/utils/profile'

const store = usePlatformStore()
const router = useRouter()

const me = computed(() => store.currentUser)
const verified = computed(() => me.value.status === 'VERIFIED')

const mentorship = computed(() => store.activeMentorshipForMentee(me.value.id))
const mentor = computed(() => store.userById(mentorship.value?.mentor_id))
const endRequest = computed(() => (mentorship.value ? store.pendingEndRequest(mentorship.value.id) : null))
const sessions = computed(() => store.sessionsForMentee(me.value.id))
const nextSession = computed(() => store.upcomingOf(sessions.value)[0])
const sessionCount = computed(() => {
  if (!mentorship.value) return 0
  return sessions.value.filter((s) => s.mentorship_id === mentorship.value.id && s.status === 'COMPLETED').length
})

const recommendations = computed(() => store.recommendedMentors(me.value))
const openRequests = computed(() => store.openRequestsForMentee(me.value.id))
const stalled = computed(() => store.openStalledForMentee(me.value.id))

const contactOpen = ref(true)
const detailsFor = ref(null)
const showAskAdmin = ref(false)
const showEnd = ref(false)

function submitEnd({ reason, feedback }) {
  const request = store.requestEnd(mentorship.value.id, me.value.id, reason, feedback)
  showEnd.value = false
  router.push(`/mentee/end-mentorship/${request.id}`)
}
</script>

<template>
  <UnderReviewPanel v-if="!verified" />

  <div v-else>
    <section class="panel panel-brand p-4 mb-4">
      <h1 class="h4">Welcome, {{ firstName(me.full_name) }}</h1>
      <p class="mb-2">Current academic level: <strong>{{ levelLabel(me) }}</strong></p>
      <div class="d-flex flex-wrap gap-2">
        <span v-for="need in needsSummary(me)" :key="need" class="status-pill pill-brand fw-normal">{{ need }}</span>
      </div>
    </section>

    <!-- Matched with a mentor -->
    <template v-if="mentorship">
      <RouterLink v-if="endRequest" :to="`/mentee/end-mentorship/${endRequest.id}`" class="notice d-block mb-3 text-decoration-none" :class="endRequest.initiated_by === me.id ? 'notice-warning' : 'notice-danger'">
        <template v-if="endRequest.initiated_by === me.id">Your request to end this mentorship is waiting for {{ firstName(mentor.full_name) }}. View request</template>
        <template v-else><strong>{{ mentor.full_name }} wants to end your mentorship.</strong> Please respond.</template>
      </RouterLink>

      <div class="d-flex justify-content-between align-items-center mb-2">
        <h2 class="section-title">Mentorship status</h2>
        <StatusPill status="ACTIVE" />
      </div>
      <div class="row g-3 mb-4">
        <div class="col-lg-7">
          <div class="panel h-100 p-3">
            <div class="d-flex align-items-center gap-3 mb-3">
              <UserAvatar :user="mentor" :size="60" />
              <div>
                <div class="fw-bold">{{ mentor.full_name }}</div>
                <div class="small text-secondary">Alma mater: IITM BS, {{ mentor.profile.graduation_year }}</div>
                <div class="small text-secondary">Current role: {{ mentor.profile.current_role }}</div>
              </div>
            </div>
            <div class="d-flex flex-wrap gap-2 mb-3">
              <span v-for="domain in mentor.profile.domains.slice(0, 3)" :key="domain" class="chip">{{ domain }}</span>
            </div>
            <div class="d-flex flex-wrap gap-2">
              <RouterLink class="btn btn-soft-info" to="/mentee/sessions">Session log : {{ sessionCount }}</RouterLink>
              <RouterLink class="btn btn-neutral" :to="{ path: '/mentee/chat', query: { with: mentorship.id } }">
                <i class="bi bi-chat-dots" aria-hidden="true"></i> Message
                <span v-if="store.unreadCount(mentorship.id, me.id)" class="badge rounded-pill text-bg-primary ms-1">{{ store.unreadCount(mentorship.id, me.id) }}</span>
              </RouterLink>
              <button v-if="!endRequest" type="button" class="btn btn-primary" @click="showEnd = true">End Mentorship</button>
            </div>
          </div>
        </div>
        <div class="col-lg-5">
          <div class="panel panel-white h-100 p-3">
            <button type="button" class="btn btn-link p-0 w-100 d-flex justify-content-between align-items-center text-reset text-decoration-none fw-bold" :aria-expanded="contactOpen" @click="contactOpen = !contactOpen">
              Contact details
              <i class="bi" :class="contactOpen ? 'bi-chevron-up' : 'bi-chevron-down'" aria-hidden="true"></i>
            </button>
            <template v-if="contactOpen">
              <div class="notice-success small rounded p-2 my-2 fw-semibold">
                <i class="bi bi-unlock-fill" aria-hidden="true"></i> Unlocked upon mutual match confirmation
              </div>
              <div class="small">Email: <a :href="`mailto:${mentor.email}`">{{ mentor.email }}</a></div>
              <div class="small">LinkedIn: {{ mentor.profile.profile_url }}</div>
            </template>
          </div>
        </div>
      </div>

      <h2 class="section-title mb-2">Upcoming Session</h2>
      <SessionBanner v-if="nextSession" :session="nextSession" :counterpart="mentor" to="/mentee/sessions" />
      <p v-else class="text-secondary">Nothing scheduled yet. Your mentor will set up the next session.</p>
    </template>

    <!-- Still looking for a mentor -->
    <template v-else>
      <div class="d-flex justify-content-between align-items-baseline mb-2">
        <h2 class="section-title">
          Recommended for you ({{ recommendations.length }})
          <span class="fw-normal small text-secondary">Shows all the available mentors</span>
        </h2>
        <RouterLink to="/mentee/mentor" class="small">View all</RouterLink>
      </div>

      <div class="d-grid gap-2 mb-3">
        <div v-for="{ mentor: item } in recommendations.slice(0, 3)" :key="item.id" class="list-row">
          <div>
            <strong>{{ item.full_name }}</strong>
            <span class="dot-sep">{{ item.profile.current_role }}</span>
            <span class="dot-sep">{{ item.profile.years_experience }} yrs</span>
            <div class="small text-secondary">{{ item.profile.tags.join(', ') }}</div>
          </div>
          <button type="button" class="btn btn-neutral btn-sm" @click="detailsFor = item">View details</button>
        </div>
        <p v-if="!recommendations.length" class="text-secondary mb-0">No mentors are available right now. Ask an admin to find one for you.</p>
      </div>

      <div class="d-flex flex-wrap justify-content-between align-items-start gap-3">
        <div>
          <button type="button" class="btn btn-primary btn-lg" :disabled="openRequests.length > 0 || !!stalled" @click="showAskAdmin = true">
            Ask Admin for Mentor
          </button>
          <div v-if="stalled" class="small text-secondary mt-1">Your request is with the admin team.</div>
          <div v-else class="small fst-italic text-secondary mt-1"><strong>Note:</strong> Only when active request is 0.</div>
        </div>
        <RouterLink to="/mentee/mentor" class="btn btn-soft-success btn-lg fw-normal">Active Requests : {{ openRequests.length }}</RouterLink>
      </div>
    </template>

    <MentorDetailsModal v-if="detailsFor" :mentor="detailsFor" @close="detailsFor = null" />
    <AskAdminModal v-if="showAskAdmin" @close="showAskAdmin = false" />
    <EndMentorshipModal v-if="showEnd" @close="showEnd = false" @submit="submitEnd" />
  </div>
</template>
