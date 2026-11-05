<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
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

const reasonText = (e) => EndReason[e.reason] ?? e.reason
const pairName = (e) => {
  const mentorship = store.mentorshipById(e.mentorship_id)
  return `${store.userById(e.mentee_id).full_name} / ${store.userById(mentorship?.mentor_id)?.full_name}`
}
</script>

<template>
  <div>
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
      <h2 class="h5 mb-1">Unassigned mentor Escalation</h2>
      <p class="small text-secondary">Students whose request couldn't be matched automatically. Tap a tile to resolve or reject.</p>
      <div class="row row-cols-1 row-cols-sm-2 row-cols-xl-3 g-3">
        <div v-for="item in stalled" :key="item.id" class="col">
          <button type="button" class="tile" @click="selected = item">
            <div class="tile-title">{{ store.userById(item.mentee_id).full_name }}</div>
            <div>Wants: {{ item.requested_topic }}</div>
            <div>Reason: {{ item.reason }}</div>
            <div class="text-secondary">Waiting {{ daysWaiting(item.created_at) }}</div>
          </button>
        </div>
      </div>
      <p v-if="!stalled.length" class="text-secondary">No stalled requests. Every mentee is on track.</p>
    </template>

    <template v-else>
      <h2 class="h5 mb-1">Unresolved Conflicts</h2>
      <p class="small text-secondary">End Mentorship not resolved between mentor and mentee.</p>
      <div class="row row-cols-1 row-cols-sm-2 row-cols-xl-3 g-3">
        <div v-for="item in conflicts" :key="item.id" class="col">
          <button type="button" class="tile" @click="selected = item">
            <div class="tile-title">{{ pairName(item) }}</div>
            <div>Wants: {{ item.wants }}</div>
            <div>Reason: {{ reasonText(item) }}</div>
            <div class="text-secondary">Waiting {{ daysWaiting(item.created_at) }}</div>
          </button>
        </div>
      </div>
      <p v-if="!conflicts.length" class="text-secondary">No unresolved conflicts.</p>
    </template>

    <EscalationModal v-if="selected" :escalation="selected" @close="selected = null" />
  </div>
</template>
