<template>
  <div class="auth-container">
    <div class="auth-card">
      <h1>CodeLume</h1>
      <p>Log in to visualize your Python code</p>

      <form @submit.prevent="handleLogin">
        <div class="form-group">
          <label>Email</label>
          <input
            v-model="email"
            type="email"
            placeholder="you@example.com"
            required
          />
        </div>

        <div class="form-group">
          <label>Password</label>
          <input
            v-model="password"
            type="password"
            placeholder="••••••••"
            required
          />
        </div>

        <div v-if="error" class="error-msg">{{ error }}</div>

        <button type="submit" :disabled="loading">
          {{ loading ? "Logging in..." : "Login" }}
        </button>
      </form>

      <p class="auth-footer">
        Don't have an account?
        <router-link to="/register">Register</router-link>
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import api from "@/api";

const email = ref("");
const password = ref("");
const error = ref("");
const loading = ref(false);
const router = useRouter();

const handleLogin = async () => {
  loading.ref = true;
  error.value = "";
  try {
    const { data } = await api.post("/auth/login", {
      email: email.value,
      password: password.value,
    });
    localStorage.setItem("token", data.access_token);
    router.push({ name: "home" });
  } catch (err) {
    error.value = err.response?.data?.detail || "Login failed";
  } finally {
    loading.value = false;
  }
};
</script>

<style scoped>
.auth-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-height: calc(100vh - 62px);
}

.auth-card {
  background: var(--bg-soft);
  padding: 2.5rem;
  border-radius: var(--radius);
  width: 100%;
  max-width: 400px;
  box-shadow: var(--shadow);
  border: 1px solid var(--border);
  margin-top: 3rem;
}

h1 {
  text-align: center;
  margin-bottom: 0.5rem;
  color: var(--primary);
  font-size: 2rem;
}

p {
  text-align: center;
  color: var(--text-muted);
  margin-bottom: 2rem;
}

.form-group {
  margin-bottom: 1.25rem;
}

label {
  display: block;
  margin-bottom: 0.5rem;
  font-size: 0.9rem;
  color: var(--text);
}

input {
  width: 100%;
}

button {
  width: 100%;
  padding: 0.75rem;
  background: var(--primary);
  color: white;
  font-size: 1rem;
  margin-top: 1rem;
}

button:hover:not(:disabled) {
  background: var(--primary-hover);
}

button:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.error-msg {
  color: var(--error);
  font-size: 0.85rem;
  margin-bottom: 1rem;
  text-align: center;
}

.auth-footer {
  margin-top: 1.5rem;
  font-size: 0.9rem;
  margin-bottom: 0;
}

.auth-footer a {
  color: var(--primary);
  text-decoration: none;
}
</style>
