<template>
  <div class="modal-overlay">
    <div class="modal-box">
      <div class="modal-header">
        <span class="modal-icon">⌨️</span>
        <h3>Input Required</h3>
      </div>
      <p class="modal-prompt">{{ prompt }}</p>
      <input
        ref="inputRef"
        v-model="value"
        type="text"
        class="modal-input"
        @keyup.enter="handleSubmit"
        placeholder="Type your response..."
      />
      <button @click="handleSubmit" class="modal-submit">Submit</button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'

const props = defineProps({
  prompt: { type: String, default: 'Enter input:' }
})

const emit = defineEmits(['submit'])

const value = ref('')
const inputRef = ref(null)

const handleSubmit = () => {
  emit('submit', value.value)
  value.value = ''
}

onMounted(() => {
  inputRef.value?.focus()
})
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.6);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  animation: fadeIn 0.2s ease;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to   { opacity: 1; }
}

.modal-box {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 2rem;
  min-width: 380px;
  max-width: 90vw;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.4);
  animation: slideUp 0.25s ease;
}

@keyframes slideUp {
  from { transform: translateY(20px); opacity: 0; }
  to   { transform: translateY(0);    opacity: 1; }
}

.modal-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  margin-bottom: 1rem;
}

.modal-icon {
  font-size: 1.5rem;
}

.modal-header h3 {
  font-size: 1.1rem;
  font-weight: 600;
  color: var(--text);
  margin: 0;
}

.modal-prompt {
  color: var(--text-muted);
  font-size: 0.95rem;
  margin-bottom: 1.25rem;
  font-family: 'JetBrains Mono', monospace;
  background: var(--bg);
  padding: 0.75rem 1rem;
  border-radius: 6px;
  border: 1px solid var(--border);
}

.modal-input {
  width: 100%;
  padding: 0.75rem 1rem;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  color: var(--text);
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.9rem;
  outline: none;
  transition: border-color 0.2s;
  box-sizing: border-box;
}

.modal-input:focus {
  border-color: var(--primary);
}

.modal-submit {
  margin-top: 1rem;
  width: 100%;
  padding: 0.75rem;
  background: var(--primary);
  color: white;
  border: none;
  border-radius: var(--radius);
  font-size: 0.95rem;
  font-weight: 600;
  cursor: pointer;
  transition: filter 0.2s;
}

.modal-submit:hover {
  filter: brightness(1.1);
}
</style>
