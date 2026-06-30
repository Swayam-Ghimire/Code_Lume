<script setup>
import { ref, watch } from "vue";
import { useRouter, useRoute } from "vue-router";
import api from "@/api.js";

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

async function logout() {
  try {
    await api.post("/auth/logout");
  } catch {
    // ignore — we still clear local state
  }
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
        <!-- Moon — visible in light mode -->
        <svg
          v-if="theme === 'light'"
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
        </svg>
        <!-- Sun — visible in dark mode -->
        <svg
          v-else
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <circle cx="12" cy="12" r="5" />
          <path
            d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"
          />
        </svg>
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

        <div class="nav-dropdown">
          <button class="nav-link dropdown-btn" @click="learnOpen = !learnOpen">
            Learn <span class="caret">▾</span>
          </button>
          <div class="dropdown-panel" v-show="learnOpen">
            <router-link
              to="/learn/python"
              class="dropdown-item"
              @click="learnOpen = false"
            >
              Python
            </router-link>
            <router-link
              to="/learn/java"
              class="dropdown-item"
              @click="learnOpen = false"
            >
              Java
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
  background: color-mix(in srgb, var(--bg-soft) 92%, transparent);
  border-bottom: 1px solid var(--border);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  transition:
    background-color 0.35s ease,
    border-color 0.35s ease;
}

.navbar-brand {
  font-size: 1.45rem;
  font-weight: 800;
  letter-spacing: -0.5px;
  text-decoration: none;
  background: var(--gradient-text);
  background-size: 200% auto;
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  animation: gradient-flow 6s ease infinite;
}

.navbar-right {
  display: flex;
  align-items: center;
  gap: 0.15rem;
}

.theme-toggle {
  background: none;
  border: 1px solid transparent;
  font-size: 1.1rem;
  padding: 0.45rem 0.5rem;
  border-radius: 8px;
  cursor: pointer;
  color: var(--text-muted);
  display: flex;
  align-items: center;
  justify-content: center;
  transition:
    background 0.2s ease,
    border-color 0.2s ease,
    color 0.2s ease;
  margin-right: 0.5rem;
  line-height: 1;
}

.theme-toggle:hover {
  background: color-mix(in srgb, var(--primary) 8%, transparent);
  border-color: color-mix(in srgb, var(--primary) 20%, transparent);
  color: var(--primary);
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
  background: var(--gradient-primary);
  color: #fff !important;
  text-decoration: none;
  padding: 0.45rem 1rem;
  border-radius: 8px;
  font-size: 0.9rem;
  font-weight: 600;
  transition:
    box-shadow 0.2s ease,
    transform 0.15s ease,
    filter 0.2s ease;
  margin-left: 0.25rem;
  white-space: nowrap;
}

.nav-btn-primary:hover {
  box-shadow: var(--shadow-glow);
  transform: translateY(-1px);
  filter: brightness(1.05);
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
