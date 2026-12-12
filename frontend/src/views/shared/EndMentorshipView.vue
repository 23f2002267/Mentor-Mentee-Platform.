<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import { EndReason } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'
import { firstName, shortDate, timeRemaining } from '@/utils/format'

const store = usePlatformStore()
const route = useRoute()

const feedback = ref('')
const attempted = ref(false)
const busy = ref(false)

const user = computed(() => store.currentUser)
const request = computed(() => store.endRequestById(route.params.id))
const mentorship = computed(() => (request.value ? store.mentorshipById(request.value.mentorship_id) : null))
// The backend only lists end requests on the user's own mentorships.
const isParticipant = computed(() => Boolean(request.value))
const mentee = computed(() => store.userById(mentorship.value?.mentee_id))
const mentor = computed(() => store.userById(mentorship.value?.mentor_id))
const isInitiator = computed(() => request.value?.initiated_by === user.value.id)
const initiator = computed(() => store.userById(request.value?.initiated_by))
const unknown = { full_name: 'the other person' }
const otherPerson = computed(() => (user.value.role === 'MENTOR' ? mentee.value : mentor.value) ?? unknown)
const reasonLabel = computed(() => EndReason[request.value?.reason])
const typeLabel = computed(() => (request.value?.reason === 'GOALS_COMPLETED' ? 'Complete' : 'Abort'))
const home = computed(() => store.homeRoute())

const outcome = computed(() => ({
  CONFIRMED: ['notice-success', 'This mentorship has ended.'],
  WITHDRAWN: ['notice-info', 'The end request was withdrawn. The mentorship stays active.'],
  DISPUTED: ['notice-warning', 'This request was disputed. An admin will review it and contact you both.'],
  AUTO_ESCALATED: ['notice-warning', 'The 5-day window closed without a response, so this went to an admin.'],
}[request.value?.status]))

function respond(action) {
  attempted.value = true
  const text = feedback.value.trim()
  if (!text) return
  if (busy.value) return
  busy.value = true
  const done = action === 'confirm'
    ? store.confirmEnd(request.value.id, user.value.id, text)
    : store.disputeEnd(request.value.id, user.value.id, text)
  done.finally(() => (busy.value = false))
}
</script>

<template>
  <div class="fit-page from-tablet scroll-self" style="max-width: 900px">
    <RouterLink :to="home" class="small d-inline-block mb-3"><i class="bi bi-arrow-left" aria-hidden="true"></i> Back to dashboard</RouterLink>

    <div v-if="!request || !isParticipant" class="notice notice-warning">We couldn't find this request.</div>

    <div v-else-if="outcome" class="notice" :class="outcome[0]" role="status">{{ outcome[1] }}</div>

    <!-- The person who asked: waiting for the other side -->
    <template v-else-if="isInitiator">
      <h1 class="page-title">Your request to end this mentorship</h1>
      <div class="panel p-4">
        <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
          <div class="fw-bold">Mentorship with {{ otherPerson.full_name }}</div>
          <span class="status-pill pill-warning">
            {{ user.role === 'MENTOR' ? 'Pending Mentee Verification' : 'Pending Mentor Confirmation' }}
          </span>
        </div>
        <p>
          You requested to end this mentorship: {{ typeLabel }}, reason {{ reasonLabel }}.
          It stays active until {{ firstName(otherPerson.full_name) }} confirms.
          <template v-if="request.confirm_deadline">{{ timeRemaining(request.confirm_deadline) }} before this goes to an admin.</template>
        </p>
        <button type="button" class="btn btn-neutral" @click="store.withdrawEnd(request.id)">Withdraw request</button>
      </div>
    </template>

    <!-- Mentee has to respond to their mentor's request -->
    <template v-else-if="user.role === 'MENTEE'">
      <h1 class="page-title">Confirmation needed</h1>
      <div class="panel panel-brand p-4">
        <div class="fw-bold mb-2">{{ otherPerson.full_name }} wants to end your mentorship</div>
        <p class="mb-3">
          Type: {{ typeLabel }} <span class="dot-sep">Reason: {{ reasonLabel }}</span><br />
          Mentor's note: "{{ request.exit_feedback }}"
        </p>
        <label class="form-label" for="exit-feedback">Your exit feedback (required)</label>
        <textarea maxlength="200" id="exit-feedback" v-model="feedback" rows="4" class="form-control" :class="{ 'is-invalid': attempted && !feedback.trim() }"></textarea>
        <div class="invalid-feedback">Share your feedback before you respond.</div>
        <div class="d-flex justify-content-end flex-wrap gap-2 mt-3">
          <button type="button" class="btn btn-outline-primary" :disabled="busy" @click="respond('dispute')">Dispute</button>
          <button type="button" class="btn btn-primary" :disabled="busy" @click="respond('confirm')">Confirm and end</button>
        </div>
      </div>
    </template>

    <!-- Mentor has to respond within the window -->
    <template v-else>
      <h1 class="page-title">{{ otherPerson.full_name }} requested to end</h1>
      <div class="notice notice-warning mb-3">
        <strong>{{ '5-Day Verification Window' }}</strong>
        <span class="dot-sep">{{ timeRemaining(request.confirm_deadline) }} to confirm {{ otherPerson.full_name }}'s request</span>
      </div>
      <div class="panel mb-3">
        <div class="panel-title">Request details</div>
        <div>Type: {{ typeLabel }}</div>
        <div>Reason: {{ reasonLabel }}</div>
        <div>Mentee's note: "{{ request.exit_feedback }}"</div>
        <div>Submitted: {{ shortDate(request.requested_at) }}</div>
      </div>
      <div class="notice notice-danger fw-semibold mb-3">
        <i class="bi bi-exclamation-triangle" aria-hidden="true"></i>
        If not confirmed by mentor within 5 days, request auto-escalates to Admin intervention.
      </div>
      <label class="form-label" for="exit-feedback">Your exit feedback (required)</label>
      <textarea maxlength="200"id="exit-feedback" v-model="feedback" rows="4" class="form-control" :class="{ 'is-invalid': attempted && !feedback.trim() }"></textarea>
      <div class="invalid-feedback">Share your feedback before you respond.</div>
      <div class="d-flex justify-content-end flex-wrap gap-2 mt-3">
        <button type="button" class="btn btn-outline-primary" :disabled="busy" @click="respond('dispute')">Dispute</button>
        <button type="button" class="btn btn-primary" :disabled="busy" @click="respond('confirm')">Confirm and end</button>
      </div>
    </template>
  </div>
</template>
