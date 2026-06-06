import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'home',
      component: () => import('@/views/DashboardView.vue'),
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
    },
    {
      path: '/register',
      name: 'register',
      component: () => import('@/views/RegisterView.vue'),
    },
    {
      path: '/history',
      name: 'history',
      component: () => import('@/views/HistoryView.vue'),
    },
  ],
})

// Check if the JWT token is expired
function isTokenExpired(token) {
  if (!token) return true
  try {
    const payload = JSON.parse(atob(token.split('.')[1]))
    const now = Math.floor(Date.now() / 1000)
    return payload.exp < now
  } catch (e) {
    return true // If decoding fails, assume invalid/expired
  }
}

// Navigation guard
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  const requiresAuth = to.name !== 'login' && to.name !== 'register'

  if (requiresAuth) {
    if (!token || isTokenExpired(token)) {
      if (token) localStorage.removeItem('token') // Clean up expired token
      next({ name: 'login' })
    } else {
      next()
    }
  } else {
    // If navigating to login/register while already validly logged in, skip to dashboard
    if (token && !isTokenExpired(token)) {
      next({ name: 'home' })
    } else {
      next()
    }
  }
})

export default router
