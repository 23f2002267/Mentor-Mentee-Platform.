<script setup>
import { computed } from 'vue'
import { updateProfile } from '../usermentoring.js'

const props = defineProps({ user: Object, role: String })
const initials = computed(() => (props.user.firstName?.[0] || '') + (props.user.lastName?.[0] || ''))

function pick(e) {
  const file = e.target.files[0]
  if (!file) return
  if (file.size > 300 * 1024) { alert('Please choose an image smaller than 300 KB.'); return }
  const reader = new FileReader()
  reader.onload = () => updateProfile(props.role, props.user.id, { photo: reader.result })
  reader.readAsDataURL(file)
}
</script>

<template>
  <div class="card pcard">
    <div class="avatar"><img v-if="user.photo" :src="user.photo" alt="Profile photo" /><span v-else>{{ initials }}</span></div>
    <h3>{{ user.firstName }} {{ user.lastName }}</h3>
    <p class="muted small">{{ user.email }}</p>
    <p class="row" style="justify-content:center;margin:.5rem 0 .8rem">
      <span class="tag">{{ role }}</span>
      <span class="badge b-ok">{{ user.status }}</span>
    </p>
    <label class="btn sm">Change photo<input type="file" accept="image/*" class="sr" @change="pick" /></label>
  </div>
</template>