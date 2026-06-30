<script setup>
import { ref, watch } from "vue";
import { useRouter, useRoute } from "vue-router";

const router = useRouter();
const route = useRoute();

const isLoggedIn = ref(!!localStorage.getItem("token"));
const theme = ref(localStorage.getItem("theme") || "light");
const learnOpen = ref(false);

watch(
  () => route.path,
  () => {
    isLoggedIn.value = !!localStorage.getItem("token");
  },
);

function toggleTheme() {
  theme.value = theme.value === "light" ? "dark" : "light";
  localStorage.setItem("theme", theme.value);
  document.documentElement.setAttribute("data-theme", theme.value);
  window.dispatchEvent(
    new CustomEvent("codelume:theme", { detail: theme.value }),
  );
}

function logout() {
  localStorage.removeItem("token");
  isLoggedIn.value = false;
  router.push("/");
}
</script>

<template>
  <nav class="app-navbar">
    <router-link to="/" class="navbar-brand">CodeLume</router-link>

    <div class="navbar-right">
      <button
        class="theme-toggle"
        @click="toggleTheme"
        :aria-label="
          theme === 'light' ? 'Switch to dark mode' : 'Switch to light mode'
        "
      >
        <span v-if="theme === 'light'">🌙</span>
        <span v-else>☀️</span>
      </button>

      <!-- Unauthenticated -->
      <template v-if="!isLoggedIn">
        <router-link to="/login" class="nav-link">Login</router-link>
        <router-link to="/register" class="nav-btn-primary"
          >Register</router-link
        >
      </template>

      <!-- Authenticated -->
      <template v-else>
        <router-link to="/home" class="nav-link">Home</router-link>

        <div
          class="nav-dropdown"
          @mouseenter="learnOpen = true"
          @mouseleave="learnOpen = false"
        >
          <button class="nav-link dropdown-btn">
            Learn <span class="caret">▾</span>
          </button>
          <div class="dropdown-panel" v-show="learnOpen">
            <router-link
              to="/learn/python"
              class="dropdown-item"
              @click="learnOpen = false"
            >
              🐍 Python
            </router-link>
            <router-link
              to="/learn/java"
              class="dropdown-item"
              @click="learnOpen = false"
            >
              ☕ Java
            </router-link>
          </div>
        </div>

        <router-link to="/explainer" class="nav-link">Explainer</router-link>
        <router-link to="/visualizer" class="nav-link">Visualizer</router-link>
        <button class="nav-link logout-btn" @click="logout">Logout</button>
      </template>
    </div>
  </nav>
</template>

<style scoped>
.app-navbar {
  position: sticky;
  top: 0;
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 2rem;
  height: 62px;
  background: var(--bg-soft);
  border-bottom: 1px solid var(--border);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
}

.navbar-brand {
  font-size: 1.45rem;
  font-weight: 800;
  color: var(--primary);
  text-decoration: none;
  letter-spacing: -0.5px;
}

.navbar-right {
  display: flex;
  align-items: center;
  gap: 0.15rem;
}

.theme-toggle {
  background: none;
  border: none;
  font-size: 1.1rem;
  padding: 0.45rem 0.5rem;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.2s;
  margin-right: 0.5rem;
  line-height: 1;
}

.theme-toggle:hover {
  background: var(--border);
}

.nav-link {
  background: none;
  border: none;
  font-family: inherit;
  font-size: 0.9rem;
  font-weight: 500;
  color: var(--text-muted);
  text-decoration: none;
  padding: 0.45rem 0.75rem;
  border-radius: 8px;
  cursor: pointer;
  transition:
    color 0.2s,
    background 0.2s;
  white-space: nowrap;
}

.nav-link:hover {
  color: var(--primary);
  background: color-mix(in srgb, var(--primary) 8%, transparent);
}

.nav-link.router-link-active {
  color: var(--primary);
  background: color-mix(in srgb, var(--primary) 8%, transparent);
}

.nav-btn-primary {
  background: var(--primary);
  color: #fff !important;
  text-decoration: none;
  padding: 0.45rem 1rem;
  border-radius: 8px;
  font-size: 0.9rem;
  font-weight: 600;
  transition: background 0.2s;
  margin-left: 0.25rem;
  white-space: nowrap;
}

.nav-btn-primary:hover {
  background: var(--primary-hover);
}

/* Dropdown */
.nav-dropdown {
  position: relative;
}

.dropdown-btn {
  display: flex;
  align-items: center;
  gap: 0.2rem;
}

.caret {
  font-size: 0.7rem;
  opacity: 0.7;
  transition: transform 0.2s;
}

.nav-dropdown:hover .caret {
  transform: rotate(180deg);
}

.dropdown-panel {
  position: absolute;
  top: calc(100% + 6px);
  left: 50%;
  transform: translateX(-50%);
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 0.4rem;
  min-width: 140px;
  box-shadow: var(--shadow);
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.dropdown-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.7rem;
  border-radius: 7px;
  text-decoration: none;
  font-size: 0.875rem;
  font-weight: 500;
  color: var(--text);
  transition:
    background 0.15s,
    color 0.15s;
}

.dropdown-item:hover {
  background: color-mix(in srgb, var(--primary) 10%, transparent);
  color: var(--primary);
}

/* Logout */
.logout-btn {
  color: var(--error) !important;
  margin-left: 0.25rem;
}

.logout-btn:hover {
  background: color-mix(in srgb, var(--error) 10%, transparent) !important;
  color: var(--error) !important;
}

@media (max-width: 700px) {
  .app-navbar {
    padding: 0 1rem;
  }
  .nav-link {
    padding: 0.4rem 0.5rem;
    font-size: 0.82rem;
  }
}
</style>
