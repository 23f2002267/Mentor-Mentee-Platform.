<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import UserAvatar from '@/components/UserAvatar.vue'
import EscalationModal from '@/components/admin/EscalationModal.vue'
import { EndReason } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'
import { daysWaiting } from '@/utils/format'

const store = usePlatformStore()
const route = useRoute()
const router = useRouter()

const tab = computed(() => (route.query.tab === 'conflicts' ? 'conflicts' : 'stalled'))
const stalled = computed(() => store.openEscalations('STALLED'))
const conflicts = computed(() => store.openEscalations('CONFLICT'))
const selected = ref(null)

// Each escalation carries its mentee, and for a conflict the mentor's name and who raised it.
const mentee = (item) => item.mentee
const mentor = (item) => (item.mentor_name ? { full_name: item.mentor_name } : null)
const author = (item) => ({ full_name: item.author_name })
const reasonText = (item) => EndReason[item.reason] ?? item.reason
const pairName = (item) => `${mentee(item).full_name} / ${mentor(item)?.full_name}`
</script>

<template>
  <div class="fit-page">
    <h1 class="page-title">Escalation</h1>
    <div class="tab-toggle" role="tablist">
      <button type="button" role="tab" class="btn" :class="tab === 'stalled' ? 'btn-primary' : 'btn-neutral fw-normal'" :aria-selected="tab === 'stalled'" @click="router.replace({ query: {} })">
        Stalled ({{ stalled.length }})
      </button>
      <button type="button" role="tab" class="btn" :class="tab === 'conflicts' ? 'btn-primary' : 'btn-neutral fw-normal'" :aria-selected="tab === 'conflicts'" @click="router.replace({ query: { tab: 'conflicts' } })">
        Conflicts ({{ conflicts.length }})
      </button>
    </div>

    <template v-if="tab === 'stalled'">
      <div>
        <h2 class="section-title">Unassigned mentor Escalation</h2>
        <p class="small text-secondary mb-0">Students whose request couldn't be matched automatically. Click a row to resolve or reject.</p>
      </div>
      <div v-if="stalled.length" class="data-table-wrap">
        <table class="table table-hover align-middle data-table">
          <thead>
            <tr>
              <th scope="col">Student</th>
              <th scope="col" class="d-none d-md-table-cell">Wants</th>
              <th scope="col" class="d-none d-lg-table-cell">Reason</th>
              <th scope="col" class="d-none d-sm-table-cell">Waiting</th>
              <th scope="col"><span class="visually-hidden">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in stalled" :key="item.id" @click="selected = item">
              <td>
                <div class="d-flex align-items-center gap-2">
                  <UserAvatar :user="mentee(item)" :size="34" />
                  <div style="min-width: 0">
                    <div class="fw-semibold">{{ mentee(item).full_name }}</div>
                    <div class="small text-secondary d-md-none">Wants: {{ item.requested_topic }}</div>
                    <div class="small text-secondary d-sm-none">Waiting {{ daysWaiting(item.created_at) }}</div>
                  </div>
                </div>
              </td>
              <td class="d-none d-md-table-cell">{{ item.requested_topic }}</td>
              <td class="d-none d-lg-table-cell">{{ item.reason }}</td>
              <td class="d-none d-sm-table-cell text-nowrap">{{ daysWaiting(item.created_at) }}</td>
              <td class="text-end">
                <button type="button" class="btn btn-neutral btn-sm" :aria-label="`Review ${mentee(item).full_name}`" @click.stop="selected = item">Review</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-else class="panel text-secondary mb-0">No stalled requests. Every mentee is on track.</p>
    </template>

    <template v-else>
      <div>
        <h2 class="section-title">Unresolved Conflicts</h2>
        <p class="small text-secondary mb-0">End Mentorship not resolved between mentor and mentee. Click a row to resolve or reject.</p>
      </div>
      <div v-if="conflicts.length" class="data-table-wrap">
        <table class="table table-hover align-middle data-table">
          <thead>
            <tr>
              <th scope="col">Mentee / Mentor</th>
              <th scope="col" class="d-none d-md-table-cell">Wants</th>
              <th scope="col" class="d-none d-lg-table-cell">Reason</th>
              <th scope="col" class="d-none d-xl-table-cell">Raised by</th>
              <th scope="col" class="d-none d-sm-table-cell">Waiting</th>
              <th scope="col"><span class="visually-hidden">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in conflicts" :key="item.id" @click="selected = item">
              <td>
                <div class="fw-semibold">{{ pairName(item) }}</div>
                <div class="small text-secondary d-md-none">Wants: {{ item.wants }}</div>
                <div class="small text-secondary d-sm-none">Waiting {{ daysWaiting(item.created_at) }}</div>
              </td>
              <td class="d-none d-md-table-cell">{{ item.wants }}</td>
              <td class="d-none d-lg-table-cell">{{ reasonText(item) }}</td>
              <td class="d-none d-xl-table-cell">{{ author(item).full_name }}</td>
              <td class="d-none d-sm-table-cell text-nowrap">{{ daysWaiting(item.created_at) }}</td>
              <td class="text-end">
                <button type="button" class="btn btn-neutral btn-sm" :aria-label="`Review ${pairName(item)}`" @click.stop="selected = item">Review</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-else class="panel text-secondary mb-0">No unresolved conflicts.</p>
    </template>

    <EscalationModal v-if="selected" :escalation="selected" @close="selected = null" />
  </div>
</template>
