<template>
  <div class="playback-container">
    <div class="playback-controls">
      <div class="step-info">
        <span class="label">Step</span>
        <span class="value"
          >{{ currentStepIndex + 1 }} / {{ steps.length }}</span
        >
      </div>

      <div class="buttons">
        <button
          @click="prev"
          :disabled="currentStepIndex <= 0"
          title="Previous Step"
        >
          Back
        </button>
        <button
          @click="next"
          :disabled="currentStepIndex >= steps.length - 1"
          title="Next Step"
        >
          Next
        </button>
        <button @click="togglePlay" class="play-btn" :class="{ playing }">
          {{ playing ? "Pause" : "Play" }}
        </button>
        <button @click="reset" title="Restart">Reset</button>
      </div>
    </div>

    <div class="explanation-box" v-if="currentStep">
      <div class="box-header">
        Explanation
        <span class="ai-badge" v-if="currentStep.ai_explanation">AI ✨</span>
      </div>
      <div class="box-body">{{ currentStep.ai_explanation || currentStep.explanation }}</div>
    </div>

    <div class="variables-table">
      <table>
        <thead>
          <tr>
            <th>Variable</th>
            <th>Value</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(val, name) in currentStep?.variables" :key="name">
            <td class="var-name">{{ name }}</td>
            <td class="var-value" :title="rawValue(val)">
              {{ formatValue(val) }}
            </td>
          </tr>
          <tr
            v-if="
              !currentStep || Object.keys(currentStep.variables).length === 0
            "
          >
            <td colspan="2" class="empty">No variables defined yet</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="output-box" v-if="accumulatedOutput">
      <div class="box-header">Console Output</div>
      <div class="box-body console">{{ accumulatedOutput }}</div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onBeforeUnmount } from "vue";

const props = defineProps({
  steps: { type: Array, default: () => [] },
});

const emit = defineEmits(["step-change"]);

const currentStepIndex = ref(0);
const playing = ref(false);
let playInterval = null;

const currentStep = computed(() => props.steps[currentStepIndex.value] || null);

const formatValue = (val) => {
  if (val === null || val === undefined) return "None";
  if (typeof val === "object" && val.__type === "object") {
    const attrs = Object.entries(val.attrs || {})
      .map(([k, v]) => `${k}=${JSON.stringify(v)}`)
      .join(", ");
    return `${val.class}(${attrs})`;
  }
  if (Array.isArray(val)) return JSON.stringify(val);
  if (typeof val === "object") return JSON.stringify(val);
  if (typeof val === "string" && val.length > 80)
    return val.slice(0, 80) + "...";
  return String(val);
};

const rawValue = (val) => {
  if (val === null || val === undefined) return "None";
  if (typeof val === "object") return JSON.stringify(val, null, 2);
  return String(val);
};

const accumulatedOutput = computed(() => {
  if (!props.steps.length) return "";
  return props.steps
    .slice(0, currentStepIndex.value + 1)
    .filter((s) => s.output)
    .map((s) => s.output)
    .join("\n");
});

const next = () => {
  if (currentStepIndex.value < props.steps.length - 1) {
    currentStepIndex.value++;
  } else {
    playing.value = false;
  }
};

const prev = () => {
  if (currentStepIndex.value > 0) {
    currentStepIndex.value--;
  }
};

const reset = () => {
  currentStepIndex.value = 0;
  playing.value = false;
};

const togglePlay = () => {
  playing.value = !playing.value;
};

watch(playing, (is_playing) => {
  if (is_playing) {
    playInterval = setInterval(next, 1000);
  } else {
    clearInterval(playInterval);
  }
});

watch(currentStepIndex, (idx) => {
  emit("step-change", idx);
});

watch(
  () => props.steps,
  () => {
    reset();
  },
);

onBeforeUnmount(() => {
  clearInterval(playInterval);
});
</script>

<style scoped>
.playback-container {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.playback-controls {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--bg-soft);
  padding: 1rem;
  border-radius: var(--radius);
  border: 1px solid var(--border);
}

.step-info {
  display: flex;
  flex-direction: column;
}

.step-info .label {
  font-size: 0.75rem;
  text-transform: uppercase;
  color: var(--text-muted);
}

.step-info .value {
  font-weight: 600;
  font-size: 1.1rem;
}

.buttons {
  display: flex;
  gap: 0.5rem;
}

button {
  padding: 0.5rem 1rem;
  background: var(--bg);
  border: 1px solid var(--border);
  color: var(--text);
  font-size: 0.9rem;
}

button:hover:not(:disabled) {
  border-color: var(--primary);
}

button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.play-btn {
  background: var(--primary);
  border: none;
}

.play-btn.playing {
  background: var(--warning);
}

.box-header {
  font-size: 0.8rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
  margin-bottom: 0.5rem;
  font-weight: 600;
}

.box-body {
  background: var(--bg-soft);
  padding: 1rem;
  border-radius: var(--radius);
  border: 1px solid var(--border);
  font-size: 0.95rem;
}

.ai-badge {
  background: var(--primary);
  color: white;
  font-size: 0.7rem;
  padding: 0.1rem 0.4rem;
  border-radius: 4px;
  margin-left: 0.5rem;
  vertical-align: middle;
  text-transform: uppercase;
  font-weight: 700;
  letter-spacing: 0.05em;
}

.ai-explanation-box .box-body {
  border-left: 4px solid var(--primary);
}

.ai-pending {
  opacity: 0.7;
  font-style: italic;
}

.console {
  font-family: "JetBrains Mono", monospace;
  white-space: pre-wrap;
  color: var(--success);
}

.variables-table {
  background: var(--bg-soft);
  border-radius: var(--radius);
  border: 1px solid var(--border);
  overflow: hidden;
}

table {
  width: 100%;
  border-collapse: collapse;
}

th {
  text-align: left;
  padding: 0.75rem 1rem;
  background: rgba(255, 255, 255, 0.05);
  font-size: 0.8rem;
  text-transform: uppercase;
  color: var(--text-muted);
}

td {
  padding: 0.75rem 1rem;
  border-top: 1px solid var(--border);
  font-size: 0.9rem;
}

.var-name {
  font-family: "JetBrains Mono", monospace;
  color: var(--accent);
}

.var-value {
  font-family: "JetBrains Mono", monospace;
  max-width: 300px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  cursor: default;
}

.empty {
  text-align: center;
  color: var(--text-muted);
  padding: 1.5rem;
}
</style>
