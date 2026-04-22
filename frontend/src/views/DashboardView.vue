<template>
  <div class="dashboard">
    <nav class="navbar">
      <div class="nav-brand">CodeLume</div>
      <div class="nav-links">
        <router-link to="/">Visualizer</router-link>
        <router-link to="/history">History</router-link>
        <button @click="logout" class="logout-btn">Logout</button>
      </div>
    </nav>

    <main class="main-content">
      <div class="left-panel">
        <div class="panel-header">
          <h2>Editor</h2>
          <div class="badge" v-if="complexity">Complexity: {{ complexity }}</div>
          <button @click="analyze" :disabled="analyzing" class="analyze-btn">
            {{ analyzing ? 'Analyzing...' : 'Visualize' }}
          </button>
        </div>
        
        <div class="editor-wrapper">
          <MonacoEditor 
            v-model="code" 
            ref="editorRef"
            @change="debouncedValidate"
          />
          <div v-if="syntaxError" class="syntax-error">
            Line {{ syntaxError.line }}: {{ syntaxError.error }}
          </div>
        </div>
      </div>

      <div class="right-panel">
        <div class="panel-header">
          <h2>Execution Visualizer</h2>
        </div>
        
        <div v-if="steps.length > 0">
          <ExecutionPlayback :steps="steps" @step-change="handleStepChange" />
        </div>
        
        <div v-else class="empty-visualizer">
          <div class="placeholder-icon">⚡</div>
          <h3>Ready to Visualize</h3>
          <p>Write some Python code and click the Visualize button to see it in action.</p>
        </div>

        <div v-if="aiExplanation" class="ai-box">
          <div class="ai-header">AI Insights</div>
          <div class="ai-body">{{ aiExplanation }}</div>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api'
import MonacoEditor from '@/components/MonacoEditor.vue'
import ExecutionPlayback from '@/components/ExecutionPlayback.vue'

const router = useRouter()
const code = ref("a = 5\nb = 10\nc = a + b\nprint(c)\n\nfor i in range(3):\n  print(f'Loop {i}')")
const steps = ref([])
const complexity = ref('')
const aiExplanation = ref('')
const analyzing = ref(false)
const syntaxError = ref(null)
const editorRef = ref(null)

let validateTimeout = null

const debouncedValidate = (val) => {
  clearTimeout(validateTimeout)
  validateTimeout = setTimeout(async () => {
    try {
      const { data } = await api.post('/code/validate', { code: val })
      if (!data.valid) {
        syntaxError.value = data
      } else {
        syntaxError.value = null
      }
    } catch (err) {
      console.error('Validation failed', err)
    }
  }, 500)
}

const analyze = async () => {
  analyzing.value = true
  steps.value = []
  complexity.value = ''
  aiExplanation.value = ''
  
  try {
    const { data } = await api.post('/code/analyze', { 
      code: code.value,
      ai_mode: true 
    })
    
    if (data.error) {
      alert(data.error)
    } else {
      steps.value = data.steps
      complexity.value = data.complexity
      aiExplanation.value = data.ai_explanation
    }
  } catch (err) {
    alert('Analysis failed. Please check your syntax.')
  } finally {
    analyzing.value = false
  }
}

const handleStepChange = (idx) => {
  const step = steps.value[idx]
  if (step && editorRef.value) {
    const monacoEditor = editorRef.value.getEditor()
    if (monacoEditor) {
      // Highlight current line (simplified)
      monacoEditor.revealLineInCenter(step.line)
      monacoEditor.setSelection({
        startLineNumber: step.line,
        startColumn: 1,
        endLineNumber: step.line,
        endColumn: 100
      })
    }
  }
}

const logout = () => {
  localStorage.removeItem('token')
  router.push({ name: 'login' })
}

onMounted(() => {
  debouncedValidate(code.value)
})
</script>

<style scoped>
.dashboard {
  height: 100vh;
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
  flex: 1;
  display: flex;
  padding: 1.5rem;
  gap: 1.5rem;
  overflow: hidden;
}

.left-panel, .right-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

h2 {
  font-size: 1.1rem;
  font-weight: 600;
  color: var(--text-muted);
}

.badge {
  background: var(--accent);
  color: white;
  padding: 0.25rem 0.75rem;
  border-radius: 20px;
  font-size: 0.8rem;
  font-weight: 600;
}

.analyze-btn {
  background: var(--primary);
  color: white;
  padding: 0.5rem 1.5rem;
}

.editor-wrapper {
  flex: 1;
  position: relative;
  display: flex;
  flex-direction: column;
}

.editor-wrapper :deep(.editor-container) {
  flex: 1;
}

.syntax-error {
  margin-top: 1rem;
  background: rgba(239, 68, 68, 0.1);
  border-top: 2px solid var(--error);
  padding: 0.75rem;
  color: var(--error);
  font-size: 0.85rem;
}

.empty-visualizer {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  background: var(--bg-soft);
  border-radius: var(--radius);
  border: 2px dashed var(--border);
  padding: 2rem;
}

.placeholder-icon {
  font-size: 3rem;
  margin-bottom: 1rem;
  opacity: 0.5;
}

.ai-box {
  margin-top: 1.5rem;
  background: linear-gradient(135deg, rgba(99, 102, 241, 0.1) 0%, rgba(139, 92, 246, 0.1) 100%);
  border: 1px solid var(--primary);
  border-radius: var(--radius);
  padding: 1rem;
}

.ai-header {
  font-size: 0.8rem;
  font-weight: 700;
  color: var(--primary);
  margin-bottom: 0.5rem;
  text-transform: uppercase;
}

.ai-body {
  font-size: 0.9rem;
  color: var(--text);
  line-height: 1.4;
}

.right-panel {
  overflow-y: auto;
  padding-right: 0.5rem;
}
</style>
