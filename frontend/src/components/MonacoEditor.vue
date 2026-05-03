<template>
  <div class="editor-container" ref="editorEl"></div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import * as monaco from 'monaco-editor'

const props = defineProps({
  modelValue: { type: String, default: '' },
  language: { type: String, default: 'python' },
  readOnly: { type: Boolean, default: false },
  theme: { type: String, default: 'light' }
})

const emit = defineEmits(['update:modelValue', 'change'])

const editorEl = ref(null)
let editor = null

onMounted(() => {
  editor = monaco.editor.create(editorEl.value, {
    value: props.modelValue,
    language: props.language,
    theme: props.theme === 'light' ? 'vs' : 'vs-dark',
    automaticLayout: true,
    fontSize: 14,
    fontFamily: 'JetBrains Mono, monospace',
    minimap: { enabled: false },
    readOnly: props.readOnly,
    padding: { top: 16 },
    lineNumbersMinChars: 3,
    scrollBeyondLastLine: false,
  })

  editor.onDidChangeModelContent(() => {
    const value = editor.getValue()
    emit('update:modelValue', value)
    emit('change', value)
  })
})

onBeforeUnmount(() => {
  if (editor) editor.dispose()
})

watch(() => props.modelValue, (newVal) => {
  if (editor && newVal !== editor.getValue()) {
    editor.setValue(newVal)
  }
})

watch(() => props.readOnly, (newVal) => {
  if (editor) {
    editor.updateOptions({ readOnly: newVal })
  }
})

watch(() => props.theme, (newVal) => {
  if (editor) {
    monaco.editor.setTheme(newVal === 'light' ? 'vs' : 'vs-dark')
  }
})

// Expose editor methods if needed
defineExpose({
  getEditor: () => editor
})
</script>

<style scoped>
.editor-container {
  width: 100%;
  height: 100%;
  border-radius: var(--radius);
  overflow: hidden;
  border: 1px solid var(--border);
}
</style>
