<script setup>
import { computed, reactive, ref } from 'vue'
import ChangePasswordModal from '@/components/ChangePasswordModal.vue'
import DocumentsCard from '@/components/DocumentsCard.vue'
import ProfilePhotoCard from '@/components/ProfilePhotoCard.vue'
import TagEditor from '@/components/TagEditor.vue'
import { AcademicLevel, PrimaryCategory, SecondaryCategories } from '@/constants/enums'
import { usePlatformStore } from '@/stores/platform'

const store = usePlatformStore()
const me = computed(() => store.currentUser)
const firstNeed = me.value.profile.needs.find((n) => n.is_primary) ?? me.value.profile.needs[0]

const form = reactive({
  full_name: me.value.full_name,
  photo: me.value.photo,
  academic_level: me.value.profile.academic_level,
  primary: firstNeed?.primary ?? 'OTHER',
  secondary: firstNeed?.name ?? 'Other',
  interests: [...me.value.profile.interests],
  about: me.value.profile.about,
})
const attempted = ref(false)
const showPassword = ref(false)

const secondaryOptions = computed(() => [...(SecondaryCategories[form.primary] ?? []), 'Other'])
function onPrimaryChange() {
  form.secondary = form.primary === 'OTHER' ? 'Other' : ''
}
const errors = computed(() => ({
  full_name: form.full_name.trim() ? '' : 'Enter your name.',
  secondary: form.secondary ? '' : 'Select a secondary category.',
}))

const saving = ref(false)
async function save() {
  attempted.value = true
  if (Object.values(errors.value).some(Boolean) || saving.value) return
  saving.value = true
  const changedNeed = form.primary !== firstNeed?.primary || form.secondary !== firstNeed?.name
  await store.updateProfile(me.value.id, {
    full_name: form.full_name.trim(),
    photo: form.photo,
    profile: {
      academic_level: form.academic_level,
      interests: form.interests,
      about: form.about.trim(),
      ...(changedNeed ? { needs: [{ primary: form.primary, name: form.secondary, is_primary: true }] } : {}),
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
            <input id="p-name" v-model="form.full_name" class="form-control" :class="{ 'is-invalid': attempted && errors.full_name }" />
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
            <input id="p-email" class="form-control" :value="me.email" readonly />
          </div>
          <div class="row g-3">
            <div class="col-sm-6">
              <label class="form-label" for="p-primary">Primary Category</label>
              <select id="p-primary" v-model="form.primary" class="form-select" @change="onPrimaryChange">
                <option v-for="(label, key) in PrimaryCategory" :key="key" :value="key">{{ label }}</option>
              </select>
            </div>
            <div v-if="form.primary !== 'OTHER'" class="col-sm-6">
              <label class="form-label" for="p-secondary">Secondary Category</label>
              <select id="p-secondary" v-model="form.secondary" class="form-select" :class="{ 'is-invalid': attempted && errors.secondary }">
                <option value="" disabled>Select</option>
                <option v-for="option in secondaryOptions" :key="option" :value="option">{{ option }}</option>
              </select>
              <div class="invalid-feedback">{{ errors.secondary }}</div>
            </div>
          </div>
        </div>
      </div>
      <div class="mb-3">
        <div class="form-label">Interests</div>
        <TagEditor v-model="form.interests" />
      </div>
      <div class="mb-4">
        <label class="form-label" for="p-about">About me</label>
        <textarea id="p-about" v-model="form.about" rows="3" class="form-control"></textarea>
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
