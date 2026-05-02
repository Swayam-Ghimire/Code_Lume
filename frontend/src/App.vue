<template>
  <router-view />
</template>

<script setup>
import { onMounted } from 'vue'

onMounted(() => {
  const theme = 'dark';
  document.documentElement.setAttribute('data-theme', theme);
})
</script>

<style>
/* App-wide styles can go here */
</style>
