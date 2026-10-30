<script setup>
import { ref, onMounted } from 'vue'
import { authenticate, saveSession, loadSession, clearSession, findUser } from './usermentoring.js'
import Home from './views/home.vue'
import Login from './views/login.vue'
import Register from './views/register.vue'
import Studentdashboard from './views/Studentdashboard.vue'
import Mentordashboard from './views/Mentordashboard.vue'
import Admindashboard from './views/Admindashboard.vue'

const page = ref('home') // home | login | register | student | mentor | admin
const signupRole = ref('student')
const session = ref(null)
const loginError = ref(null)
const notice = ref('')

onMounted(() => {
  const s = loadSession()
  if (s && findUser(s.role, s.id)?.status === 'approved') {
    session.value = s
    page.value = s.role
  }
})

function go(p) { loginError.value = null; page.value = p }
function signup(role) { signupRole.value = role; notice.value = ''; go('register') }

function doLogin({ identifier, password, remember }) {
  const r = authenticate(identifier, password)
  if (!r.ok) { loginError.value = { ...r, n: Date.now() }; return }
  loginError.value = null
  notice.value = ''
  session.value = { role: r.role, id: r.id }
  saveSession(r.role, r.id, remember)
  page.value = r.role
}
function logout() { clearSession(); session.value = null; notice.value = ''; go('home') }
function onRegistered() { notice.value = 'Registration submitted. You can log in once the admin approves your account.'; go('login') }
function forgot() { notice.value = 'Password reset is not available in this demo. Please contact the admin.'; go('login') }
</script>

<template>
  <Home v-if="page === 'home'" @login="go('login')" @signup="signup" />
  <Login v-else-if="page === 'login'" :error="loginError" :notice="notice" @login="doLogin" @signup="signup" @home="go('home')" @forgot="forgot" />
  <Register v-else-if="page === 'register'" :initial-role="signupRole" @register="onRegistered" @login="go('login')" @home="go('home')" />
  <Studentdashboard v-else-if="page === 'student' && session" :user-id="session.id" @logout="logout" />
  <Mentordashboard v-else-if="page === 'mentor' && session" :user-id="session.id" @logout="logout" />
  <Admindashboard v-else-if="page === 'admin' && session" :user-id="session.id" @logout="logout" />
</template>