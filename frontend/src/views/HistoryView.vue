<template>
  <div class="history-page">
    <nav class="navbar">
      <div class="nav-brand">CodeLume</div>
      <div class="nav-links">
        <router-link to="/">Visualizer</router-link>
        <router-link to="/history">History</router-link>
        <button @click="logout" class="logout-btn">Logout</button>
      </div>
    </nav>

    <main class="main-content">
      <div class="header">
        <h1>Analysis History</h1>
        <p>Your previous code visualizations</p>
      </div>

      <div v-if="loading" class="loading">Loading history...</div>
      
      <div v-else-if="history.length === 0" class="empty-history">
        <h3>No history found</h3>
        <p>Start by visualizing some code in the dashboard.</p>
        <router-link to="/" class="back-btn">Go to Dashboard</router-link>
      </div>

      <div v-else class="history-grid">
        <div v-for="item in history" :key="item.id" class="history-card">
          <div class="card-header">
            <span class="complexity">{{ item.complexity }}</span>
            <span class="date">{{ formatDate(item.created_at) }}</span>
          </div>
          <div class="code-preview">
            <code>{{ truncateCode(item.code) }}</code>
          </div>
          <div class="card-footer">
            <button @click="loadAnalysis(item)">View Visualization</button>
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api'

const router = useRouter()
const history = ref([])
const loading = ref(true)

const fetchHistory = async () => {
  try {
    const { data } = await api.get('/code/analyses')
    history.value = data
  } catch (err) {
    console.error('Failed to fetch history', err)
  } finally {
    loading.value = false
  }
}

const formatDate = (dateStr) => {
  return new Date(dateStr).toLocaleDateString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

const truncateCode = (code) => {
  return code.length > 100 ? code.substring(0, 100) + '...' : code
}

const loadAnalysis = (item) => {
  // Pass the state to dashboard (simplified for now)
  localStorage.setItem('pending_analysis', JSON.stringify(item))
  router.push({ name: 'home' })
}

const logout = () => {
  localStorage.removeItem('token')
  router.push({ name: 'login' })
}

onMounted(fetchHistory)
</script>

<style scoped>
.history-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.navbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem 2rem;
  background: var(--bg-soft);
  border-bottom: 1px solid var(--border);
}

.nav-brand {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--primary);
}

.nav-links {
  display: flex;
  gap: 1.5rem;
  align-items: center;
}

.nav-links a {
  color: var(--text-muted);
  text-decoration: none;
  font-weight: 500;
}

.nav-links a.router-link-active {
  color: var(--primary);
}

.logout-btn {
  background: transparent;
  color: var(--text-muted);
  font-size: 0.9rem;
}

.main-content {
  max-width: 1000px;
  width: 100%;
  margin: 0 auto;
  padding: 3rem 1.5rem;
}

.header {
  margin-bottom: 2rem;
}

h1 {
  font-size: 2rem;
  margin-bottom: 0.5rem;
}

.header p {
  color: var(--text-muted);
}

.loading, .empty-history {
  text-align: center;
  padding: 4rem;
  background: var(--bg-soft);
  border-radius: var(--radius);
  border: 1px solid var(--border);
}

.history-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 1.5rem;
}

.history-card {
  background: var(--bg-soft);
  border-radius: var(--radius);
  border: 1px solid var(--border);
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  transition: transform 0.2s ease;
}

.history-card:hover {
  transform: translateY(-4px);
  border-color: var(--primary);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 1rem;
}

.complexity {
  background: var(--accent);
  color: white;
  padding: 0.2rem 0.6rem;
  border-radius: 4px;
  font-size: 0.75rem;
  font-weight: 700;
}

.date {
  color: var(--text-muted);
  font-size: 0.75rem;
}

.code-preview {
  background: var(--bg);
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1.5rem;
  flex: 1;
  overflow: hidden;
}

code {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.85rem;
  color: var(--text-muted);
  white-space: pre-wrap;
}

button {
  width: 100%;
  padding: 0.6rem;
  background: var(--bg);
  border: 1px solid var(--border);
  color: var(--text);
  font-size: 0.9rem;
}

button:hover {
  border-color: var(--primary);
  background: rgba(99, 102, 241, 0.05);
}

.back-btn {
  display: inline-block;
  margin-top: 1rem;
  color: var(--primary);
  text-decoration: none;
  font-weight: 600;
}
</style>
