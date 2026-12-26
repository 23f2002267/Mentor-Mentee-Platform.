<script setup>
import { computed, reactive, ref } from 'vue'
import ChangePasswordModal from '@/components/ChangePasswordModal.vue'
import DocumentsCard from '@/components/DocumentsCard.vue'
import ProfilePhotoCard from '@/components/ProfilePhotoCard.vue'
import MultiSelectDropdown from '@/components/MultiSelectDropdown.vue'
import { AcademicLevel, MentorTags } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'

const store = usePlatformStore()
const me = computed(() => store.currentUser)

// What the student wants help with, in the same groups as the Find a mentor filters. Saved as their interests.
const interestGroups = [
  { key: 'jobs', label: 'Jobs' },
  { key: 'skills', label: 'Skills' },
  { key: 'study', label: 'Further Study' },
]

const form = reactive({
  full_name: me.value.full_name,
  photo: me.value.photo,
  academic_level: me.value.profile.academic_level,
  interests: Object.fromEntries(interestGroups.map((g) => [g.key, me.value.profile.interests.filter((t) => MentorTags[g.key].includes(t))])),
  about: me.value.profile.about,
})
const attempted = ref(false)
const showPassword = ref(false)

const errors = computed(() => ({
  full_name: form.full_name.trim() ? '' : 'Enter your name.',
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
      academic_level: form.academic_level,
      interests: interestGroups.flatMap((g) => form.interests[g.key]),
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
            :subtitle="me.status === 'VERIFIED' ? 'Verified student' : 'Verification pending'"
            :verified="me.status === 'VERIFIED'"
          />
        </div>
        <div class="col-md-7">
          <div class="mb-3">
            <label class="form-label" for="p-name">Full name</label>
            <input maxlength="30" id="p-name" v-model="form.full_name" class="form-control" :class="{ 'is-invalid': attempted && errors.full_name }" />
            <div class="invalid-feedback">{{ errors.full_name }}</div>
          </div>
          <div class="mb-3">
            <label class="form-label" for="p-level">Current level</label>
            <select id="p-level" v-model="form.academic_level" class="form-select">
              <option v-for="(label, key) in AcademicLevel" :key="key" :value="key">{{ label }}</option>
            </select>
          </div>
          <div class="mb-3">
            <label class="form-label" for="p-email">Institute email (locked)</label>
            <input maxlength="50" id="p-email" class="form-control" :value="me.email" readonly />
          </div>
        </div>
      </div>
      <div class="row g-3 mb-3">
        <div v-for="group in interestGroups" :key="group.key" class="col-md-4">
          <MultiSelectDropdown v-model="form.interests[group.key]" :label="group.label" :options="MentorTags[group.key]" />
        </div>
      </div>
      <div class="mb-4">
        <label class="form-label" for="p-about">About me</label>
        <textarea maxlength="500" id="p-about" v-model="form.about" rows="3" class="form-control"></textarea>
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
