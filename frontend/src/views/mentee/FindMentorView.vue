<script setup>
import { computed, ref } from 'vue'
import MentorDetailsModal from '@/components/mentee/MentorDetailsModal.vue'
import { AllMentorTags, MentorTags } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'
import { timeAgo } from '@/utils/format'

const store = usePlatformStore()
const me = computed(() => store.currentUser)

const filterGroups = [
  { key: 'jobs', label: 'Jobs' },
  { key: 'skills', label: 'Skills' },
  { key: 'study', label: 'Further study' },
]

const startingTags = me.value.profile.interests.filter((t) => AllMentorTags.includes(t))
const selected = ref([...startingTags])
const applied = ref([...startingTags])
const search = ref('')
const detailsFor = ref(null)

function toggle(tag) {
  selected.value = selected.value.includes(tag) ? selected.value.filter((t) => t !== tag) : [...selected.value, tag]
}
function showMatches() {
  applied.value = [...selected.value]
}
function clearFilters() {
  selected.value = []
  applied.value = []
  search.value = ''
}

const matches = computed(() => {
  const term = search.value.trim().toLowerCase()
  return store.availableMentors
    .filter((m) => !applied.value.length || applied.value.some((t) => m.profile.tags.includes(t)))
    .filter((m) => !term || [m.full_name, m.profile.current_role, ...m.profile.tags, ...m.profile.domains].join(' ').toLowerCase().includes(term))
    .map((mentor) => ({ mentor, percent: store.matchPercent(mentor, me.value, applied.value) }))
    .sort((a, b) => b.percent - a.percent)
})

const myRequests = computed(() => store.openRequestsForMentee(me.value.id))
const activeMentorship = computed(() => store.activeMentorshipForMentee(me.value.id))
</script>

<template>
  <div>
    <h1 class="page-title mb-1">Find a mentor</h1>
    <p class="text-secondary">Pick what you want help with. We'll recommend mentors who match.</p>

    <div v-if="activeMentorship" class="notice notice-info mb-3">
      You're already matched with {{ store.userById(activeMentorship.mentor_id).full_name }}. You can browse, but you can't send new requests.
    </div>

    <div v-if="myRequests.length" class="mb-3">
      <h2 class="section-title mb-2">Your active requests ({{ myRequests.length }})</h2>
      <div class="d-grid gap-2">
        <div v-for="request in myRequests" :key="request.id" class="list-row muted">
          <div>
            <strong>{{ store.userById(request.mentor_id).full_name }}</strong>
            <span class="dot-sep">Sent {{ timeAgo(request.requested_at) }}</span>
            <div class="small text-secondary">"{{ request.message }}"</div>
          </div>
          <button type="button" class="btn btn-neutral btn-sm" @click="store.withdrawRequest(request.id)">Withdraw</button>
        </div>
      </div>
    </div>

    <div class="row g-4">
      <div class="col-md-4">
        <form class="panel p-3" @submit.prevent="showMatches">
          <div v-for="group in filterGroups" :key="group.key" class="mb-3">
            <div class="fw-bold mb-2">{{ group.label }}</div>
            <div class="d-flex flex-wrap gap-2">
              <button
                v-for="tag in MentorTags[group.key]"
                :key="tag"
                type="button"
                class="chip"
                :class="{ active: selected.includes(tag) }"
                :aria-pressed="selected.includes(tag)"
                @click="toggle(tag)"
              >
                {{ tag }}
              </button>
            </div>
          </div>
          <button type="submit" class="btn btn-soft-info w-100 mb-2">Show matches</button>
          <a href="#" class="small link-primary" @click.prevent="clearFilters">Clear filters</a>
        </form>
      </div>
      <div class="col-md-8">
        <input v-model="search" type="search" class="form-control mb-3" aria-label="Search mentors" placeholder="Search mentors by name, company or skill" />
        <h2 class="section-title mb-2">Matches ({{ matches.length }})</h2>
        <div class="d-grid gap-2">
          <button v-for="{ mentor, percent } in matches" :key="mentor.id" type="button" class="tile" style="min-height: 0" @click="detailsFor = mentor">
            <strong>{{ mentor.full_name }}</strong>
            <span class="dot-sep">{{ mentor.profile.current_role }}</span>
            <span class="dot-sep">{{ mentor.profile.years_experience }} yrs</span>
            <div class="text-secondary">{{ mentor.profile.tags.join(', ') }}</div>
            <div class="text-secondary">{{ percent }}% match</div>
          </button>
          <p v-if="!matches.length" class="text-secondary">No mentors match these filters. Try clearing some of them.</p>
        </div>
      </div>
    </div>

    <MentorDetailsModal v-if="detailsFor" :mentor="detailsFor" @close="detailsFor = null" />
  </div>
</template>
