import { ref } from 'vue'
import api from '@/api'

export function useCompiler() {
  const running = ref(false)
  const output = ref(null)
  const error = ref(null)

  async function run(code, language, stdin = '') {
    running.value = true
    output.value = null
    error.value = null
    try {
      const { data } = await api.post('/compiler/run', { code, language, stdin })
      output.value = data
      return data
    } catch (e) {
      error.value = e.message
      return null
    } finally {
      running.value = false
    }
  }

  async function check(code, language, expectedOutput) {
    try {
      const { data } = await api.post('/compiler/check', { code, language, expected_output: expectedOutput })
      return data
    } catch (e) {
      throw e
    }
  }

  return { running, output, error, run, check }
}
