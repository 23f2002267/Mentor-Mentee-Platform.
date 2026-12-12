<script setup>
import { computed, ref } from 'vue'
import BaseModal from '@/components/BaseModal.vue'
import { aiApi } from '@/api/ai'
import { MentorLogCategory } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'

const props = defineProps({ session: { type: Object, required: true } })
const emit = defineEmits(['close'])

const store = usePlatformStore()
const mentor = computed(() => store.sessionMentor(props.session))
const mentee = computed(() => store.sessionMentee(props.session))

const completedBefore = store.db.sessions.filter(
  (s) => s.mentorship_id === props.session.mentorship_id && s.status === 'COMPLETED' && new Date(s.scheduled_at) < new Date(props.session.scheduled_at),
).length
const meeting = ref(completedBefore + 1)
const category = ref('')
const notes = ref('')
const attempted = ref(false)

const busy = ref(false)
const aiBusy = ref(false)

async function draftFromChat() {
  if (aiBusy.value) return
  aiBusy.value = true
  try {
    const result = await aiApi.draftSessionLog(props.session.id)
    category.value = result.suggested_category
    notes.value = result.draft_notes.slice(0, 2000)
  } catch (error) {
    store.toast(error.message, 'warning')
  } finally {
    aiBusy.value = false
  }
}

async function submit() {
  attempted.value = true
  if (!category.value || !notes.value.trim() || busy.value) return
  busy.value = true
  const saved = await store.logSession(props.session.id, { meeting_number: meeting.value, category: category.value, notes: notes.value.trim() })
  busy.value = false
  if (saved) emit('close')
}
</script>

<template>
  <BaseModal title="Log Mentorship Session & Progress" @close="emit('close')">
    <form id="log-form" novalidate @submit.prevent="submit">
      <p class="small text-secondary">{{ mentor.full_name }} and {{ mentee.full_name }} &middot; {{ session.topic }}</p>
      <div class="mb-3">
        <div class="form-label">Meeting counter</div>
        <div class="d-flex align-items-center gap-2">
          <!-- <button type="button" class="btn btn-neutral" aria-label="Previous meeting number" :disabled="meeting <= 1" @click="meeting -= 1"><i class="bi bi-dash" aria-hidden="true"></i></button> -->
          <span class="btn btn-soft-danger pe-none px-4" aria-live="polite">Session #{{ meeting }}</span>
          <!-- <button type="button" class="btn btn-neutral" aria-label="Next meeting number" @click="meeting += 1"><i class="bi bi-plus" aria-hidden="true"></i></button> -->
        </div>
      </div>
      <fieldset class="mb-3">
        <legend class="form-label">Feedback category (required)</legend>
        <div v-for="(item, key) in MentorLogCategory" :key="key" class="form-check border rounded p-2 ps-4 mb-2" :class="{ 'notice-success': category === key }" style="padding-left: 2rem !important">
          <input :id="`cat-${key}`" v-model="category" class="form-check-input" type="radio" name="log-category" :value="key" />
          <label class="form-check-label small" :for="`cat-${key}`">
            <strong>{{ item.label }}</strong> {{ item.hint }}
          </label>
        </div>
        <div v-if="attempted && !category" class="text-danger small">Choose a category.</div>
      </fieldset>
      <div class="mb-3">
        <div class="d-flex align-items-center justify-content-between gap-2">
          <label class="form-label" for="log-notes">Qualitative notes</label>
          <button type="button" class="btn btn-sm btn-soft-info" :disabled="aiBusy" @click="draftFromChat">
            <span v-if="aiBusy" class="spinner-border spinner-border-sm" aria-hidden="true"></span>
            <i v-else class="bi bi-stars" aria-hidden="true"></i>
            Draft from chat
          </button>
        </div>
        <textarea id="log-notes" v-model="notes" rows="4" class="form-control" :class="{ 'is-invalid': attempted && !notes.trim() }" placeholder="Document discussion points and progress notes..."></textarea>
        <div class="invalid-feedback">Add a short note.</div>
      </div>
      <!-- <div class="notice notice-info small py-2">
        <i class="bi bi-info-circle" aria-hidden="true"></i> Strictly qualitative feedback. No star or numerical ratings are collected.
      </div> -->
    </form>
    <template #footer>
      <button type="button" class="btn btn-neutral" @click="emit('close')">Cancel</button>
      <button type="submit" form="log-form" class="btn btn-primary">Submit Meeting Log</button>
    </template>
  </BaseModal>
</template>
