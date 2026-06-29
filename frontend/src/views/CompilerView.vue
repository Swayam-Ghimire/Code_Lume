<script setup>
import { ref } from "vue";
import MonacoEditor from "@/components/MonacoEditor.vue";
import ExecutionPlayback from "@/components/ExecutionPlayback.vue";
import ConceptPanel from "@/components/ConceptPanel.vue";
import { useWebSocketAnalyzer } from "@/composables/useWebSocketAnalyzer";
import { useCompiler } from "@/composables/useCompiler";
import { useExplainer } from "@/composables/useExplainer";

const code = ref('# Write code here\nprint("Hello, World!")');
const selectedLanguage = ref("python");

const { steps, complexity, analyzing, startAnalysis } = useWebSocketAnalyzer();
const { running, output, run } = useCompiler();
const {
  analyzing: explaining,
  result: explainResult,
  conceptDetail,
  analyze,
  getConcept,
} = useExplainer();

const mode = ref("idle");
const selectedConcept = ref(null);

async function handleRun() {
  mode.value = "run";
  await run(code.value, selectedLanguage.value);
}

async function handleVisualize() {
  mode.value = "visualize";
  await startAnalysis(code.value, [], selectedLanguage.value);
}

async function handleExplain() {
  mode.value = "explain";
  await analyze(code.value, selectedLanguage.value);
}

async function openConcept(concept) {
  selectedConcept.value = null;
  await getConcept(concept.name, selectedLanguage.value);
  selectedConcept.value = conceptDetail.value;
}
</script>

<template>
  <div class="compiler-view">
    <div class="compiler-layout">
      <div class="editor-panel">
        <div class="toolbar">
          <select v-model="selectedLanguage" class="language-select">
            <option value="python">Python 3</option>
            <option value="java">Java 17</option>
          </select>
          <button @click="handleRun" :disabled="running" class="btn-run">
            {{ running ? "Running..." : "▶ Run" }}
          </button>
          <button
            @click="handleVisualize"
            :disabled="analyzing"
            class="btn-visualize"
          >
            {{ analyzing ? "Visualizing..." : "⚙ Visualize" }}
          </button>
          <button
            @click="handleExplain"
            :disabled="explaining"
            class="btn-explain"
          >
            {{ explaining ? "Analyzing..." : "🔍 Explain" }}
          </button>
        </div>
        <MonacoEditor
          v-model="code"
          :language="selectedLanguage"
          style="height: 400px"
        />
      </div>

      <div class="output-panel">
        <!-- Run output -->
        <div v-if="mode === 'run' && output">
          <h3>Output</h3>
          <pre class="stdout">{{ output.stdout || "(no output)" }}</pre>
          <pre class="stderr" v-if="output.stderr">{{ output.stderr }}</pre>
          <p v-if="output.timed_out" class="error">⏱ Execution timed out.</p>
          <p v-if="output.compile_error" class="error">🔨 Compilation error.</p>
        </div>

        <!-- Visualize output -->
        <ExecutionPlayback
          v-if="mode === 'visualize' && steps.length"
          :steps="steps"
          :complexity="complexity"
          :language="selectedLanguage"
        />

        <!-- Explain output -->
        <div v-if="mode === 'explain' && explainResult">
          <h3>Explanation</h3>
          <p>{{ explainResult.explanation }}</p>
          <div class="concept-chips" v-if="explainResult.concepts.length">
            <button
              v-for="concept in explainResult.concepts"
              :key="concept.name"
              @click="openConcept(concept)"
              class="concept-chip"
            >
              {{ concept.name }}
            </button>
          </div>
          <p v-if="explainResult.error" class="error">
            {{ explainResult.error }}
          </p>
        </div>
      </div>
    </div>

    <ConceptPanel
      v-if="selectedConcept"
      :concept="selectedConcept"
      :language="selectedLanguage"
      @close="selectedConcept = null"
    />
  </div>
</template>

<style scoped>
.compiler-view {
  min-height: calc(100vh - 62px);
  display: flex;
  flex-direction: column;
}

.compiler-layout {
  flex: 1;
  display: flex;
  padding: 1.5rem;
  gap: 1.5rem;
  overflow: hidden;
}

.editor-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.toolbar {
  display: flex;
  gap: 0.75rem;
  margin-bottom: 1rem;
  align-items: center;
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

.output-panel {
  flex: 1;
  overflow-y: auto;
  padding: 1rem;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius);
}

.output-panel h3 {
  margin-bottom: 0.75rem;
  color: var(--text);
}

.stdout {
  background: var(--bg);
  padding: 1rem;
  border-radius: 8px;
  font-family: "JetBrains Mono", monospace;
  font-size: 0.9rem;
  white-space: pre-wrap;
  margin-bottom: 0.5rem;
}

.stderr {
  background: rgba(239, 68, 68, 0.05);
  padding: 1rem;
  border-radius: 8px;
  font-family: "JetBrains Mono", monospace;
  font-size: 0.9rem;
  color: var(--error);
  white-space: pre-wrap;
}

@media (max-width: 768px) {
  .compiler-layout {
    flex-direction: column;
  }
}
</style>
