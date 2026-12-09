<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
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

// The backend filters by topic and search text, and ranks by match (best first).
const matches = ref([])
const loading = ref(false)
let latestSearch = 0
async function loadMatches() {
  const run = ++latestSearch
  loading.value = true
  try {
    const results = await store.searchMentors({ tags: applied.value, q: search.value })
    if (run === latestSearch) matches.value = results
  } catch (error) {
    if (run === latestSearch) store.toast(error.message, 'warning')
  } finally {
    if (run === latestSearch) loading.value = false
  }
}
let searchTimer = null
watch(applied, loadMatches, { immediate: true })
watch(search, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(loadMatches, 300)
})
// A request sent, accepted or withdrawn changes which mentors have room.
watch(() => store.availableMentors.length, loadMatches)
onBeforeUnmount(() => clearTimeout(searchTimer))

const myRequests = computed(() => store.openRequestsForMentee(me.value.id))
const activeMentorship = computed(() => store.activeMentorshipForMentee(me.value.id))
</script>

<template>
  <div class="fit-page from-tablet">
    <div>
      <h1 class="page-title mb-1">Find a mentor</h1>
      <p class="text-secondary mb-0">Pick what you want help with. We'll recommend mentors who match.</p>
    </div>

    <div v-if="activeMentorship" class="notice notice-info py-2">
      You're already matched with {{ store.userById(activeMentorship.mentor_id)?.full_name }}. You can browse, but you can't send new requests.
    </div>

    <div class="finder">
      <form class="panel p-3 finder-filters" @submit.prevent="showMatches">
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

      <div class="finder-results">
        <input v-model="search" type="search" class="form-control flex-shrink-0" aria-label="Search mentors" placeholder="Search mentors by name, company or skill" />
        <div class="finder-list stack">
          <template v-if="myRequests.length">
            <h2 class="section-title">Your active requests ({{ myRequests.length }})</h2>
            <div v-for="request in myRequests" :key="request.id" class="list-row muted">
              <div>
                <strong>{{ store.userById(request.mentor_id)?.full_name }}</strong>
                <span class="dot-sep">Sent {{ timeAgo(request.requested_at) }}</span>
                <div class="small text-secondary">"{{ request.message }}"</div>
              </div>
              <button type="button" class="btn btn-neutral btn-sm" @click="store.withdrawRequest(request.id)">Withdraw</button>
            </div>
          </template>

          <h2 class="section-title" :class="{ 'mt-2': myRequests.length }">Matches ({{ matches.length }})</h2>
          <button v-for="{ mentor, percent } in matches" :key="mentor.id" type="button" class="tile" style="min-height: 0; height: auto" @click="detailsFor = mentor">
            <strong>{{ mentor.full_name }}</strong>
            <span class="dot-sep">{{ mentor.profile.current_role }}</span>
            <span class="dot-sep">{{ mentor.profile.years_experience }} yrs</span>
            <div class="text-secondary">{{ mentor.profile.tags.join(', ') }}</div>
            <div class="text-secondary">{{ percent }}% match</div>
          </button>
          <p v-if="!matches.length && !loading" class="text-secondary">No mentors match these filters. Try clearing some of them.</p>
        </div>
      </div>
    </div>

    <MentorDetailsModal v-if="detailsFor" :mentor="detailsFor" @close="detailsFor = null" />
  </div>
</template>

<style scoped>
.finder { display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem; }
.finder-results { display: flex; flex-direction: column; gap: 0.75rem; min-width: 0; min-height: 0; }

/* Filters and results each scroll inside themselves, so the page stays still. */
@media (min-width: 768px) {
  .finder { flex: 1 1 0; min-height: 0; grid-template-columns: minmax(0, 4fr) minmax(0, 8fr); }
  .finder-filters { align-self: start; max-height: 100%; overflow-y: auto; }
  .finder-list { flex: 1 1 0; min-height: 0; overflow-y: auto; padding-bottom: 4.5rem; }
}
</style>
