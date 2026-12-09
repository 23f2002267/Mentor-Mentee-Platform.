<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import EndMentorshipModal from '@/components/EndMentorshipModal.vue'
import StatusPill from '@/components/StatusPill.vue'
import UnderReviewPanel from '@/components/UnderReviewPanel.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import AskAdminModal from '@/components/mentee/AskAdminModal.vue'
import MentorDetailsModal from '@/components/mentee/MentorDetailsModal.vue'
import SessionFeedbackModal from '@/components/mentee/SessionFeedbackModal.vue'
import { usePlatformStore } from '@/stores/platform'
import { dateTime, duration, firstName, shortDate, timeAgo } from '@/utils/format'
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
// The backend accepts feedback once the session's time has passed.
const awaitingFeedback = computed(() => history.value.filter((s) => !s.feedback && new Date(s.scheduled_at) <= new Date()))
const mentorNotes = computed(() => history.value.filter((s) => s.mentor_log))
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
    to: '/mentee/sessions?tab=history',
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

async function submitEnd({ reason, feedback }) {
  const request = await store.requestEnd(mentorship.value.id, me.value.id, reason, feedback)
  if (!request) return
  showEnd.value = false
  router.push(`/mentee/end-mentorship/${request.id}`)
}
</script>

<template>
  <UnderReviewPanel v-if="!verified" />

  <div v-else class="dash-page">
    <!-- Welcome -->
    <section class="dash-hero maroon-dots">
      <div class="flex-grow-1" style="min-width: 0">
        <h1 class="h3 text-white mb-1">Welcome, {{ firstName(me.full_name) }}</h1>
        <p class="mb-2">{{ levelLabel(me) }} &middot; Roll {{ me.profile.roll_number }}</p>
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
      class="notice py-2 d-block text-decoration-none"
      :class="endRequest.initiated_by === me.id ? 'notice-warning' : 'notice-danger'"
    >
      <template v-if="endRequest.initiated_by === me.id">Your request to end this mentorship is waiting for {{ firstName(mentor.full_name) }}. View request</template>
      <template v-else><strong>{{ mentor.full_name }} wants to end your mentorship.</strong> Please respond.</template>
    </RouterLink>
    <div v-if="!me.profile.interests.length" class="notice notice-info py-2">
      Add your interests to your <RouterLink to="/mentee/profile">profile</RouterLink> to get better mentor recommendations.
    </div>

    <!-- At a glance -->
    <div class="dash-stats">
      <RouterLink v-for="stat in stats" :key="stat.label" :to="stat.to" class="stat-tile" :class="{ 'alert-tone': stat.alert }">
        <i class="bi float-end" :class="stat.icon" aria-hidden="true"></i>
        <strong>{{ stat.value }}</strong>{{ stat.label }}
      </RouterLink>
    </div>

    <!-- Matched with a mentor -->
    <div v-if="mentorship" class="dash-fill matched-grid">
      <section class="table-card matched-mentor">
        <div class="table-card-head align-items-center">
          <h2 class="section-title">Mentorship status</h2>
          <StatusPill status="ACTIVE" />
        </div>
        <div class="table-card-body">
          <div class="d-flex align-items-center gap-3 mb-2">
            <UserAvatar :user="mentor" :size="52" />
            <div class="flex-grow-1" style="min-width: 0">
              <div class="fw-bold fs-6">{{ mentor.full_name }}</div>
              <div class="small text-secondary">{{ mentor.profile.current_role }}</div>
              <div class="small text-secondary">Alma mater: IITM BS, {{ mentor.profile.graduation_year }} &middot; {{ mentor.profile.years_experience }} yrs experience</div>
            </div>
          </div>
          <p v-if="mentor.profile.about" class="small mb-2">{{ mentor.profile.about }}</p>
          <div class="d-flex flex-wrap gap-2 mb-2">
            <span v-for="domain in mentor.profile.domains.slice(0, 4)" :key="domain" class="chip">{{ domain }}</span>
          </div>
          <div class="contact-box">
            <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
              <span class="fw-bold">Contact details</span>
              <span class="small fw-semibold text-success">
                <i class="bi bi-unlock-fill" aria-hidden="true"></i> Unlocked upon mutual match confirmation
              </span>
            </div>
            <dl class="fact-grid mb-0">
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
            </dl>
          </div>
        </div>
        <div class="table-card-foot">
          <RouterLink class="btn btn-primary btn-sm" :to="{ path: '/mentee/chat', query: { with: mentorship.id } }">
            <i class="bi bi-chat-dots" aria-hidden="true"></i> Message
            <span v-if="store.unreadCount(mentorship.id, me.id)" class="badge rounded-pill bg-white text-primary ms-1">{{ store.unreadCount(mentorship.id, me.id) }}</span>
          </RouterLink>
          <RouterLink class="btn btn-soft-info btn-sm" to="/mentee/sessions?tab=history">Session log : {{ sessionCount }}</RouterLink>
          <button v-if="!endRequest" type="button" class="btn btn-outline-primary btn-sm ms-sm-auto" @click="showEnd = true">End Mentorship</button>
        </div>
      </section>

      <section class="table-card matched-upcoming">
        <div class="table-card-head">
          <h2 class="section-title">Upcoming Sessions ({{ upcoming.length }})</h2>
          <RouterLink to="/mentee/sessions" class="small text-nowrap">View all</RouterLink>
        </div>
        <div v-if="upcoming.length" class="data-table-wrap">
          <table class="table table-sm table-hover align-middle data-table">
            <thead>
              <tr>
                <th scope="col">Session</th>
                <th scope="col"><span class="visually-hidden">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(session, index) in upcoming" :key="session.id">
                <td>
                  <div class="d-flex flex-wrap align-items-center gap-1">
                    <span class="fw-semibold">{{ session.topic }}</span>
                    <span v-if="index === 0" class="status-pill pill-brand table-pill">Next</span>
                  </div>
                  <div class="small text-secondary">{{ dateTime(session.scheduled_at) }} &middot; {{ duration(session.duration_mins) }}</div>
                </td>
                <td class="text-end">
                  <a class="btn btn-soft-info btn-sm" :href="session.meeting_link" target="_blank" rel="noopener noreferrer">Join</a>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="table-card-empty">Nothing scheduled yet. Your mentor will set up the next session.</p>
      </section>

      <section class="table-card matched-feedback has-chat-button">
        <div class="table-card-head">
          <h2 class="section-title">How did it go? ({{ awaitingFeedback.length }})</h2>
        </div>
        <div v-if="awaitingFeedback.length" class="data-table-wrap">
          <table class="table table-sm table-hover align-middle data-table">
            <thead>
              <tr>
                <th scope="col">Session</th>
                <th scope="col"><span class="visually-hidden">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="session in awaitingFeedback" :key="session.id">
                <td>
                  <div class="fw-semibold">{{ session.topic }}</div>
                  <div class="small text-secondary">{{ shortDate(session.scheduled_at) }} &middot; {{ duration(session.duration_mins) }}</div>
                </td>
                <td class="text-end">
                  <button type="button" class="btn btn-soft-warning btn-sm text-nowrap" @click="feedbackFor = session">Give feedback</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="table-card-empty">You're all caught up.</p>
      </section>

      <section class="table-card matched-notes has-chat-button">
        <div class="table-card-head">
          <h2 class="section-title">Notes from your mentor ({{ mentorNotes.length }})</h2>
        </div>
        <div v-if="mentorNotes.length" class="data-table-wrap">
          <table class="table table-sm align-middle data-table static-rows">
            <thead>
              <tr>
                <th scope="col">Note</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="session in mentorNotes" :key="session.id">
                <td>
                  <div>"{{ session.mentor_log.notes }}"</div>
                  <div class="small text-secondary">{{ session.topic }} &middot; {{ shortDate(session.scheduled_at) }}</div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="table-card-empty">Your mentor's notes will appear here after a session.</p>
      </section>
    </div>

    <!-- Still looking for a mentor -->
    <div v-else class="dash-fill looking-grid">
      <section class="table-card">
        <div class="table-card-head">
          <h2 class="section-title">
            Recommended for you ({{ recommendations.length }})
            <span class="fw-normal small text-secondary d-block d-sm-inline">Shows all the available mentors</span>
          </h2>
          <RouterLink to="/mentee/mentor" class="small text-nowrap">View all</RouterLink>
        </div>
        <div v-if="recommendations.length" class="data-table-wrap">
          <table class="table table-sm table-hover align-middle data-table">
            <thead>
              <tr>
                <th scope="col">Mentor</th>
                <th scope="col"><span class="visually-hidden">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="{ mentor: item, percent } in recommendations" :key="item.id" @click="detailsFor = item">
                <td>
                  <div class="d-flex align-items-center gap-2">
                    <UserAvatar :user="item" :size="36" />
                    <div style="min-width: 0">
                      <div class="d-flex flex-wrap align-items-center gap-1">
                        <span class="fw-semibold">{{ item.full_name }}</span>
                        <span class="status-pill pill-success table-pill">{{ percent }}% match</span>
                      </div>
                      <div class="small text-secondary">{{ item.profile.current_role }} &middot; {{ item.profile.years_experience }} yrs</div>
                      <div class="small text-secondary">{{ item.profile.tags.join(', ') }}</div>
                    </div>
                  </div>
                </td>
                <td class="text-end">
                  <button type="button" class="btn btn-neutral btn-sm text-nowrap" @click.stop="detailsFor = item">View details</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-else class="table-card-empty">No mentors are available right now. Ask an admin to find one for you.</p>
      </section>

      <div class="looking-side">
        <section class="panel flex-shrink-0">
          <h2 class="section-title mb-1">Can't find the right mentor?</h2>
          <p class="small mb-2">An administrator can look for someone and pair you manually.</p>
          <button type="button" class="btn btn-primary btn-sm w-100" :disabled="openRequests.length > 0 || !!stalled" @click="showAskAdmin = true">
            Ask Admin for Mentor
          </button>
          <div v-if="stalled" class="small text-secondary mt-2">Your request is with the admin team.</div>
          <div v-else class="small fst-italic text-secondary mt-2"><strong>Note:</strong> Only when active request is 0.</div>
        </section>

        <section v-if="awaitingFeedback.length" class="table-card side-fill">
          <div class="table-card-head">
            <h2 class="section-title">How did it go? ({{ awaitingFeedback.length }})</h2>
          </div>
          <div class="data-table-wrap">
            <table class="table table-sm table-hover align-middle data-table">
              <thead>
                <tr>
                  <th scope="col">Session</th>
                  <th scope="col"><span class="visually-hidden">Actions</span></th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="session in awaitingFeedback" :key="session.id">
                  <td>
                    <div class="fw-semibold">{{ session.topic }}</div>
                    <div class="small text-secondary">{{ store.sessionMentor(session).full_name }} &middot; {{ shortDate(session.scheduled_at) }}</div>
                  </td>
                  <td class="text-end">
                    <button type="button" class="btn btn-soft-warning btn-sm text-nowrap" @click="feedbackFor = session">Give feedback</button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section class="table-card side-fill has-chat-button">
          <div class="table-card-head">
            <h2 class="section-title">Your requests ({{ openRequests.length }})</h2>
            <RouterLink to="/mentee/mentor" class="small text-nowrap">Manage</RouterLink>
          </div>
          <div v-if="openRequests.length" class="data-table-wrap">
            <table class="table table-sm align-middle data-table static-rows">
              <thead>
                <tr>
                  <th scope="col">Mentor</th>
                  <th scope="col">Sent</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="request in openRequests" :key="request.id">
                  <td class="fw-semibold">{{ store.userById(request.mentor_id).full_name }}</td>
                  <td class="text-nowrap text-secondary">{{ timeAgo(request.requested_at) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <p v-else class="table-card-empty">You haven't sent any requests yet. Open a mentor's details to send one.</p>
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
.contact-box { padding: 0.65rem 0.85rem; border-radius: 0.5rem; background: var(--surface-muted); }
.matched-grid, .looking-grid { display: grid; grid-template-columns: minmax(0, 1fr); gap: 0.75rem; }
.looking-side { display: flex; flex-direction: column; gap: 0.75rem; min-width: 0; min-height: 0; }

/* Tablets: the mentor on top, then two cards per row. */
@media (min-width: 768px) {
  .matched-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .matched-mentor, .matched-upcoming { grid-column: 1 / -1; }
  .looking-grid { grid-template-columns: minmax(0, 7fr) minmax(0, 5fr); }
}

/* Desktop: the mentor on the left for the full height, with three cards beside it. */
@media (min-width: 992px) {
  .matched-grid { grid-template-columns: repeat(12, minmax(0, 1fr)); }
  .matched-grid > * { grid-column: span 3; }
  .matched-grid > .matched-mentor { grid-column: span 6; grid-row: span 2; }
  .matched-grid > .matched-upcoming { grid-column: span 6; }
}

@media (min-width: 768px) and (min-height: 620px) {
  .matched-grid { grid-template-rows: minmax(0, 2fr) minmax(0, 1fr) minmax(0, 1fr); }
  .side-fill { flex: 1 1 0; }
}
@media (min-width: 992px) and (min-height: 620px) {
  .matched-grid { grid-template-rows: repeat(2, minmax(0, 1fr)); }
}
/* Tall screens: an even 2 x 2, with the mentor card only as tall as its content. */
@media (min-width: 992px) and (min-height: 900px) {
  .matched-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); grid-template-rows: auto minmax(0, 1fr); }
  .matched-grid > .matched-mentor { grid-column: 1; grid-row: 1; }
  .matched-grid > .matched-upcoming { grid-column: 2; grid-row: 1; }
  .matched-grid > .matched-notes { grid-column: 1; grid-row: 2; }
  .matched-grid > .matched-feedback { grid-column: 2; grid-row: 2; }
}
</style>
