import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'landing', component: () => import('@/views/LandingView.vue') },
  { path: '/home', name: 'home', component: () => import('@/views/HomeView.vue'), meta: { requiresAuth: true } },
  { path: '/learn/:language', component: () => import('@/views/ModuleView.vue'), meta: { requiresAuth: true } },
  { path: '/learn/:language/:phase', component: () => import('@/views/PhaseView.vue'), meta: { requiresAuth: true } },
  { path: '/learn/:language/:phase/:slug', component: () => import('@/views/TopicView.vue'), meta: { requiresAuth: true } },
  { path: '/compiler', component: () => import('@/views/CompilerView.vue'), meta: { requiresAuth: true } },
  { path: '/explainer', component: () => import('@/views/ExplainerView.vue'), meta: { requiresAuth: true } },
  { path: '/progress', component: () => import('@/views/ProgressView.vue'), meta: { requiresAuth: true } },
  { path: '/visualizer', name: 'dashboard', component: () => import('@/views/DashboardView.vue'), meta: { requiresAuth: true } },
  { path: '/history', component: () => import('@/views/HistoryView.vue'), meta: { requiresAuth: true } },
  { path: '/login', name: 'login', component: () => import('@/views/LoginView.vue') },
  { path: '/register', name: 'register', component: () => import('@/views/RegisterView.vue') },
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach((to, _, next) => {
  const isAuthenticated = !!localStorage.getItem('token')
  if (to.meta.requiresAuth && !isAuthenticated) {
    next({ name: 'login' })
  } else if ((to.name === 'login' || to.name === 'register') && isAuthenticated) {
    next({ name: 'home' })
  } else {
    next()
  }
})

export default router
