<script setup>
import { ref } from "vue";
import MonacoEditor from "@/components/MonacoEditor.vue";
import ConceptPanel from "@/components/ConceptPanel.vue";
import { useExplainer } from "@/composables/useExplainer";

const code = ref("");
const selectedLanguage = ref("python");
const { analyzing, result, conceptDetail, analyze, getConcept } =
  useExplainer();
const selectedConcept = ref(null);

async function handleAnalyze() {
  await analyze(code.value, selectedLanguage.value);
}

async function openConcept(concept) {
  selectedConcept.value = null;
  await getConcept(concept.name, selectedLanguage.value);
  selectedConcept.value = conceptDetail.value;
}
</script>

<template>
  <div class="explainer-view">
    <main class="explainer-main">
      <h1>🔍 Code Explainer</h1>
      <p>Paste any code and discover what programming concepts it uses.</p>
      <div class="toolbar">
        <select v-model="selectedLanguage" class="language-select">
          <option value="python">Python 3</option>
          <option value="java">Java 17</option>
        </select>
        <button
          @click="handleAnalyze"
          :disabled="analyzing"
          class="btn-primary"
        >
          {{ analyzing ? "Analyzing..." : "Analyze Code" }}
        </button>
      </div>
      <MonacoEditor
        v-model="code"
        :language="selectedLanguage"
        style="height: 300px"
      />

      <div class="explain-result" v-if="result">
        <p class="explanation">{{ result.explanation }}</p>
        <div class="concept-chips" v-if="result.concepts.length">
          <button
            v-for="c in result.concepts"
            :key="c.name"
            @click="openConcept(c)"
            class="concept-chip"
          >
            {{ c.name }}
          </button>
        </div>
        <p v-if="result.error" class="muted">{{ result.error }}</p>
      </div>
    </main>
    <ConceptPanel
      v-if="selectedConcept"
      :concept="selectedConcept"
      :language="selectedLanguage"
      @close="selectedConcept = null"
    />
  </div>
</template>

<style scoped>
.explainer-view {
  min-height: calc(100vh - 62px);
  display: flex;
  flex-direction: column;
}

.explainer-main {
  max-width: 800px;
  width: 100%;
  margin: 0 auto;
  padding: 2rem 1.5rem;
}

h1 {
  font-size: 2rem;
  margin-bottom: 0.5rem;
}

.explainer-main > p {
  color: var(--text-muted);
  margin-bottom: 1.5rem;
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

.btn-primary {
  background: var(--primary);
  color: white;
  border: none;
  padding: 0.5rem 1rem;
  border-radius: var(--radius);
  cursor: pointer;
  font-weight: 500;
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.explain-result {
  margin-top: 1.5rem;
  padding: 1.5rem;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius);
}

.explanation {
  margin-bottom: 1rem;
  line-height: 1.6;
}
</style>
