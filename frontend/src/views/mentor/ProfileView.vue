<script setup>
import { computed, reactive, ref } from 'vue'
import ChangePasswordModal from '@/components/ChangePasswordModal.vue'
import DocumentsCard from '@/components/DocumentsCard.vue'
import ProfilePhotoCard from '@/components/ProfilePhotoCard.vue'
import MultiSelectDropdown from '@/components/MultiSelectDropdown.vue'
import { Industries, MentorTags } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'

// The topics a mentor can help with, in the same groups as the Find a mentor filters.
const tagGroups = [
  { key: 'jobs', label: 'Jobs' },
  { key: 'skills', label: 'Skills' },
  { key: 'study', label: 'Further Study' },
]

const store = usePlatformStore()
const me = computed(() => store.currentUser)
const form = reactive({
  full_name: me.value.full_name,
  photo: me.value.photo,
  current_role: me.value.profile.current_role,
  industry: me.value.profile.industry,
  years_experience: me.value.profile.years_experience,
  tags: Object.fromEntries(tagGroups.map((g) => [g.key, me.value.profile.tags.filter((t) => MentorTags[g.key].includes(t))])),
  profile_url: me.value.profile.profile_url,
  availability: me.value.profile.availability,
  about: me.value.profile.about,
})
const attempted = ref(false)
const showPassword = ref(false)

const errors = computed(() => ({
  full_name: form.full_name.trim() ? '' : 'Enter your name.',
  years_experience: form.years_experience !== '' && Number(form.years_experience) >= 0 ? '' : 'Enter a valid number of years.',
}))

const saving = ref(false)
async function save() {
  attempted.value = true
  if (Object.values(errors.value).some(Boolean) || saving.value) return
  saving.value = true
  await store.updateProfile(me.value.id, {
    full_name: form.full_name.trim(),
    photo: form.photo,
    profile: {
      current_role: form.current_role.trim(),
      industry: form.industry,
      years_experience: Number(form.years_experience),
      tags: tagGroups.flatMap((g) => form.tags[g.key]),
      profile_url: form.profile_url.trim(),
      availability: form.availability.trim(),
      about: form.about.trim(),
    },
  })
  saving.value = false
}
</script>

<template>
  <form class="fit-page from-tablet" style="max-width: 860px" novalidate @submit.prevent="save">
    <div class="fit-fill">
      <div class="row g-4 mb-3">
        <div class="col-md-5">
          <ProfilePhotoCard
            v-model:photo="form.photo"
            :name="form.full_name || me.full_name"
            :subtitle="me.status === 'VERIFIED' ? 'Verified mentor' : 'Verification pending'"
            :verified="me.status === 'VERIFIED'"
          />
        </div>
        <div class="col-md-7">
          <div class="mb-3">
            <label class="form-label" for="m-name">Full name</label>
            <input maxlength="30" id="m-name" v-model="form.full_name" class="form-control" :class="{ 'is-invalid': attempted && errors.full_name }" />
            <div class="invalid-feedback">{{ errors.full_name }}</div>
          </div>
          <div class="mb-3">
            <label class="form-label" for="m-industry">Industry</label>
            <select id="m-industry" v-model="form.industry" class="form-select">
              <option v-for="industry in Industries" :key="industry" :value="industry">{{ industry }}</option>
            </select>
          </div>
          <div class="mb-3">
            <label class="form-label" for="m-email">Email</label>
            <input maxlength="50" id="m-email" class="form-control" :value="me.email" readonly />
          </div>
          <div>
            <label class="form-label" for="m-years">Experience (years)</label>
            <input  id="m-years" v-model="form.years_experience" type="number" min="0" max="60" class="form-control" :class="{ 'is-invalid': attempted && errors.years_experience }" />
            <div class="invalid-feedback">{{ errors.years_experience }}</div>
          </div>
        </div>
      </div>
      <div class="row g-3 mb-3">
        <div v-for="group in tagGroups" :key="group.key" class="col-md-4">
          <MultiSelectDropdown v-model="form.tags[group.key]" :label="group.label" :options="MentorTags[group.key]" />
        </div>
      </div>
      <div class="row g-3 mb-3">
        <div class="col-md-6">
          <label class="form-label" for="m-role">Current role</label>
          <input maxlength="30" id="m-role" v-model="form.current_role" class="form-control" />
        </div>
        <div class="col-md-6">
          <label class="form-label" for="m-url">Profile Link</label>
          <input maxlength="150" id="m-url" v-model="form.profile_url" class="form-control" />
        </div>
        <div class="col-md-6">
          <label class="form-label" for="m-availability">Availability</label>
          <input maxlength="50" id="m-availability" v-model="form.availability" class="form-control" />
        </div>
      </div>
      <div class="mb-4">
        <label class="form-label" for="m-about">About me</label>
        <textarea maxlength="500" id="m-about" v-model="form.about" rows="3" class="form-control"></textarea>
      </div>
      <DocumentsCard class="mb-4" />
    </div>
    <div class="d-flex justify-content-center gap-3">
      <button type="button" class="btn btn-neutral" @click="showPassword = true">Change password</button>
      <button type="submit" class="btn btn-primary px-5">Save</button>
    </div>
    <ChangePasswordModal v-if="showPassword" @close="showPassword = false" />
  </form>
</template>