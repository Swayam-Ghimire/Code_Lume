<script setup>
import { ref, onMounted } from "vue";
import { useLearning } from "@/composables/useLearning";

const { getModules, getProgress } = useLearning();
const modules = ref([]);
const progress = ref(null);

onMounted(async () => {
  [modules.value, progress.value] = await Promise.all([
    getModules(),
    getProgress(),
  ]);
});

const quickLinks = [
  {
    to: "/explainer",
    label: "Explainer",
    desc: "Detect concepts in any code",
  },
  {
    to: "/visualizer",
    label: "Visualizer",
    desc: "Step-by-step execution trace",
  },
  {
    to: "/history",
    label: "History",
    desc: "Your past visualizations",
  },
];

function langProgress(slug) {
  if (!progress.value) return null;
  return progress.value.languages?.find((l) => l.slug === slug) ?? null;
}
</script>

<template>
  <div class="home-page">
    <main class="home-main">
      <!-- Header -->
      <div class="page-header">
        <h1>Welcome back</h1>
        <p class="subtitle">
          Pick up where you left off or explore something new.
        </p>
      </div>

      <!-- Language progress cards -->
      <section class="section">
        <h2 class="section-heading">Your Learning Progress</h2>
        <div class="progress-cards">
          <router-link
            v-for="mod in modules"
            :key="mod.slug"
            :to="`/learn/${mod.slug}`"
            class="progress-card"
          >
            <div class="pc-top">
              <img
                :src="`/${mod.slug}-icon.svg`"
                :alt="mod.name"
                class="lang-icon"
              />
              <div>
                <div class="pc-name">{{ mod.name }}</div>
                <div class="pc-meta">{{ mod.total_topics }} topics</div>
              </div>
            </div>

            <!-- Radial-style percentage -->
            <div class="pc-pct">{{ mod.completion_pct ?? 0 }}%</div>

            <!-- Bar chart of phases -->
            <div
              v-if="langProgress(mod.slug) && langProgress(mod.slug).phases"
              class="phase-bars"
            >
              <div
                v-for="phase in langProgress(mod.slug).phases"
                :key="phase.id"
                class="phase-bar-row"
                :title="`${phase.name}: ${phase.completed}/${phase.total}`"
              >
                <span class="phase-label">{{ phase.name }}</span>
                <div class="progress-bar">
                  <div
                    class="progress-fill"
                    :style="{ width: phase.pct + '%' }"
                  ></div>
                </div>
                <span class="phase-stat">{{ phase.pct }}%</span>
              </div>
            </div>

            <div class="progress-bar overall-bar">
              <div
                class="progress-fill"
                :style="{ width: (mod.completion_pct ?? 0) + '%' }"
              ></div>
            </div>
            <div class="pc-footer">
              <span class="pc-completed"
                >{{ langProgress(mod.slug)?.completed ?? 0 }} /
                {{ langProgress(mod.slug)?.total ?? mod.total_topics }}
                completed</span
              >
              <span class="pc-cta">Continue →</span>
            </div>
          </router-link>
        </div>

        <div class="view-progress-row">
          <router-link to="/progress" class="btn-view-progress">
            View full progress report
          </router-link>
        </div>
      </section>

      <!-- Quick links -->
      <section class="section">
        <h2 class="section-heading">Quick Access</h2>
        <div class="quick-grid">
          <router-link
            v-for="q in quickLinks"
            :key="q.to"
            :to="q.to"
            class="quick-card"
          >
            <span class="qc-arrow">→</span>
            <div>
              <div class="qc-label">{{ q.label }}</div>
              <div class="qc-desc">{{ q.desc }}</div>
            </div>
          </router-link>
        </div>
      </section>
    </main>
  </div>
</template>

<style scoped>
.home-page {
  min-height: calc(100vh - 62px);
}

.home-main {
  max-width: 960px;
  margin: 0 auto;
  padding: 2.5rem 1.5rem 4rem;
}

.page-header {
  margin-bottom: 2.5rem;
}

.page-header h1 {
  font-size: 2rem;
  font-weight: 800;
  margin-bottom: 0.35rem;
  color: var(--text);
}

.subtitle {
  color: var(--text-muted);
  font-size: 1rem;
}

.section {
  margin-bottom: 3rem;
}

.section-heading {
  font-size: 1.1rem;
  font-weight: 700;
  color: var(--text);
  margin-bottom: 1.25rem;
  letter-spacing: -0.2px;
}

/* Progress cards */
.progress-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 1.25rem;
  margin-bottom: 1.25rem;
}

.progress-card {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.5rem;
  text-decoration: none;
  color: var(--text);
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
  transition:
    transform 0.2s,
    border-color 0.2s;
}

.progress-card:hover {
  transform: translateY(-3px);
  border-color: var(--primary);
}

.pc-top {
  display: flex;
  align-items: center;
  gap: 0.85rem;
}

.lang-icon {
  width: 2.4rem;
  height: 2.4rem;
  object-fit: contain;
  flex-shrink: 0;
}

.pc-name {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text);
}

.pc-meta {
  font-size: 0.8rem;
  color: var(--text-muted);
}

.pc-pct {
  font-size: 2.2rem;
  font-weight: 800;
  color: var(--primary);
  line-height: 1;
}

/* Phase mini-bars */
.phase-bars {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.phase-bar-row {
  display: grid;
  grid-template-columns: 1fr 2fr auto;
  align-items: center;
  gap: 0.6rem;
}

.phase-label {
  font-size: 0.75rem;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.phase-stat {
  font-size: 0.72rem;
  color: var(--text-muted);
  width: 28px;
  text-align: right;
}

.overall-bar {
  height: 6px;
}

.pc-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.pc-completed {
  font-size: 0.82rem;
  color: var(--text-muted);
}

.pc-cta {
  font-size: 0.82rem;
  font-weight: 600;
  color: var(--primary);
}

/* View progress link */
.view-progress-row {
  display: flex;
  justify-content: flex-end;
}

.btn-view-progress {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  background: none;
  border: 1px solid var(--border);
  color: var(--text);
  text-decoration: none;
  padding: 0.55rem 1.1rem;
  border-radius: 8px;
  font-size: 0.875rem;
  font-weight: 600;
  transition:
    border-color 0.2s,
    color 0.2s;
}

.btn-view-progress:hover {
  border-color: var(--primary);
  color: var(--primary);
}

/* Quick access cards */
.quick-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 1rem;
}

.quick-card {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.25rem 1.4rem;
  text-decoration: none;
  color: var(--text);
  display: flex;
  align-items: center;
  gap: 1rem;
  transition:
    transform 0.2s,
    border-color 0.2s;
}

.quick-card:hover {
  transform: translateY(-3px);
  border-color: var(--primary);
}

.qc-arrow {
  font-size: 1.2rem;
  color: var(--primary);
  font-weight: 700;
  flex-shrink: 0;
}

.qc-label {
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--text);
  margin-bottom: 0.2rem;
}

.qc-desc {
  font-size: 0.8rem;
  color: var(--text-muted);
}

@media (max-width: 640px) {
  .progress-cards {
    grid-template-columns: 1fr;
  }
}
</style>
