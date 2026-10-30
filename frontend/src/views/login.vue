<script setup>
import { reactive, ref, watch, nextTick } from 'vue'

const props = defineProps({ error: Object, notice: String })
const emit = defineEmits(['login', 'signup', 'home', 'forgot'])

const f = reactive({ identifier: '', password: '', remember: false })
const showPw = ref(false)
const loading = ref(false)
const errors = ref({})
const popup = ref(false)
const okBtn = ref(null)

watch(() => props.error, (e) => {
  loading.value = false
  if (e && (e.type === 'pending' || e.type === 'rejected')) {
    popup.value = true
    nextTick(() => okBtn.value?.focus())
  }
})

function submit() {
  const e = {}
  if (!f.identifier.trim()) e.identifier = 'Enter your username or email.'
  if (!f.password) e.password = 'Enter your password.'
  errors.value = e
  if (Object.keys(e).length) return
  loading.value = true
  setTimeout(() => emit('login', { identifier: f.identifier, password: f.password, remember: f.remember }), 400)
}
</script>

<template>
  <div class="auth">
    <aside class="auth-side">
      <div class="logo"><span class="mark">M</span><span>Mentor<em>Connect</em></span></div>
      <div>
        <p class="hand">learn from those who've been there</p>
        <h2>Guidance from IITM BS graduates.</h2>
        <ul><li>Students and mentors are verified by an admin</li><li>Choose the mentor that fits you</li><li>Private chat opens once you are paired</li></ul>
      </div>
      <p class="small" style="color:#aab5d3">© MentorConnect · IITM BS student project</p>
    </aside>
    <div class="card">
      <button class="linkbtn small" @click="emit('home')">← Back to home</button>
      <h1 style="margin-top:.6rem">Welcome <em class="accent">back</em></h1>
      <p class="muted" style="margin-bottom:1rem">Log in to your MentorConnect account.</p>

      <p v-if="notice" class="alert warn" role="status">{{ notice }}</p>
      <p v-if="error && error.type === 'invalid'" class="alert bad" role="alert">{{ error.message }}</p>

      <form novalidate @submit.prevent="submit">
        <div class="field">
          <label for="id">Username or email</label>
          <input id="id" v-model="f.identifier" type="text" autocomplete="username" :aria-invalid="!!errors.identifier" />
          <p v-if="errors.identifier" class="err" role="alert">{{ errors.identifier }}</p>
        </div>
        <div class="field">
          <label for="pw">Password</label>
          <input id="pw" v-model="f.password" :type="showPw ? 'text' : 'password'" autocomplete="current-password" :aria-invalid="!!errors.password" />
          <p v-if="errors.password" class="err" role="alert">{{ errors.password }}</p>
        </div>
        <div class="row between" style="margin-bottom:1rem">
          <label class="check small"><input v-model="showPw" type="checkbox" /> Show password</label>
          <label class="check small"><input v-model="f.remember" type="checkbox" /> Remember me</label>
        </div>
        <button class="btn primary block" type="submit" :disabled="loading">{{ loading ? 'Logging in…' : 'Log in' }} <span v-if="!loading" class="arr">→</span></button>
      </form>

      <div class="row between small" style="margin-top:1rem">
        <button class="linkbtn" @click="emit('forgot')">Forgot password?</button>
        <span>New here? <button class="linkbtn" @click="emit('signup', 'student')">Create an account</button></span>
      </div>
    </div>

    <div v-if="popup" class="overlay" @keydown.esc="popup = false">
      <div class="modal" role="alertdialog" aria-modal="true" aria-labelledby="pt">
        <h3 id="pt">{{ error?.type === 'pending' ? 'Account pending' : 'Not approved' }}</h3>
        <p style="margin:.5rem 0 1.2rem">{{ error?.message }}</p>
        <button ref="okBtn" class="btn primary" @click="popup = false">OK</button>
      </div>
    </div>
  </div>
</template>