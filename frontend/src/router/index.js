import { createRouter, createWebHistory } from 'vue-router'
import { usePlatformStore } from '@/stores/platform'
import PublicLayout from '@/layouts/PublicLayout.vue'
import DashboardLayout from '@/layouts/DashboardLayout.vue'

const routes = [
  {
    path: '/',
    component: PublicLayout,
    children: [
      { path: '', name: 'landing', component: () => import('@/views/public/LandingView.vue'), meta: { guestOnly: true, footer: true } },
      { path: 'login', name: 'login', component: () => import('@/views/public/LoginView.vue'), meta: { guestOnly: true } },
      { path: 'register/mentee', name: 'register-mentee', component: () => import('@/views/public/RegisterMenteeView.vue'), meta: { guestOnly: true } },
      { path: 'register/mentor', name: 'register-mentor', component: () => import('@/views/public/RegisterMentorView.vue'), meta: { guestOnly: true } },
      { path: 'help', name: 'help', component: () => import('@/views/public/InfoView.vue'), props: { page: 'help' }, meta: { footer: true } },
      { path: 'privacy', name: 'privacy', component: () => import('@/views/public/InfoView.vue'), props: { page: 'privacy' }, meta: { footer: true } },
    ],
  },
  {
    path: '/mentee',
    component: DashboardLayout,
    meta: { role: 'MENTEE' },
    redirect: '/mentee/dashboard',
    children: [
      { path: 'dashboard', name: 'mentee-dashboard', component: () => import('@/views/mentee/DashboardView.vue') },
      { path: 'mentor', name: 'mentee-mentor', component: () => import('@/views/mentee/FindMentorView.vue'), meta: { verifiedOnly: true } },
      { path: 'chat', name: 'mentee-chat', component: () => import('@/views/shared/ChatView.vue'), meta: { verifiedOnly: true } },
      { path: 'sessions', name: 'mentee-sessions', component: () => import('@/views/mentee/SessionsView.vue'), meta: { verifiedOnly: true } },
      { path: 'profile', name: 'mentee-profile', component: () => import('@/views/mentee/ProfileView.vue') },
      { path: 'end-mentorship/:id', name: 'mentee-end', component: () => import('@/views/shared/EndMentorshipView.vue'), meta: { verifiedOnly: true, hideSidebar: true } },
    ],
  },
  {
    path: '/mentor',
    component: DashboardLayout,
    meta: { role: 'MENTOR' },
    redirect: '/mentor/dashboard',
    children: [
      { path: 'dashboard', name: 'mentor-dashboard', component: () => import('@/views/mentor/DashboardView.vue') },
      { path: 'chat', name: 'mentor-chat', component: () => import('@/views/shared/ChatView.vue'), meta: { verifiedOnly: true } },
      { path: 'sessions', name: 'mentor-sessions', component: () => import('@/views/mentor/SessionsView.vue'), meta: { verifiedOnly: true } },
      { path: 'profile', name: 'mentor-profile', component: () => import('@/views/mentor/ProfileView.vue') },
      { path: 'end-mentorship/:id', name: 'mentor-end', component: () => import('@/views/shared/EndMentorshipView.vue'), meta: { verifiedOnly: true, hideSidebar: true } },
    ],
  },
  {
    path: '/admin',
    component: DashboardLayout,
    meta: { role: 'ADMIN' },
    redirect: '/admin/dashboard',
    children: [
      { path: 'dashboard', name: 'admin-dashboard', component: () => import('@/views/admin/OverviewView.vue') },
      { path: 'mentors', name: 'admin-mentors', component: () => import('@/views/admin/MentorsView.vue') },
      { path: 'mentees', name: 'admin-mentees', component: () => import('@/views/admin/MenteesView.vue') },
      { path: 'escalations', name: 'admin-escalations', component: () => import('@/views/admin/EscalationsView.vue') },
    ],
  },
  { path: '/:pathMatch(.*)*', name: 'not-found', component: () => import('@/views/public/NotFoundView.vue') },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior(to) {
    if (to.hash) return { el: to.hash, behavior: 'smooth', top: 70 }
    return { top: 0 }
  },
})

router.beforeEach(async (to) => {
  const store = usePlatformStore()
  await store.init() // restores a saved login before the first page decides who may see it
  const user = store.currentUser

  if (to.meta.guestOnly && user) return store.homeRoute(user)

  if (to.meta.role) {
    if (!user) return { name: 'login', query: { next: to.fullPath } }
    if (user.role !== to.meta.role) return store.homeRoute(user)
    if (to.meta.verifiedOnly && user.status !== 'VERIFIED') return store.homeRoute(user)
  }
  return true
})

export default router
