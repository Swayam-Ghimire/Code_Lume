<script setup>
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import { useLearning } from "@/composables/useLearning";

const route = useRoute();
const { getPhases } = useLearning();
const phases = ref([]);
const language = route.params.language;

onMounted(async () => {
  phases.value = await getPhases(language);
});
</script>

<template>
  <div class="module-view">
    <main>
      <div class="breadcrumb">
        <router-link to="/home">Home</router-link> / {{ language }}
      </div>
      <h1>{{ language === "python" ? "🐍 Python 3" : "☕ Java 17" }}</h1>
      <div class="phase-cards">
        <router-link
          v-for="phase in phases"
          :key="phase.id"
          :to="`/learn/${language}/${phase.slug}`"
          class="phase-card"
        >
          <h2>{{ phase.name }}</h2>
          <p>{{ phase.description }}</p>
          <div class="phase-stats">
            <span
              >{{ phase.completed_count }}/{{
                phase.topic_count
              }}
              complete</span
            >
            <div class="progress-bar">
              <div
                class="progress-fill"
                :style="{ width: phase.completion_pct + '%' }"
              ></div>
            </div>
          </div>
        </router-link>
      </div>
    </main>
  </div>
</template>

<style scoped>
.module-view {
  min-height: calc(100vh - 62px);
  display: flex;
  flex-direction: column;
}

main {
  max-width: 900px;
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
  margin-bottom: 2rem;
}

.phase-cards {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.phase-card {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.5rem;
  text-decoration: none;
  color: var(--text);
  transition:
    transform 0.2s ease,
    border-color 0.2s ease;
}

.phase-card:hover {
  transform: translateY(-2px);
  border-color: var(--primary);
}

.phase-card h2 {
  font-size: 1.2rem;
  margin-bottom: 0.5rem;
  color: var(--text);
}

.phase-card p {
  color: var(--text-muted);
  font-size: 0.9rem;
  margin-bottom: 1rem;
}

.phase-stats {
  display: flex;
  align-items: center;
  gap: 1rem;
  font-size: 0.85rem;
  color: var(--text-muted);
}

.phase-stats .progress-bar {
  flex: 1;
}
</style>
