<template>
  <NavBar />
  <router-view :key="$route.fullPath" />
</template>

<script setup>
import { onMounted } from 'vue'
import NavBar from '@/components/NavBar.vue'

onMounted(() => {
  const theme = localStorage.getItem('theme') || 'light'
  document.documentElement.setAttribute('data-theme', theme)
})
</script>

<style>
/* App-wide styles can go here */
</style>
