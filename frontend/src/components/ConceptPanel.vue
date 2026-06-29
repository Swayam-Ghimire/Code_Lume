<script setup>
defineProps({ concept: Object, language: String })
defineEmits(['close'])
</script>

<template>
  <Transition name="slide">
    <div class="concept-panel" v-if="concept">
      <button class="close-btn" @click="$emit('close')">×</button>
      <h2>{{ concept.name }}</h2>
      <p>{{ concept.description }}</p>
      <div v-if="concept.syntax_example">
        <h3>Syntax</h3>
        <pre><code>{{ concept.syntax_example }}</code></pre>
      </div>
      <div v-if="concept.code_example">
        <h3>Example</h3>
        <pre><code>{{ concept.code_example }}</code></pre>
      </div>
      <router-link
        v-if="concept.topic_slug"
        :to="`/learn/${language}/basic/${concept.topic_slug}`"
        class="learn-link"
        @click="$emit('close')"
      >
        Learn this topic in CodeLume →
      </router-link>
    </div>
  </Transition>
</template>

<style scoped>
.concept-panel {
  position: fixed;
  right: 0; top: 0; bottom: 0;
  width: 380px;
  background: var(--bg-soft);
  border-left: 1px solid var(--border);
  padding: 1.5rem;
  overflow-y: auto;
  z-index: 200;
  box-shadow: -4px 0 24px rgba(0,0,0,0.12);
}
.close-btn {
  float: right;
  background: none;
  border: none;
  font-size: 1.5rem;
  cursor: pointer;
  color: var(--text-muted);
}
h2 {
  font-size: 1.3rem;
  margin-bottom: 1rem;
  color: var(--text);
}
p {
  line-height: 1.6;
  margin-bottom: 1rem;
  color: var(--text);
}
h3 {
  font-size: 1rem;
  margin-bottom: 0.5rem;
  color: var(--text-muted);
}
pre {
  background: var(--bg);
  padding: 1rem;
  border-radius: 8px;
  overflow-x: auto;
  margin-bottom: 1rem;
}
code {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.85rem;
}
.learn-link {
  display: inline-block;
  margin-top: 1.5rem;
  color: var(--primary);
  font-weight: 600;
  text-decoration: none;
}
.learn-link:hover {
  text-decoration: underline;
}
.slide-enter-active, .slide-leave-active { transition: transform 0.25s ease; }
.slide-enter-from, .slide-leave-to { transform: translateX(100%); }
</style>
