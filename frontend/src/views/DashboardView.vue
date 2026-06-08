<template>
  <div class="dashboard">
    <nav class="navbar">
      <div class="nav-brand">CodeLume</div>
      <div class="nav-links">
        <select
          v-model="selectedLanguage"
          @change="onLanguageChange"
          class="language-select"
          :disabled="analyzing"
        >
          <option
            v-for="lang in availableLanguages"
            :key="lang.id"
            :value="lang.id"
          >
            {{ lang.name }}
          </option>
        </select>
        <select
          v-if="selectedLanguage === 'python'"
          v-model="selectedExample"
          @change="loadExample"
          class="example-select"
        >
          <option value="">Load Example...</option>
          <option value="bubble">Bubble Sort</option>
          <option value="fibonacci">Fibonacci</option>
          <option value="factorial">Factorial Map</option>
          <option value="inputDemo">Input Demo</option>
        </select>
        <span class="connection-dot" :class="connectionDotClass" :title="connectionState"></span>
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

        <!-- Breakpoints bar — hidden by default, backend support kept intact -->
        <div class="breakpoints-bar" v-show="false">
          <span class="bp-label">Breakpoints:</span>
          <input
            v-model="breakpointInput"
            type="text"
            placeholder="e.g. 3, 7, 12"
            class="bp-input"
          />
        </div>
      </div>

      <div class="right-panel">
        <div class="panel-header">
          <h2>Execution Visualizer</h2>
        </div>

        <!-- Breakpoint paused banner -->
        <div v-if="pausedAtLine !== null" class="breakpoint-banner">
          <span>⏸ Paused at line {{ pausedAtLine }}</span>
          <button @click="resume" class="resume-btn">Resume ▶</button>
        </div>

        <!-- WebSocket error banner -->
        <div v-if="wsError" class="ws-error-banner">
          ❌ {{ wsError }}
        </div>
        
        <div v-if="steps.length > 0">
          <ExecutionPlayback :steps="steps" @step-change="handleStepChange" />
        </div>
        
        <div v-else class="empty-visualizer">
          <div class="placeholder-icon">⚡</div>
          <h3>Ready to Visualize</h3>
          <p>Write some code and click the Visualize button to see it in action.</p>
        </div>

        <div v-if="aiEnabled" class="ai-box">
          <div class="ai-header">AI Insights</div>
          <div class="ai-body" v-html="formattedAiExplanation"></div>
        </div>
      </div>
    </main>

    <!-- Input modal for input() calls -->
    <InputModal
      v-if="inputPrompt !== null"
      :prompt="inputPrompt"
      @submit="submitInput"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api'
import MonacoEditor from '@/components/MonacoEditor.vue'
import ExecutionPlayback from '@/components/ExecutionPlayback.vue'
import InputModal from '@/components/InputModal.vue'
import { useWebSocketAnalyzer } from '@/composables/useWebSocketAnalyzer'
import * as monaco from 'monaco-editor'
import { marked } from 'marked'

const router = useRouter()

// WebSocket composable
const {
  steps, complexity, analyzing, connectionState,
  inputPrompt, pausedAtLine, error: wsError,
  startAnalysis, submitInput, resume, disconnect, loadSnapshot
} = useWebSocketAnalyzer()

// Local-only refs
const code = ref('')
const aiExplanation = ref('')
const formattedAiExplanation = computed(() => {
  if (!aiExplanation.value) return 'AI insights will appear here once integrated.'
  return marked.parse(aiExplanation.value)
})
const syntaxError = ref(null)
const editorRef = ref(null)
const selectedExample = ref('')
const aiEnabled = ref(false)
const theme = ref(localStorage.getItem('theme') || 'light')
const breakpointInput = ref('')
const availableLanguages = ref([])
const selectedLanguage = ref('python')

const toggleTheme = () => {
  theme.value = theme.value === 'light' ? 'dark' : 'light'
  localStorage.setItem('theme', theme.value)
  document.documentElement.setAttribute('data-theme', theme.value)
}

// Derive breakpoint set from the comma-separated input
const editorBreakpoints = computed(() => {
  return new Set(
    breakpointInput.value
      .split(',')
      .map(s => parseInt(s.trim()))
      .filter(n => !isNaN(n) && n > 0)
  )
})

// Connection status dot color
const connectionDotClass = computed(() => {
  switch (connectionState.value) {
    case 'running': return 'dot-green'
    case 'paused_input':
    case 'paused_breakpoint': return 'dot-yellow'
    case 'error': return 'dot-red'
    default: return 'dot-gray'
  }
})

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

print(factorial(5))`,
  inputDemo: `name = input("What is your name? ")
age = input("How old are you? ")
print(f"Hello {name}, you are {age} years old!")`
}

const loadLanguages = async () => {
  try {
    const { data } = await api.get('/code/languages')
    availableLanguages.value = data
    if (!availableLanguages.value.find(l => l.id === selectedLanguage.value)) {
      selectedLanguage.value = availableLanguages.value[0]?.id || 'python'
    }
    updateEditorLanguage(selectedLanguage.value)
  } catch (err) {
    console.error('Failed to load languages', err)
    availableLanguages.value = [{ id: 'python', name: 'Python 3', monaco_language: 'python' }]
    updateEditorLanguage(selectedLanguage.value)
  }
}

const updateEditorLanguage = (langId) => {
  const monacoEditor = editorRef.value?.getEditor()
  if (monacoEditor && monaco) {
    const model = monacoEditor.getModel()
    const langMeta = availableLanguages.value.find(l => l.id === langId)
    const monacoLang = langMeta?.monaco_language || langId
    if (model) {
      monaco.editor.setModelLanguage(model, monacoLang)
    }
  }
}

const onLanguageChange = () => {
  updateEditorLanguage(selectedLanguage.value)
  steps.value = []
  complexity.value = ''
  aiExplanation.value = ''
  syntaxError.value = null
  selectedExample.value = ''

  const monacoEditor = editorRef.value?.getEditor()
  if (monacoEditor && typeof monaco !== 'undefined') {
    monaco.editor.setModelMarkers(monacoEditor.getModel(), 'owner', [])
  }

  const lang = availableLanguages.value.find(l => l.id === selectedLanguage.value)
  if (lang?.default_code) {
    code.value = lang.default_code
  }
  debouncedValidate(code.value)
}

const loadExample = () => {
  if (selectedExample.value && examples[selectedExample.value]) {
    code.value = examples[selectedExample.value]
    // Reset trace state so stale results from previous run are not shown
    aiExplanation.value = ''
    syntaxError.value = null
    breakpointInput.value = ''
    selectedExample.value = ''  // reset dropdown to placeholder
  }
}

let validateTimeout = null

const debouncedValidate = (val) => {
  clearTimeout(validateTimeout)
  validateTimeout = setTimeout(async () => {
    try {
      const { data } = await api.post('/code/validate', {
        code: val,
        language: selectedLanguage.value,
      })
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
  // Clear previous state
  aiExplanation.value = ''
  syntaxError.value = null
  const monacoEditor = editorRef.value?.getEditor()
  if (monacoEditor && typeof monaco !== 'undefined') {
    monaco.editor.setModelMarkers(monacoEditor.getModel(), 'owner', [])
  }

  // Parse breakpoint input
  const bp = Array.from(editorBreakpoints.value)

  // Run via WebSocket — steps stream in real-time
  await startAnalysis(code.value, bp, selectedLanguage.value, aiEnabled.value)

  // Fetch AI Insights if enabled and execution succeeded
  if (aiEnabled.value && !wsError.value) {
    aiExplanation.value = 'Generating AI explanation... (this may take a few seconds)'
    try {
      const { data } = await api.post('/code/ai-explain', {
        code: code.value,
        language: selectedLanguage.value,
        ai_mode: true
      })
      if (data.explanation) {
        aiExplanation.value = data.explanation
      } else {
        aiExplanation.value = 'AI could not generate an explanation. Ensure your provider is correctly configured.'
      }
    } catch (e) {
      aiExplanation.value = 'Error fetching AI explanation: ' + (e.response?.data?.detail || e.message)
    }
  }
}

const handleStepChange = (idx) => {
  const step = steps.value[idx]
  if (step && editorRef.value) {
    const monacoEditor = editorRef.value.getEditor()
    if (monacoEditor) {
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
  disconnect()
  localStorage.removeItem('token')
  router.push({ name: 'login' })
}

onMounted(async () => {
  const pendingRaw = localStorage.getItem('pending_analysis')
  let pendingItem = null
  if (pendingRaw) {
    localStorage.removeItem('pending_analysis')
    try {
      pendingItem = JSON.parse(pendingRaw)
    } catch (e) {
      console.error('Failed to load pending analysis', e)
    }
  }

  await loadLanguages()

  if (pendingItem) {
    if (pendingItem.language) {
      selectedLanguage.value = pendingItem.language
      updateEditorLanguage(selectedLanguage.value)
    }
    code.value = pendingItem.code ?? code.value
    loadSnapshot(pendingItem.trace_json || [], pendingItem.complexity || '')
  } else {
    const lang = availableLanguages.value.find(l => l.id === selectedLanguage.value)
    if (lang?.default_code) {
      code.value = lang.default_code
    }
  }

  debouncedValidate(code.value)
})

onBeforeUnmount(() => {
  disconnect()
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

/* ── Connection indicator ── */
.connection-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  display: inline-block;
  transition: background 0.3s;
}
.dot-gray   { background: #6b7280; }
.dot-green  { background: #22c55e; box-shadow: 0 0 6px #22c55e; }
.dot-yellow { background: #eab308; box-shadow: 0 0 6px #eab308; }
.dot-red    { background: #ef4444; box-shadow: 0 0 6px #ef4444; }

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

.language-select {
  background: var(--bg-soft);
  color: var(--primary);
  border: 1px solid var(--primary);
  border-radius: var(--radius);
  padding: 0.4rem 0.8rem;
  outline: none;
  font-weight: 600;
  cursor: pointer;
}

.language-select:disabled {
  opacity: 0.5;
  cursor: not-allowed;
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

/* ── Breakpoints bar ── */
.breakpoints-bar {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-top: 0.75rem;
  padding: 0.5rem 0.75rem;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius);
}

.bp-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-muted);
  white-space: nowrap;
}

.bp-input {
  flex: 1;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 4px;
  color: var(--text);
  padding: 0.35rem 0.6rem;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.85rem;
  outline: none;
}

.bp-input:focus {
  border-color: var(--primary);
}

/* ── Breakpoint banner ── */
.breakpoint-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: rgba(245, 158, 11, 0.1);
  border: 1px solid var(--warning);
  border-radius: var(--radius);
  padding: 0.6rem 1rem;
  margin-bottom: 1rem;
  color: var(--warning);
  font-weight: 600;
  font-size: 0.9rem;
}

.resume-btn {
  background: var(--warning);
  color: white;
  border: none;
  padding: 0.3rem 0.8rem;
  border-radius: var(--radius);
  font-weight: 600;
  font-size: 0.85rem;
  cursor: pointer;
}

.resume-btn:hover {
  filter: brightness(1.1);
}

/* ── Error banner ── */
.ws-error-banner {
  background: rgba(239, 68, 68, 0.1);
  border: 1px solid var(--error);
  border-radius: var(--radius);
  padding: 0.75rem 1rem;
  margin-bottom: 1rem;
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

.ai-body h3 {
  font-size: 1.05rem;
  font-weight: 600;
  margin-top: 1.2rem;
  margin-bottom: 0.5rem;
  color: var(--primary);
}
.ai-body h3:first-child {
  margin-top: 0;
}

.ai-body p {
  margin-bottom: 0.8em;
}

.ai-body ul, .ai-body ol {
  padding-left: 1.5rem;
  margin-bottom: 1rem;
}

.ai-body li {
  margin-bottom: 0.3rem;
}

.ai-body strong {
  font-weight: 600;
  color: var(--primary);
}

.right-panel {
  overflow-y: auto;
  padding-right: 0.5rem;
}
</style>
