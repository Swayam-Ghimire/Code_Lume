import { ref } from 'vue'
import api from '@/api'

export function useExplainer() {
  const analyzing = ref(false)
  const result = ref(null)
  const conceptDetail = ref(null)

  async function analyze(code, language) {
    analyzing.value = true
    result.value = null
    try {
      const { data } = await api.post('/explainer/analyze', { code, language })
      result.value = data
      return data
    } finally {
      analyzing.value = false
    }
  }

  async function getConcept(name, language) {
    const { data } = await api.get(`/explainer/concept/${encodeURIComponent(name)}`, {
      params: { language }
    })
    conceptDetail.value = data
    return data
  }

  return { analyzing, result, conceptDetail, analyze, getConcept }
}
