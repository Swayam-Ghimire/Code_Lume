<script setup>
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import { useLearning } from "@/composables/useLearning";

const route = useRoute();
const { getPhases, getTopics } = useLearning();
const topics = ref([]);
const phaseInfo = ref(null);
const language = route.params.language;
const phaseSlug = route.params.phase;

onMounted(async () => {
  const phases = await getPhases(language);
  phaseInfo.value = phases.find((p) => p.slug === phaseSlug);
  if (phaseInfo.value) {
    topics.value = await getTopics(phaseInfo.value.id);
  }
});
</script>

<template>
  <div class="phase-view">
    <main>
      <div class="breadcrumb">
        <router-link to="/home">Home</router-link> /
        <router-link :to="`/learn/${language}`">{{ language }}</router-link> /
        {{ phaseInfo?.name }}
      </div>
      <h1>{{ phaseInfo?.name }}</h1>
      <div class="topic-list">
        <router-link
          v-for="topic in topics"
          :key="topic.id"
          :to="`/learn/${language}/${phaseSlug}/${topic.slug}`"
          class="topic-row"
          :class="{ completed: topic.is_completed }"
        >
          <span class="topic-check">{{
            topic.is_completed ? "✅" : "⬜"
          }}</span>
          <span class="topic-title">{{ topic.title }}</span>
          <span class="difficulty-badge" :class="topic.difficulty">{{
            topic.difficulty
          }}</span>
        </router-link>
      </div>
    </main>
  </div>
</template>

<style scoped>
.phase-view {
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

.topic-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.topic-row {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 1rem 1.25rem;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  text-decoration: none;
  color: var(--text);
  transition: border-color 0.2s ease;
}

.topic-row:hover {
  border-color: var(--primary);
}

.topic-row.completed {
  opacity: 0.7;
}

.topic-check {
  font-size: 1.1rem;
}

.topic-title {
  flex: 1;
  font-weight: 500;
}
</style>
