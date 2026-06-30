<script setup>
import { ref, onMounted } from "vue";
import { useLearning } from "@/composables/useLearning";

const { getProgress } = useLearning();
const progress = ref(null);

onMounted(async () => {
  progress.value = await getProgress();
});
</script>

<template>
  <div class="progress-view">
    <main v-if="progress">
      <h1>📊 Your Progress</h1>
      <p class="overall">
        {{ progress.total_completed }} / {{ progress.total_topics }} topics —
        {{ progress.overall_pct }}%
      </p>
      <div class="progress-bar overall-bar">
        <div
          class="progress-fill"
          :style="{ width: progress.overall_pct + '%' }"
        ></div>
      </div>

      <div
        v-for="lang in progress.languages"
        :key="lang.slug"
        class="lang-section"
      >
        <h2>{{ lang.slug === "python" ? "🐍" : "☕" }} {{ lang.name }}</h2>
        <p>{{ lang.completed }}/{{ lang.total }} — {{ lang.pct }}%</p>
        <div class="progress-bar">
          <div class="progress-fill" :style="{ width: lang.pct + '%' }"></div>
        </div>
        <div v-for="phase in lang.phases" :key="phase.id" class="phase-row">
          <router-link :to="`/learn/${lang.slug}/${phase.slug}`">{{
            phase.name
          }}</router-link>
          <span>{{ phase.completed }}/{{ phase.total }}</span>
          <div class="progress-bar small">
            <div
              class="progress-fill"
              :style="{ width: phase.pct + '%' }"
            ></div>
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<style scoped>
.progress-view {
  min-height: calc(100vh - 62px);
  display: flex;
  flex-direction: column;
}

main {
  max-width: 800px;
  width: 100%;
  margin: 0 auto;
  padding: 2rem 1.5rem;
}

h1 {
  font-size: 2rem;
  margin-bottom: 0.5rem;
}

.overall {
  font-size: 1.1rem;
  color: var(--text-muted);
  margin-bottom: 0.5rem;
}

.overall-bar {
  height: 8px;
  margin-bottom: 2.5rem;
}

.lang-section {
  margin-bottom: 2rem;
  padding: 1.5rem;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius);
}

.lang-section h2 {
  font-size: 1.3rem;
  margin-bottom: 0.5rem;
  color: var(--text);
}

.lang-section > p {
  color: var(--text-muted);
  margin-bottom: 0.5rem;
  font-size: 0.9rem;
}

.phase-row {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 0.5rem 0;
  border-top: 1px solid var(--border);
}

.phase-row:first-of-type {
  margin-top: 0.75rem;
}

.phase-row a {
  flex: 1;
  color: var(--primary);
  text-decoration: none;
  font-weight: 500;
  font-size: 0.9rem;
}

.phase-row span {
  font-size: 0.85rem;
  color: var(--text-muted);
  white-space: nowrap;
}

.phase-row .progress-bar {
  flex: 1;
}
</style>
