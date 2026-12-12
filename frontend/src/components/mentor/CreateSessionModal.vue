<script setup>
import { computed, reactive, ref } from 'vue'
import BaseModal from '@/components/BaseModal.vue'
import { aiApi } from '@/api/ai'
import { usePlatformStore } from '@/stores/platform'

const MAX_SESSION_MINUTES = 480 // 8 hours, the most the API accepts

const props = defineProps({ mentorshipId: { type: String, default: '' } })
const emit = defineEmits(['close'])
const store = usePlatformStore()

const mentorships = computed(() => store.activeMentorshipsForMentor(store.currentUser.id))
const form = reactive({
  mentorship_id: props.mentorshipId || (mentorships.value.length === 1 ? mentorships.value[0].id : ''),
  topic: '',
  date: '',
  time: '',
  duration_mins: 60,
  meeting_link: '',
  agenda: '',
})
const attempted = ref(false)

const scheduledAt = computed(() => (form.date && form.time ? new Date(`${form.date}T${form.time}`) : null))
const errors = computed(() => ({
  mentorship_id: form.mentorship_id ? '' : 'Select a mentee.',
  topic: form.topic.trim() ? '' : 'Add a topic.',
  date: form.date ? '' : 'Pick a date.',
  time: !form.time ? 'Pick a time.' : scheduledAt.value && scheduledAt.value <= new Date() ? 'Choose a time in the future.' : '',
  duration_mins:
    Number.isInteger(form.duration_mins) && form.duration_mins >= 1 && form.duration_mins <= MAX_SESSION_MINUTES
      ? ''
      : `Enter a length between 1 and ${MAX_SESSION_MINUTES} minutes.`,
  meeting_link: /^https?:\/\/\S+\.\S+/.test(form.meeting_link.trim()) ? '' : 'Enter a full link starting with https://',
}))
const show = (field) => attempted.value && errors.value[field]

const busy = ref(false)
const aiBusy = ref(false)

async function autoFillAgenda() {
  if (!form.mentorship_id || !form.topic.trim() || aiBusy.value) return
  aiBusy.value = true
  try {
    const result = await aiApi.draftAgenda(form.mentorship_id, form.topic.trim())
    form.agenda = result.agenda.slice(0, 2000)
  } catch (error) {
    store.toast(error.message, 'warning')
  } finally {
    aiBusy.value = false
  }
}

async function submit() {
  attempted.value = true
  if (Object.values(errors.value).some(Boolean) || busy.value) return
  busy.value = true
  const saved = await store.createSession({
    mentorship_id: form.mentorship_id,
    topic: form.topic.trim(),
    scheduled_at: scheduledAt.value.toISOString(),
    duration_mins: form.duration_mins,
    meeting_link: form.meeting_link.trim(),
    agenda: form.agenda.trim(),
  })
  busy.value = false
  if (saved) emit('close')
}
</script>

<template>
  <BaseModal title="Create new session" @close="emit('close')">
    <form novalidate @submit.prevent="submit">
      <div class="mb-3">
        <label class="form-label" for="s-mentee">Mentee</label>
        <select id="s-mentee" v-model="form.mentorship_id" class="form-select" :class="{ 'is-invalid': show('mentorship_id') }">
          <option value="" disabled>Select mentee</option>
          <option v-for="m in mentorships" :key="m.id" :value="m.id">{{ store.userById(m.mentee_id).full_name }}</option>
        </select>
        <div class="invalid-feedback">{{ errors.mentorship_id }}</div>
      </div>
      <div class="mb-3">
        <label class="form-label" for="s-topic">Topic</label>
        <input id="s-topic" v-model="form.topic" class="form-control" :class="{ 'is-invalid': show('topic') }" placeholder="e.g. Mock interview" />
        <div class="invalid-feedback">{{ errors.topic }}</div>
      </div>
      <div class="row g-3 mb-3">
        <div class="col-6">
          <label class="form-label" for="s-date">Date</label>
          <input id="s-date" v-model="form.date" type="date" class="form-control" :class="{ 'is-invalid': show('date') }" />
          <div class="invalid-feedback">{{ errors.date }}</div>
        </div>
        <div class="col-6">
          <label class="form-label" for="s-time">Time</label>
          <input id="s-time" v-model="form.time" type="time" class="form-control" :class="{ 'is-invalid': show('time') }" />
          <div class="invalid-feedback">{{ errors.time }}</div>
        </div>
        <div class="col-6">
          <label class="form-label" for="s-duration">Duration</label>
          <div class="input-group has-validation">
            <input id="s-duration" v-model.number="form.duration_mins" type="number" min="1" :max="MAX_SESSION_MINUTES" step="15" class="form-control" :class="{ 'is-invalid': show('duration_mins') }" />
            <span class="input-group-text bg-white">minutes</span>
            <div class="invalid-feedback">{{ errors.duration_mins }}</div>
          </div>
        </div>
      </div>
      <div class="mb-3">
        <label class="form-label" for="s-link">Meeting link</label>
        <input id="s-link" v-model="form.meeting_link" type="url" class="form-control" :class="{ 'is-invalid': show('meeting_link') }" placeholder="https://meet..." />
        <div class="invalid-feedback">{{ errors.meeting_link }}</div>
      </div>
      <div class="mb-3">
        <div class="d-flex align-items-center justify-content-between gap-2">
          <label class="form-label" for="s-agenda">Agenda (optional)</label>
          <button type="button" class="btn btn-sm btn-soft-info" :disabled="aiBusy || !form.mentorship_id || !form.topic.trim()" @click="autoFillAgenda">
            <span v-if="aiBusy" class="spinner-border spinner-border-sm" aria-hidden="true"></span>
            <i v-else class="bi bi-stars" aria-hidden="true"></i>
            Auto-fill agenda
          </button>
        </div>
        <textarea id="s-agenda" v-model="form.agenda" rows="3" class="form-control" placeholder="What will you cover?"></textarea>
      </div>
      <button type="submit" class="btn btn-soft-info w-100">Create session</button>
    </form>
  </BaseModal>
</template>
