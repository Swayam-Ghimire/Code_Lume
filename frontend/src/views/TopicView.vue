<script setup>
import { ref, computed, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import { marked } from "marked";
import api from "@/api";
import MonacoEditor from "@/components/MonacoEditor.vue";
import ExecutionPlayback from "@/components/ExecutionPlayback.vue";
import { useWebSocketAnalyzer } from "@/composables/useWebSocketAnalyzer";
import { useLearning } from "@/composables/useLearning";
import { useCompiler } from "@/composables/useCompiler";

const route = useRoute();
const router = useRouter();
const { getTopic, markComplete } = useLearning();
const { check } = useCompiler();
const {
  steps,
  complexity,
  analyzing,
  error: wsError,
  startAnalysis,
  loadSnapshot,
} = useWebSocketAnalyzer();

const topic = ref(null);
const language = route.params.language;

const liveSteps = ref([]);
const liveComplexity = ref("");
const liveRunning = ref(false);

const quizAnswer = ref("");
const quizResult = ref(null);

const challengeCode = ref("");
const challengeResult = ref(null);
const challengePassed = ref(false);

const isCompleted = ref(false);
const isLoggedIn = ref(!!localStorage.getItem("token"));
const checking = ref(false);
const checkError = ref(null);
const showHint = ref(false);

const renderedContent = computed(() =>
  topic.value?.content ? marked.parse(topic.value.content) : "",
);

onMounted(async () => {
  topic.value = await getTopic(route.params.slug);
  isCompleted.value = topic.value?.is_completed ?? false;
  if (topic.value?.challenge_start) {
    challengeCode.value = topic.value.challenge_start;
  }
});

async function runLiveExample() {
  if (!topic.value?.live_example) return;
  liveRunning.value = true;
  liveSteps.value = [];
  try {
    const { data } = await api.post("/code/analyze", {
      code: topic.value.live_example,
      language,
      ai_mode: false,
    });
    liveSteps.value = data.steps;
    liveComplexity.value = data.complexity;
  } finally {
    liveRunning.value = false;
  }
}

function checkQuiz() {
  const correct =
    quizAnswer.value.trim().toLowerCase() ===
    (topic.value?.quiz_answer ?? "").trim().toLowerCase();
  quizResult.value = correct ? "correct" : "incorrect";
}

async function checkChallenge() {
  challengeResult.value = null;
  checkError.value = null;
  checking.value = true;
  try {
    const result = await check(
      challengeCode.value,
      language,
      topic.value.challenge_out,
    );
    challengeResult.value = result;
    if (result?.passed) challengePassed.value = true;
  } catch (e) {
    // 503 = execution engine unavailable
    if (e.response?.status === 503) {
      checkError.value = e.response?.data?.detail ||
        "Execution engine is unavailable. Make sure the Piston service is running (docker compose up -d).";
    } else {
      checkError.value =
        e.response?.data?.detail ||
        e.message ||
        "Could not reach the compiler. Is the backend running?";
    }
  } finally {
    checking.value = false;
  }
}

async function visualizeChallenge() {
  await startAnalysis(challengeCode.value, [], language);
}

async function completeTopic() {
  if (!isLoggedIn.value) {
    router.push({ name: "login" });
    return;
  }
  await markComplete(route.params.slug);
  isCompleted.value = true;
}
</script>

<template>
  <div class="topic-view" v-if="topic">
    <main class="topic-main">
      <div class="breadcrumb">
        <router-link to="/home">Home</router-link> /
        <router-link :to="`/learn/${language}`">{{ language }}</router-link> /
        <router-link :to="`/learn/${language}/${route.params.phase}`">{{
          route.params.phase
        }}</router-link>
        /
        {{ topic.title }}
      </div>

      <h1>
        {{ topic.title }}
        <span class="completed-badge" v-if="isCompleted">Done</span>
      </h1>

      <!-- Theory -->
      <div class="content" v-html="renderedContent"></div>

      <!-- Syntax example -->
      <div class="syntax-block" v-if="topic.syntax_example">
        <pre><code>{{ topic.syntax_example }}</code></pre>
      </div>

      <!-- Live Example -->
      <section class="live-section" v-if="topic.live_example">
        <h2>▶ Live Example</h2>
        <p>Watch this code execute step by step.</p>
        <pre class="live-code"><code>{{ topic.live_example }}</code></pre>
        <button
          @click="runLiveExample"
          :disabled="liveRunning"
          class="btn-primary"
        >
          {{ liveRunning ? "Running..." : "Run Visualizer" }}
        </button>
        <ExecutionPlayback
          v-if="liveSteps.length"
          :steps="liveSteps"
          :complexity="liveComplexity"
          :language="language"
        />
      </section>

      <!-- Quiz -->
      <section class="quiz-section" v-if="topic.quiz_code">
        <h2>Predict the Output</h2>
        <pre class="quiz-code"><code>{{ topic.quiz_code }}</code></pre>
        <div class="quiz-input">
          <input
            v-model="quizAnswer"
            placeholder="What does this print?"
            @keyup.enter="checkQuiz"
          />
          <button @click="checkQuiz" class="btn-primary">Check</button>
        </div>
        <p v-if="quizResult === 'correct'" class="success">Correct!</p>
        <p v-if="quizResult === 'incorrect'" class="error">
          Not quite. Expected: <code>{{ topic.quiz_answer }}</code>
        </p>
      </section>

      <!-- Challenge -->
      <section class="challenge-section" v-if="topic.challenge_desc">
        <h2>Challenge</h2>
        <p>{{ topic.challenge_desc }}</p>
        <MonacoEditor
          v-model="challengeCode"
          :language="language"
          style="height: 200px; margin-bottom: 1rem"
        />
        <div class="challenge-actions">
          <button
            @click="checkChallenge"
            class="btn-primary"
            :disabled="checking || !topic.challenge_out"
          >
            {{ checking ? "Checking..." : "Check Answer" }}
          </button>
          <button
            @click="visualizeChallenge"
            class="btn-secondary"
            :disabled="analyzing"
          >
            {{ analyzing ? "Visualizing..." : "Visualize" }}
          </button>
          <button
            v-if="topic.challenge_out"
            @click="showHint = !showHint"
            class="btn-hint"
          >
            {{ showHint ? "Hide Hint" : "Show Hint" }}
          </button>
        </div>

        <!-- Hint box -->
        <div v-if="showHint && topic.challenge_out" class="hint-box">
          <div class="hint-label">Expected output</div>
          <pre class="hint-output"><code>{{ topic.challenge_out }}</code></pre>
        </div>

        <!-- Compiler / network error -->
        <p v-if="checkError" class="error check-error">
          ⚠️ {{ checkError }}
        </p>

        <!-- Visualizer WebSocket error -->
        <p v-if="wsError" class="error check-error">
          Visualizer: {{ wsError }}
        </p>

        <p v-if="challengeResult?.passed" class="success">
          ✅ Correct! Your output matches.
        </p>

        <!-- Compile error: show stderr -->
        <div v-if="challengeResult && !challengeResult.passed && challengeResult.compile_error" class="result-box error-box">
          <div class="result-label">Compilation Error</div>
          <pre class="result-output"><code>{{ challengeResult.stderr }}</code></pre>
        </div>

        <!-- Runtime timeout -->
        <p v-if="challengeResult?.timed_out" class="error">
          ⏱ Execution timed out — check for infinite loops.
        </p>

        <!-- Wrong output: show got vs expected -->
        <div
          v-if="challengeResult && !challengeResult.passed && !challengeResult.compile_error && !challengeResult.timed_out"
          class="result-box error-box"
        >
          <div class="result-row">
            <div class="result-col">
              <div class="result-label">Got</div>
              <pre class="result-output"><code>{{ challengeResult.actual_output || '(no output)' }}</code></pre>
            </div>
            <div class="result-col">
              <div class="result-label">Expected</div>
              <pre class="result-output"><code>{{ challengeResult.expected_output }}</code></pre>
            </div>
          </div>
          <p v-if="challengeResult.stderr" class="stderr-note">
            Stderr: <code>{{ challengeResult.stderr }}</code>
          </p>
        </div>

        <ExecutionPlayback
          v-if="steps.length && analyzing === false && challengeCode"
          :steps="steps"
          :complexity="complexity"
          :language="language"
        />
      </section>

      <!-- Complete button -->
      <div class="complete-section">
        <button
          @click="completeTopic"
          class="btn-complete"
          :disabled="
            isCompleted || (!challengePassed && !!topic.challenge_desc)
          "
        >
          {{ isCompleted ? "Completed" : "Mark as Complete" }}
        </button>
        <p
          class="hint"
          v-if="!challengePassed && topic.challenge_desc && !isCompleted"
        >
          Pass the challenge to unlock completion.
        </p>
      </div>

      <!-- Navigation -->
      <div class="topic-nav">
        <router-link
          v-if="topic.prev_topic"
          :to="`/learn/${language}/${route.params.phase}/${topic.prev_topic.slug}`"
          class="nav-prev"
          >← {{ topic.prev_topic.title }}</router-link
        >
        <span v-else></span>
        <router-link
          v-if="topic.next_topic"
          :to="`/learn/${language}/${route.params.phase}/${topic.next_topic.slug}`"
          class="nav-next"
          >{{ topic.next_topic.title }} →</router-link
        >
      </div>
    </main>
  </div>
</template>

<style scoped>
.topic-view {
  min-height: calc(100vh - 62px);
  display: flex;
  flex-direction: column;
}

.topic-main {
  max-width: 800px;
  width: 100%;
  margin: 0 auto;
  padding: 2rem 1.5rem;
}

.breadcrumb {
  margin-bottom: 1.5rem;
  color: var(--text-muted);
  font-size: 0.9rem;
}

.breadcrumb a {
  color: var(--primary);
  text-decoration: none;
}

h1 {
  font-size: 2rem;
  margin-bottom: 1.5rem;
}

.completed-badge {
  font-size: 1.2rem;
  margin-left: 0.5rem;
}

.content {
  line-height: 1.7;
  margin-bottom: 2rem;
}

.content :deep(h2) {
  font-size: 1.3rem;
  margin-top: 2rem;
  margin-bottom: 0.75rem;
}

.content :deep(p) {
  margin-bottom: 1rem;
}

.content :deep(code) {
  background: var(--bg);
  padding: 0.15rem 0.4rem;
  border-radius: 4px;
  font-size: 0.9em;
}

.content :deep(pre) {
  background: var(--bg);
  padding: 1rem;
  border-radius: var(--radius);
  overflow-x: auto;
  margin-bottom: 1rem;
}

.syntax-block pre {
  background: var(--bg);
  padding: 1rem;
  border-radius: var(--radius);
  overflow-x: auto;
  margin-bottom: 2rem;
}

.syntax-block code {
  font-family: "JetBrains Mono", monospace;
  font-size: 0.9rem;
}

section {
  margin-bottom: 2.5rem;
  padding: 1.5rem;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius);
}

section h2 {
  font-size: 1.3rem;
  margin-bottom: 0.75rem;
  color: var(--text);
}

.live-code {
  background: var(--bg);
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1rem;
  overflow-x: auto;
}

.live-code code,
.quiz-code code {
  font-family: "JetBrains Mono", monospace;
  font-size: 0.9rem;
}

.quiz-code {
  background: var(--bg);
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1rem;
  overflow-x: auto;
  white-space: pre;
}

.quiz-input {
  display: flex;
  gap: 0.75rem;
  margin: 1rem 0;
}

.quiz-input input {
  flex: 1;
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

.btn-secondary {
  background: var(--bg);
  color: var(--text);
  border: 1px solid var(--border);
  padding: 0.5rem 1rem;
  border-radius: var(--radius);
  cursor: pointer;
  font-weight: 500;
}

.btn-secondary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.challenge-actions {
  display: flex;
  gap: 0.75rem;
  margin-bottom: 1rem;
  flex-wrap: wrap;
}

.btn-hint {
  background: none;
  color: var(--text-muted);
  border: 1px solid var(--border);
  padding: 0.5rem 1rem;
  border-radius: var(--radius);
  cursor: pointer;
  font-weight: 500;
  font-family: inherit;
  font-size: inherit;
  transition: border-color 0.2s, color 0.2s;
}

.btn-hint:hover {
  border-color: var(--primary);
  color: var(--primary);
}

.hint-box {
  background: color-mix(in srgb, var(--primary) 6%, var(--bg));
  border: 1px solid color-mix(in srgb, var(--primary) 25%, transparent);
  border-radius: var(--radius);
  padding: 0.85rem 1rem;
  margin-bottom: 0.75rem;
}

.hint-label {
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--primary);
  margin-bottom: 0.4rem;
}

.hint-output {
  margin: 0;
  background: none;
  padding: 0;
}

.hint-output code {
  font-family: "JetBrains Mono", monospace;
  font-size: 0.875rem;
  color: var(--text);
  white-space: pre-wrap;
}

.check-error {
  margin-bottom: 0.5rem;
}

.result-box {
  border-radius: var(--radius);
  padding: 0.85rem 1rem;
  margin-top: 0.75rem;
  margin-bottom: 0.5rem;
}

.error-box {
  background: color-mix(in srgb, var(--error) 8%, var(--bg));
  border: 1px solid color-mix(in srgb, var(--error) 30%, transparent);
}

.result-row {
  display: flex;
  gap: 1rem;
}

.result-col {
  flex: 1;
  min-width: 0;
}

.result-label {
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--error);
  margin-bottom: 0.3rem;
}

.result-output {
  margin: 0;
  background: none;
  padding: 0;
}

.result-output code {
  font-family: "JetBrains Mono", monospace;
  font-size: 0.85rem;
  color: var(--text);
  white-space: pre-wrap;
  word-break: break-all;
}

.stderr-note {
  margin-top: 0.5rem;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.stderr-note code {
  font-family: "JetBrains Mono", monospace;
  font-size: 0.8rem;
}

.complete-section {
  text-align: center;
  margin: 2rem 0;
}

.hint {
  color: var(--text-muted);
  font-size: 0.85rem;
  margin-top: 0.5rem;
}

.success {
  color: var(--success);
  font-weight: 600;
  margin-top: 0.5rem;
}

.error {
  color: var(--error);
  font-size: 0.9rem;
  margin-top: 0.5rem;
}

.nav-prev,
.nav-next {
  color: var(--primary);
  text-decoration: none;
  font-weight: 500;
}

.nav-prev:hover,
.nav-next:hover {
  text-decoration: underline;
}
</style>
