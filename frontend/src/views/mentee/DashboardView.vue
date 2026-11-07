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
import SessionFeedbackModal from '@/components/mentee/SessionFeedbackModal.vue'
import { usePlatformStore } from '@/stores/platform'
import { dateTime, firstName, shortDate, timeAgo } from '@/utils/format'
import { levelLabel, needsSummary } from '@/utils/profile'

const store = usePlatformStore()
const router = useRouter()

const me = computed(() => store.currentUser)
const verified = computed(() => me.value.status === 'VERIFIED')

const mentorship = computed(() => store.activeMentorshipForMentee(me.value.id))
const mentor = computed(() => store.userById(mentorship.value?.mentor_id))
const endRequest = computed(() => (mentorship.value ? store.pendingEndRequest(mentorship.value.id) : null))

const sessions = computed(() => store.sessionsForMentee(me.value.id))
const upcoming = computed(() => store.upcomingOf(sessions.value))
const history = computed(() => store.historyOf(sessions.value))
const awaitingFeedback = computed(() => history.value.filter((s) => !s.feedback))
const latestNote = computed(() => history.value.find((s) => s.mentor_log))
const sessionCount = computed(() => {
  if (!mentorship.value) return 0
  return history.value.filter((s) => s.mentorship_id === mentorship.value.id).length
})
const unreadMessages = computed(() => store.totalUnread(me.value.id))

const recommendations = computed(() => store.recommendedMentors(me.value))
const openRequests = computed(() => store.openRequestsForMentee(me.value.id))
const stalled = computed(() => store.openStalledForMentee(me.value.id))

const statusHeadline = computed(() => {
  if (stalled.value) return 'With the admin team'
  const count = openRequests.value.length
  if (count) return `${count} ${count === 1 ? 'request' : 'requests'} sent`
  return 'Not matched yet'
})
const statusDetail = computed(() => {
  if (stalled.value) return 'An admin will pair you manually'
  if (openRequests.value.length) return 'Waiting for a mentor to reply'
  return 'Choose a mentor to get started'
})

const stats = computed(() => {
  const feedback = {
    label: 'Feedback to give',
    value: awaitingFeedback.value.length,
    icon: 'bi-pencil-square',
    to: '/mentee/sessions',
    alert: awaitingFeedback.value.length > 0,
  }
  if (mentorship.value) {
    return [
      { label: 'Sessions completed', value: sessionCount.value, icon: 'bi-check2-circle', to: '/mentee/sessions' },
      { label: 'Upcoming sessions', value: upcoming.value.length, icon: 'bi-calendar-event', to: '/mentee/sessions' },
      feedback,
      { label: 'Unread messages', value: unreadMessages.value, icon: 'bi-chat-dots', to: '/mentee/chat', alert: unreadMessages.value > 0 },
    ]
  }
  return [
    { label: 'Mentors available', value: recommendations.value.length, icon: 'bi-people', to: '/mentee/mentor' },
    { label: 'Active requests', value: openRequests.value.length, icon: 'bi-send', to: '/mentee/mentor' },
    { label: 'Past sessions', value: history.value.length, icon: 'bi-clock-history', to: '/mentee/sessions' },
    feedback,
  ]
})

const detailsFor = ref(null)
const feedbackFor = ref(null)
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
    <!-- Welcome -->
    <section class="dash-hero maroon-dots mb-3">
      <div class="flex-grow-1" style="min-width: 0">
        <h1 class="h3 text-white mb-1">Welcome, {{ firstName(me.full_name) }}</h1>
        <p class="mb-3">{{ levelLabel(me) }} &middot; Roll {{ me.profile.roll_number }}</p>
        <div class="d-flex flex-wrap gap-2">
          <span v-for="need in needsSummary(me)" :key="need" class="hero-chip">{{ need }}</span>
        </div>
      </div>
      <div class="hero-card">
        <div class="small fw-semibold">{{ mentorship ? 'Your mentor' : 'Mentor status' }}</div>
        <template v-if="mentorship">
          <div class="d-flex align-items-center gap-2 mt-1">
            <UserAvatar :user="mentor" :size="36" />
            <div class="fw-bold lh-sm">{{ mentor.full_name }}</div>
          </div>
          <div class="small text-secondary mt-1">{{ mentor.profile.current_role }}</div>
        </template>
        <template v-else>
          <div class="fs-5 fw-bold lh-sm mt-1">{{ statusHeadline }}</div>
          <div class="small text-secondary mt-1">{{ statusDetail }}</div>
        </template>
      </div>
    </section>

    <!-- Things that need a response -->
    <RouterLink
      v-if="endRequest"
      :to="`/mentee/end-mentorship/${endRequest.id}`"
      class="notice d-block mb-3 text-decoration-none"
      :class="endRequest.initiated_by === me.id ? 'notice-warning' : 'notice-danger'"
    >
      <template v-if="endRequest.initiated_by === me.id">Your request to end this mentorship is waiting for {{ firstName(mentor.full_name) }}. View request</template>
      <template v-else><strong>{{ mentor.full_name }} wants to end your mentorship.</strong> Please respond.</template>
    </RouterLink>
    <div v-if="!me.profile.interests.length" class="notice notice-info mb-3">
      Add your interests to your <RouterLink to="/mentee/profile">profile</RouterLink> to get better mentor recommendations.
    </div>

    <!-- At a glance -->
    <div class="row row-cols-2 row-cols-lg-4 g-2 mb-4">
      <div v-for="stat in stats" :key="stat.label" class="col">
        <RouterLink :to="stat.to" class="stat-tile" :class="{ 'alert-tone': stat.alert }">
          <i class="bi float-end" :class="stat.icon" aria-hidden="true"></i>
          <strong>{{ stat.value }}</strong>{{ stat.label }}
        </RouterLink>
      </div>
    </div>

    <div class="row g-4">
      <div class="col-lg-7">
        <!-- Matched with a mentor -->
        <section v-if="mentorship">
          <div class="d-flex justify-content-between align-items-center mb-2">
            <h2 class="section-title">Mentorship status</h2>
            <StatusPill status="ACTIVE" />
          </div>
          <article class="panel panel-white mentor-card">
            <div class="d-flex align-items-center gap-3 mb-3">
              <UserAvatar :user="mentor" :size="60" />
              <div class="flex-grow-1" style="min-width: 0">
                <div class="fw-bold fs-6">{{ mentor.full_name }}</div>
                <div class="small text-secondary">{{ mentor.profile.current_role }}</div>
                <div class="small text-secondary">Alma mater: IITM BS, {{ mentor.profile.graduation_year }} &middot; {{ mentor.profile.years_experience }} yrs experience</div>
              </div>
            </div>
            <p v-if="mentor.profile.about" class="small mb-3">{{ mentor.profile.about }}</p>
            <div class="d-flex flex-wrap gap-2 mb-3">
              <span v-for="domain in mentor.profile.domains.slice(0, 4)" :key="domain" class="chip">{{ domain }}</span>
            </div>

            <div class="contact-box mb-3">
              <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                <span class="fw-bold">Contact details</span>
                <span class="small fw-semibold text-success">
                  <i class="bi bi-unlock-fill" aria-hidden="true"></i> Unlocked upon mutual match confirmation
                </span>
              </div>
              <div class="fact-grid mb-0">
                <div>
                  <dt>Email</dt>
                  <dd class="text-break"><a :href="`mailto:${mentor.email}`">{{ mentor.email }}</a></dd>
                </div>
                <div>
                  <dt>LinkedIn</dt>
                  <dd class="text-break">{{ mentor.profile.profile_url }}</dd>
                </div>
                <div>
                  <dt>Availability</dt>
                  <dd>{{ mentor.profile.availability }}</dd>
                </div>
              </div>
            </div>

            <div class="d-flex flex-wrap gap-2">
              <RouterLink class="btn btn-primary btn-sm" :to="{ path: '/mentee/chat', query: { with: mentorship.id } }">
                <i class="bi bi-chat-dots" aria-hidden="true"></i> Message
                <span v-if="store.unreadCount(mentorship.id, me.id)" class="badge rounded-pill bg-white text-primary ms-1">{{ store.unreadCount(mentorship.id, me.id) }}</span>
              </RouterLink>
              <RouterLink class="btn btn-soft-info btn-sm" to="/mentee/sessions">Session log : {{ sessionCount }}</RouterLink>
              <button v-if="!endRequest" type="button" class="btn btn-outline-primary btn-sm ms-sm-auto" @click="showEnd = true">End Mentorship</button>
            </div>
          </article>
        </section>

        <!-- Still looking for a mentor -->
        <section v-else>
          <div class="d-flex justify-content-between align-items-baseline mb-2">
            <h2 class="section-title">
              Recommended for you ({{ recommendations.length }})
              <span class="fw-normal small text-secondary d-block d-sm-inline">Shows all the available mentors</span>
            </h2>
            <RouterLink to="/mentee/mentor" class="small text-nowrap">View all</RouterLink>
          </div>
          <div class="d-grid gap-2">
            <article v-for="{ mentor: item, percent } in recommendations.slice(0, 4)" :key="item.id" class="list-row flex-nowrap">
              <UserAvatar :user="item" :size="44" />
              <div class="flex-grow-1" style="min-width: 0">
                <div class="d-flex flex-wrap align-items-center gap-2">
                  <strong>{{ item.full_name }}</strong>
                  <span class="status-pill pill-success">{{ percent }}% match</span>
                </div>
                <div class="small text-secondary">{{ item.profile.current_role }} &middot; {{ item.profile.years_experience }} yrs</div>
                <div class="small text-secondary">{{ item.profile.tags.join(', ') }}</div>
              </div>
              <button type="button" class="btn btn-neutral btn-sm text-nowrap" @click="detailsFor = item">View details</button>
            </article>
            <p v-if="!recommendations.length" class="panel text-secondary mb-0">No mentors are available right now. Ask an admin to find one for you.</p>
          </div>
        </section>
      </div>

      <div class="col-lg-5 d-flex flex-column gap-4">
        <!-- Requests and admin help -->
        <section v-if="!mentorship">
          <h2 class="section-title mb-2">Your requests</h2>
          <div class="panel panel-white">
            <div v-for="request in openRequests" :key="request.id" class="d-flex justify-content-between gap-2 small mb-2">
              <strong>{{ store.userById(request.mentor_id).full_name }}</strong>
              <span class="text-secondary text-nowrap">Sent {{ timeAgo(request.requested_at) }}</span>
            </div>
            <p v-if="!openRequests.length" class="small text-secondary">You haven't sent any requests yet. Open a mentor's details to send one.</p>
            <RouterLink to="/mentee/mentor" class="btn btn-soft-success btn-sm fw-normal w-100">Active Requests : {{ openRequests.length }}</RouterLink>
          </div>
        </section>

        <section v-if="!mentorship">
          <h2 class="section-title mb-2">Can't find the right mentor?</h2>
          <div class="panel">
            <p class="small mb-2">An administrator can look for someone and pair you manually.</p>
            <button type="button" class="btn btn-primary btn-sm w-100" :disabled="openRequests.length > 0 || !!stalled" @click="showAskAdmin = true">
              Ask Admin for Mentor
            </button>
            <div v-if="stalled" class="small text-secondary mt-2">Your request is with the admin team.</div>
            <div v-else class="small fst-italic text-secondary mt-2"><strong>Note:</strong> Only when active request is 0.</div>
          </div>
        </section>

        <!-- Upcoming sessions -->
        <section v-if="mentorship">
          <div class="d-flex justify-content-between align-items-baseline mb-2">
            <h2 class="section-title">Upcoming Sessions</h2>
            <RouterLink to="/mentee/sessions" class="small">View all</RouterLink>
          </div>
          <div class="d-grid gap-2">
            <SessionBanner v-if="upcoming[0]" :session="upcoming[0]" :counterpart="mentor" to="/mentee/sessions" />
            <div v-for="session in upcoming.slice(1, 3)" :key="session.id" class="list-row">
              <div>
                <strong>{{ session.topic }}</strong>
                <div class="small text-secondary">{{ dateTime(session.scheduled_at) }}</div>
              </div>
              <a class="btn btn-soft-info btn-sm" :href="session.meeting_link" target="_blank" rel="noopener noreferrer">Join</a>
            </div>
            <p v-if="!upcoming.length" class="panel text-secondary mb-0">Nothing scheduled yet. Your mentor will set up the next session.</p>
          </div>
        </section>

        <!-- Feedback to give -->
        <section v-if="awaitingFeedback.length">
          <h2 class="section-title mb-2">How did it go?</h2>
          <div class="d-grid gap-2">
            <div v-for="session in awaitingFeedback.slice(0, 2)" :key="session.id" class="list-row muted">
              <div>
                <strong>{{ session.topic }}</strong>
                <div class="small text-secondary">{{ store.sessionMentor(session).full_name }} &middot; {{ shortDate(session.scheduled_at) }}</div>
              </div>
              <button type="button" class="btn btn-soft-warning btn-sm" @click="feedbackFor = session">Give feedback</button>
            </div>
          </div>
        </section>

        <!-- Latest guidance -->
        <section v-if="mentorship && latestNote">
          <h2 class="section-title mb-2">Latest note from your mentor</h2>
          <div class="panel panel-white">
            <p class="mb-1">"{{ latestNote.mentor_log.notes }}"</p>
            <div class="small text-secondary">{{ latestNote.topic }} &middot; {{ shortDate(latestNote.scheduled_at) }}</div>
          </div>
        </section>
      </div>
    </div>

    <MentorDetailsModal v-if="detailsFor" :mentor="detailsFor" @close="detailsFor = null" />
    <SessionFeedbackModal v-if="feedbackFor" :session="feedbackFor" @close="feedbackFor = null" />
    <AskAdminModal v-if="showAskAdmin" @close="showAskAdmin = false" />
    <EndMentorshipModal v-if="showEnd" @close="showEnd = false" @submit="submitEnd" />
  </div>
</template>

<style scoped>
.mentor-card { padding: 1.1rem; }
.contact-box { padding: 0.85rem; border-radius: 0.5rem; background: var(--surface-muted); }
</style>
