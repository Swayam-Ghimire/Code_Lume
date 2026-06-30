<script setup>
import { useRouter } from "vue-router";

const router = useRouter();
const isauthenticated = localStorage.getItem("token") ? true : false;

const features = [
  {
    icon: `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>`,
    title: "Step-by-Step Visualizer",
    desc: "Watch your Python and Java code execute line by line. Inspect variables, the call stack, and heap in real time.",
  },
  {
    icon: `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>`,
    title: "Structured Curriculum",
    desc: "59 topics across Python and Java \u2014 from basics to advanced. Every topic comes with theory, live examples, quizzes, and challenges.",
  },
  {
    icon: `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/><line x1="11" y1="8" x2="11" y2="14"/><line x1="8" y1="11" x2="14" y2="11"/></svg>`,
    title: "AI Code Explainer",
    desc: "Paste any code snippet and instantly detect programming concepts. Get linked to the relevant learning topics automatically.",
  },
];

const steps = [
  {
    num: "01",
    title: "Create your account",
    desc: "Sign up for free. No credit card needed.",
  },
  {
    num: "02",
    title: "Pick a language",
    desc: "Choose Python or Java and start with the fundamentals.",
  },
  {
    num: "03",
    title: "Learn interactively",
    desc: "Visualize examples, pass quizzes, and complete challenges.",
  },
];
</script>

<template>
  <div class="landing">
    <!-- Hero -->
    <section class="hero">
      <div class="hero-inner">
        <div class="hero-badge">Open-source learning platform</div>
        <h1 class="hero-headline">
          Learn to code by<br />
          <span class="gradient-text">watching it run.</span>
        </h1>
        <p class="hero-sub">
          CodeLume is an interactive platform that visualizes code execution
          step by step — so you truly understand what happens under the hood.
        </p>
        <div v-if="!isauthenticated" class="hero-cta">
          <router-link to="/register" class="btn-hero-primary"
            >Get started free</router-link
          >
          <router-link to="/login" class="btn-hero-ghost">Log in</router-link>
        </div>
        <p class="hero-note">
          Supports Python 3 &amp; Java 17 &mdash; no setup required.
        </p>
      </div>

      <!-- Decorative code preview -->
      <div class="hero-preview" aria-hidden="true">
        <div class="preview-window">
          <div class="preview-header">
            <span class="dot dot-red"></span>
            <span class="dot dot-yellow"></span>
            <span class="dot dot-green"></span>
            <span class="preview-title">visualizer.py</span>
          </div>
          <pre
            class="preview-code"
          ><code><span class="kw">def</span> <span class="fn">fibonacci</span>(n):
    <span class="kw">if</span> n &lt;= <span class="num">1</span>:
        <span class="kw">return</span> n
    <span class="kw">return</span> fibonacci(n<span class="op">-</span><span class="num">1</span>) <span class="op">+</span> fibonacci(n<span class="op">-</span><span class="num">2</span>)

result <span class="op">=</span> fibonacci(<span class="num">6</span>)
<span class="fn">print</span>(result)</code></pre>
          <div class="preview-trace">
            <div class="trace-row active">
              → line 6 &nbsp;<span class="trace-var">n = 6</span>
            </div>
            <div class="trace-row">
              → line 1 &nbsp;<span class="trace-var">n = 6</span>
            </div>
            <div class="trace-row">
              → line 4 &nbsp;<span class="trace-var">calls fibonacci(5)</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Features -->
    <section class="features">
      <div class="section-inner">
        <p class="section-label">Why CodeLume</p>
        <h2 class="section-title">Everything you need to understand code</h2>
        <div class="feature-grid">
          <div v-for="f in features" :key="f.title" class="feature-card">
            <div class="feature-icon" v-html="f.icon"></div>
            <h3>{{ f.title }}</h3>
            <p>{{ f.desc }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- How it works -->
    <section class="how-it-works">
      <div class="section-inner">
        <p class="section-label">How it works</p>
        <h2 class="section-title">Up and running in minutes</h2>
        <div class="steps-row">
          <div v-for="s in steps" :key="s.num" class="step-card">
            <div class="step-num">{{ s.num }}</div>
            <h3>{{ s.title }}</h3>
            <p>{{ s.desc }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- CTA Banner -->
    <section class="cta-banner">
      <div class="section-inner cta-inner">
        <h2>Ready to see your code come alive?</h2>
        <p>
          Join learners who are already visualizing, understanding, and
          improving.
        </p>
        <router-link
          v-if="!isauthenticated"
          to="/register"
          class="btn-hero-primary"
          >Start for free</router-link
        >
      </div>
    </section>

    <!-- Footer -->
    <footer class="landing-footer">
      <span class="footer-brand">CodeLume</span>
      <span class="footer-copy">Built with FastAPI &amp; Vue 3</span>
    </footer>
  </div>
</template>

<style scoped>
.landing {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

/* ── Hero ── */
.hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 4rem;
  padding: 5rem 6rem 5rem;
  background: var(--gradient-hero);
  border-bottom: 1px solid var(--border);
  flex-wrap: wrap;
  transition: background 0.35s ease;
}

.hero-inner {
  max-width: 520px;
  flex: 1 1 380px;
}

.hero-badge {
  display: inline-block;
  font-size: 0.78rem;
  font-weight: 600;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: var(--primary);
  background: color-mix(in srgb, var(--primary) 12%, transparent);
  border: 1px solid color-mix(in srgb, var(--primary) 25%, transparent);
  padding: 0.3rem 0.8rem;
  border-radius: 100px;
  margin-bottom: 1.5rem;
}

.hero-headline {
  font-size: clamp(2.2rem, 4vw, 3.2rem);
  font-weight: 800;
  line-height: 1.15;
  letter-spacing: -1px;
  color: var(--text);
  margin-bottom: 1.25rem;
}

.gradient-text {
  background: linear-gradient(135deg, var(--primary), var(--accent));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.hero-sub {
  font-size: 1.1rem;
  color: var(--text-muted);
  line-height: 1.7;
  margin-bottom: 2rem;
}

.hero-cta {
  display: flex;
  gap: 0.75rem;
  flex-wrap: wrap;
  margin-bottom: 1rem;
}

.btn-hero-primary {
  display: inline-flex;
  align-items: center;
  background: var(--gradient-primary);
  color: #fff;
  text-decoration: none;
  padding: 0.75rem 1.75rem;
  border-radius: 10px;
  font-size: 1rem;
  font-weight: 700;
  transition:
    box-shadow 0.25s ease,
    transform 0.15s ease,
    filter 0.2s ease;
}

.btn-hero-primary:hover {
  box-shadow: var(--shadow-glow-hover);
  transform: translateY(-2px);
  filter: brightness(1.05);
}

.btn-hero-ghost {
  display: inline-flex;
  align-items: center;
  background: none;
  color: var(--text);
  text-decoration: none;
  padding: 0.75rem 1.75rem;
  border-radius: 10px;
  font-size: 1rem;
  font-weight: 600;
  border: 1px solid var(--border);
  transition:
    border-color 0.2s,
    background 0.2s,
    transform 0.15s;
}

.btn-hero-ghost:hover {
  border-color: var(--primary);
  color: var(--primary);
  transform: translateY(-1px);
}

.hero-note {
  font-size: 0.82rem;
  color: var(--text-muted);
}

/* Code preview widget */
.hero-preview {
  flex: 0 0 auto;
}

.preview-window {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: 14px;
  overflow: hidden;
  width: 340px;
  box-shadow: var(--shadow);
}

.preview-header {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.65rem 1rem;
  background: var(--bg);
  border-bottom: 1px solid var(--border);
}

.dot {
  width: 11px;
  height: 11px;
  border-radius: 50%;
}
.dot-red {
  background: #ff5f57;
}
.dot-yellow {
  background: #febc2e;
}
.dot-green {
  background: #28c840;
}

.preview-title {
  font-size: 0.78rem;
  color: var(--text-muted);
  margin-left: 0.5rem;
  font-family: "Fira Code", monospace;
}

.preview-code {
  padding: 1rem;
  font-size: 0.82rem;
  font-family: "Fira Code", "Consolas", monospace;
  line-height: 1.7;
  color: var(--text);
  overflow: auto;
  margin: 0;
}

.kw {
  color: #7c3aed;
  font-weight: 600;
}
.fn {
  color: #2563eb;
}
.num {
  color: #059669;
}
.op {
  color: var(--text-muted);
}

.preview-trace {
  padding: 0.6rem 1rem;
  border-top: 1px solid var(--border);
  font-size: 0.78rem;
  font-family: "Fira Code", monospace;
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.trace-row {
  color: var(--text-muted);
  padding: 0.2rem 0.4rem;
  border-radius: 4px;
}

.trace-row.active {
  background: color-mix(in srgb, var(--primary) 10%, transparent);
  color: var(--primary);
  font-weight: 600;
}

.trace-var {
  opacity: 0.75;
  font-size: 0.72rem;
}

/* ── Shared section styles ── */
.section-inner {
  max-width: 1040px;
  margin: 0 auto;
  padding: 0 2rem;
}

.section-label {
  text-align: center;
  font-size: 0.8rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--primary);
  margin-bottom: 0.75rem;
}

.section-title {
  text-align: center;
  font-size: clamp(1.6rem, 3vw, 2.1rem);
  font-weight: 800;
  letter-spacing: -0.5px;
  color: var(--text);
  margin-bottom: 3rem;
}

/* ── Features ── */
.features {
  padding: 5rem 0;
  background: var(--bg);
}

.feature-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 1.5rem;
}

.feature-card {
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 2rem;
  transition:
    transform 0.25s ease,
    border-color 0.25s ease,
    box-shadow 0.25s ease;
}

.feature-card:hover {
  transform: translateY(-5px);
  border-color: color-mix(in srgb, var(--primary) 45%, transparent);
  box-shadow:
    var(--shadow-lg),
    0 0 0 1px color-mix(in srgb, var(--primary) 12%, transparent);
}

.feature-icon {
  width: 52px;
  height: 52px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: color-mix(in srgb, var(--primary) 10%, transparent);
  border-radius: 12px;
  color: var(--primary);
  margin-bottom: 1.25rem;
  transition:
    background 0.25s ease,
    transform 0.25s ease;
}

.feature-card:hover .feature-icon {
  background: color-mix(in srgb, var(--primary) 16%, transparent);
  transform: scale(1.05);
}

.feature-card h3 {
  font-size: 1.05rem;
  font-weight: 700;
  margin-bottom: 0.5rem;
  color: var(--text);
}

.feature-card p {
  font-size: 0.9rem;
  color: var(--text-muted);
  line-height: 1.65;
}

/* ── How it works ── */
.how-it-works {
  padding: 5rem 0;
  background: color-mix(in srgb, var(--primary) 4%, var(--bg));
  border-top: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}

.steps-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1.5rem;
}

.step-card {
  text-align: center;
  padding: 2rem 1.5rem;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  transition:
    transform 0.25s ease,
    box-shadow 0.25s ease,
    border-color 0.25s ease;
}

.step-card:hover {
  transform: translateY(-3px);
  box-shadow: var(--shadow);
  border-color: color-mix(in srgb, var(--primary) 30%, transparent);
}

.step-num {
  font-size: 2rem;
  font-weight: 800;
  background: var(--gradient-text);
  background-size: 200% auto;
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  margin-bottom: 0.75rem;
  font-variant-numeric: tabular-nums;
  animation: gradient-flow 6s ease infinite;
}

.step-card h3 {
  font-size: 1rem;
  font-weight: 700;
  margin-bottom: 0.5rem;
  color: var(--text);
}

.step-card p {
  font-size: 0.875rem;
  color: var(--text-muted);
}

/* ── CTA Banner ── */
.cta-banner {
  padding: 5rem 0;
  background: color-mix(in srgb, var(--primary) 5%, var(--bg));
  border-top: 1px solid color-mix(in srgb, var(--primary) 15%, transparent);
  position: relative;
  overflow: hidden;
}

.cta-banner::before {
  content: "";
  position: absolute;
  inset: 0;
  background: radial-gradient(
    ellipse 60% 80% at 50% 50%,
    color-mix(in srgb, var(--primary) 8%, transparent),
    transparent
  );
  pointer-events: none;
}

.cta-inner {
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1rem;
}

.cta-inner h2 {
  font-size: clamp(1.5rem, 2.5vw, 2rem);
  font-weight: 800;
  color: var(--text);
  letter-spacing: -0.5px;
}

.cta-inner p {
  color: var(--text-muted);
  font-size: 1rem;
  margin-bottom: 0.5rem;
}

/* ── Footer ── */
.landing-footer {
  padding: 1.5rem 2rem;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.85rem;
  color: var(--text-muted);
  background: var(--bg-soft);
  margin-top: auto;
}

.footer-brand {
  font-weight: 700;
  color: var(--primary);
}

@media (max-width: 900px) {
  .hero {
    padding: 3rem 2rem;
    flex-direction: column;
    gap: 2.5rem;
  }
  .hero-preview {
    width: 100%;
  }
  .preview-window {
    width: 100%;
  }
}
</style>
