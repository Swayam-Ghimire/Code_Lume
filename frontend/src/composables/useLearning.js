import { ref } from 'vue'
import api from '@/api'

export function useLearning() {
  const loading = ref(false)
  const error = ref(null)

  async function getModules() {
    loading.value = true
    try {
      const { data } = await api.get('/learn/modules')
      return data
    } catch (e) {
      error.value = e.message
      return []
    } finally {
      loading.value = false
    }
  }

  async function getPhases(languageSlug) {
    const { data } = await api.get(`/learn/modules/${languageSlug}/phases`)
    return data
  }

  async function getTopics(phaseId) {
    const { data } = await api.get(`/learn/phases/${phaseId}/topics`)
    return data
  }

  async function getTopic(slug) {
    const { data } = await api.get(`/learn/topics/${slug}`)
    return data
  }

  async function markComplete(slug) {
    const { data } = await api.post(`/learn/topics/${slug}/complete`)
    return data
  }

  async function unmarkComplete(slug) {
    const { data } = await api.delete(`/learn/topics/${slug}/complete`)
    return data
  }

  async function getProgress() {
    const { data } = await api.get('/learn/progress')
    return data
  }

  return { loading, error, getModules, getPhases, getTopics, getTopic, markComplete, unmarkComplete, getProgress }
}
