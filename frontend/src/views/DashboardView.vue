<template>
  <div class="dashboard">
    <nav class="navbar">
      <div class="nav-brand">CodeLume</div>
      <div class="nav-links">
        <select v-model="selectedExample" @change="loadExample" class="example-select">
          <option value="">Load Example...</option>
          <option value="bubble">Bubble Sort</option>
          <option value="fibonacci">Fibonacci</option>
          <option value="factorial">Factorial Map</option>
        </select>
        <button @click="toggleTheme" class="theme-btn">{{ theme === 'light' ? '🌙' : '☀️' }}</button>
        <label class="ai-toggle" :class="{ active: aiEnabled }">
          <input type="checkbox" v-model="aiEnabled" />
          <span class="toggle-track">
            <span class="toggle-thumb"></span>
          </span>
          <span class="toggle-label">AI Insights</span>
        </label>
        <router-link to="/">Visualizer</router-link>
        <router-link to="/history">History</router-link>
        <button @click="logout" class="logout-btn">Logout</button>
      </div>
    </nav>

    <main class="main-content">
      <div class="left-panel">
        <div class="panel-header">
          <h2>Editor</h2>
          <div class="badge" :class="'complexity-' + (complexity.replace(/[^a-zA-Z1]/g, '') || 'default').toLowerCase()" v-if="complexity">
            Complexity: {{ complexity }}
          </div>
          <button @click="analyze" :disabled="analyzing" class="analyze-btn">
            {{ analyzing ? 'Analyzing...' : 'Visualize' }}
          </button>
        </div>
        
        <div class="editor-wrapper">
          <MonacoEditor 
            v-model="code" 
            ref="editorRef"
            :theme="theme"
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
import * as monaco from 'monaco-editor'

const router = useRouter()
const code = ref("a = 5\nb = 10\nc = a + b\nprint(c)\n\nfor i in range(3):\n  print(f'Loop {i}')")
const steps = ref([])
const complexity = ref('')
const aiExplanation = ref('')
const analyzing = ref(false)
const syntaxError = ref(null)
const editorRef = ref(null)
const selectedExample = ref('')
const aiEnabled = ref(false)
const theme = ref(localStorage.getItem('theme') || 'light')

const toggleTheme = () => {
  theme.value = theme.value === 'light' ? 'dark' : 'light'
  localStorage.setItem('theme', theme.value)
  document.documentElement.setAttribute('data-theme', theme.value)
}

const examples = {
  bubble: `def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr

# Test the function
numbers = [64, 34, 25, 12, 22, 11, 90]
print(bubble_sort(numbers))`,
  fibonacci: `def fib(n):
    if n <= 1:
        return n
    return fib(n-1) + fib(n-2)

# Calculate 5th fibonacci
print(fib(5))`,
  factorial: `def factorial(n):
    if n == 0:
        return 1
    return n * factorial(n-1)

print(factorial(5))`
}

const loadExample = () => {
  if (selectedExample.value && examples[selectedExample.value]) {
    code.value = examples[selectedExample.value]
    steps.value = []
    complexity.value = ''
    aiExplanation.value = ''
    syntaxError.value = null
  }
}

let validateTimeout = null

const debouncedValidate = (val) => {
  clearTimeout(validateTimeout)
  validateTimeout = setTimeout(async () => {
    try {
      const { data } = await api.post('/code/validate', { code: val })
      const monacoEditor = editorRef.value?.getEditor()
      if (!data.valid) {
        syntaxError.value = data
        if (monacoEditor && typeof monaco !== 'undefined') {
           const model = monacoEditor.getModel()
           monaco.editor.setModelMarkers(model, "owner", [{
              startLineNumber: data.line || 1,
              startColumn: data.col || 1,
              endLineNumber: data.line || 1,
              endColumn: 100,
              message: data.error,
              severity: monaco.MarkerSeverity.Error
           }])
        }
      } else {
        syntaxError.value = null
        if (monacoEditor && typeof monaco !== 'undefined') {
           monaco.editor.setModelMarkers(monacoEditor.getModel(), "owner", [])
        }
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

  // Clear editor markers before a new analysis
  const monacoEditor = editorRef.value?.getEditor()
  if (monacoEditor && typeof monaco !== 'undefined') {
    monaco.editor.setModelMarkers(monacoEditor.getModel(), 'owner', [])
  }
  syntaxError.value = null
  
  try {
    const { data } = await api.post('/code/analyze', { 
      code: code.value,
      ai_mode: aiEnabled.value 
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
  // Check if we were redirected from the History page with a pending analysis
  const pending = localStorage.getItem('pending_analysis')
  if (pending) {
    localStorage.removeItem('pending_analysis')
    try {
      const item = JSON.parse(pending)
      code.value = item.code
      steps.value = item.trace_json || []
      complexity.value = item.complexity || ''
      aiExplanation.value = ''
    } catch (e) {
      console.error('Failed to load pending analysis', e)
    }
  }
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
  color: white;
  padding: 0.25rem 0.75rem;
  border-radius: 20px;
  font-size: 0.8rem;
  font-weight: 600;
}

.complexity-o1 { background: var(--success); }
.complexity-ologn { background: var(--success); }
.complexity-on { background: var(--warning); }
.complexity-onlogn { background: var(--warning); filter: brightness(0.9); }
.complexity-on2, .complexity-on3, .complexity-o2n { background: var(--error); }
.complexity-default { background: var(--accent); }

.analyze-btn {
  background: var(--primary);
  color: white;
  padding: 0.5rem 1.5rem;
}

.example-select {
  background: var(--bg-soft);
  color: var(--text);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 0.4rem;
  outline: none;
}

.theme-btn {
  background: transparent;
  padding: 0.2rem 0.5rem;
  font-size: 1.2rem;
  border: 1px solid var(--border);
}

.ai-toggle {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
  user-select: none;
}

.ai-toggle input {
  display: none;
}

.toggle-track {
  width: 36px;
  height: 20px;
  background: var(--border);
  border-radius: 10px;
  position: relative;
  transition: background 0.2s;
}

.ai-toggle.active .toggle-track {
  background: var(--primary);
}

.toggle-thumb {
  position: absolute;
  top: 3px;
  left: 3px;
  width: 14px;
  height: 14px;
  background: white;
  border-radius: 50%;
  transition: left 0.2s;
}

.ai-toggle.active .toggle-thumb {
  left: 19px;
}

.toggle-label {
  font-size: 0.85rem;
  color: var(--text-muted);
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
