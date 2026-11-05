<script setup>
import { computed } from 'vue'
import { usePlatformStore } from '@/stores/platform'
import { levelLabel, needsSummary } from '@/utils/profile'

const store = usePlatformStore()
const user = computed(() => store.currentUser)
const isMentor = computed(() => user.value.role === 'MENTOR')
const rejected = computed(() => user.value.status === 'REJECTED')
const profileLink = computed(() => `/${user.value.role.toLowerCase()}/profile`)
</script>

<template>
  <div class="d-grid gap-3">
    <div v-if="rejected" class="notice notice-danger" role="status">
      <div class="fw-bold">Your application needs changes</div>
      Please read the feedback below, update your details and send your request again.
    </div>
    <div v-else class="notice notice-warning" role="status">
      <div class="fw-bold">Account Under Review by Admin</div>
      <template v-if="isMentor">We're checking your alumni details. You'll get an email once you're approved. Usually within 48 hours.</template>
      <template v-else>We're checking your Student ID. You'll get an email once you're approved. Usually within 48 hours.</template>
    </div>

    <div v-if="rejected" class="panel panel-brand">
      <div class="panel-title">Feedback from Admin</div>
      <div><strong>Reason:</strong> {{ user.review_feedback?.reason }}</div>
      <p class="mb-3">{{ user.review_feedback?.feedback }}</p>
      <div class="d-flex flex-wrap gap-2">
        <RouterLink class="btn btn-neutral btn-sm" :to="profileLink">Update profile</RouterLink>
        <button type="button" class="btn btn-primary btn-sm" @click="store.resubmitForReview(user.id)">Send request again</button>
      </div>
    </div>

    <div class="row g-3">
      <div class="col-md-6">
        <div class="panel h-100">
          <div class="panel-title">Your submission (read-only)</div>
          <div>Name: {{ user.full_name }}</div>
          <template v-if="isMentor">
            <div>Alumni email: {{ user.email }}</div>
            <div>Graduation year: {{ user.profile.graduation_year }}</div>
            <div>Current role: {{ user.profile.current_role }}</div>
            <div>Domains: {{ user.profile.domains.join(', ') }}</div>
          </template>
          <template v-else>
            <div>Roll no: {{ user.profile.roll_number }}</div>
            <div>Level: {{ levelLabel(user) }}</div>
            <div>Guidance: {{ needsSummary(user).join(', ') }}</div>
            <div>Student ID: uploaded</div>
          </template>
        </div>
      </div>
      <div class="col-md-6">
        <div class="panel h-100">
          <div class="panel-title">What happens next</div>
          <ol v-if="isMentor" class="ps-3 mb-0">
            <li>Admin verifies your alumni details</li>
            <li>You join the available mentor pool</li>
            <li>Accept a mentee and contact details unlock</li>
          </ol>
          <ol v-else class="ps-3 mb-0">
            <li>Admin verifies your ID</li>
            <li>We look for a mentor in your domain</li>
            <li>A mentor accepts and contact details unlock</li>
          </ol>
        </div>
      </div>
    </div>

    <div class="panel panel-dashed text-center py-4">
      <i class="bi bi-lock" aria-hidden="true"></i>
      Dashboard, mentor matching and sessions stay locked until your account is approved
    </div>
  </div>
</template>
