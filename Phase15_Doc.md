# Phase 15 & 16: Learning Frontend + Navbar & Landing Page

## Overview

Phase 15 complete the full-stack interactive learning experience. Phase 15 delivered the core learning frontend (views, composables, components). Phase 15 added a global `NavBar` component, a public landing page, and a dedicated authenticated home dashboard — replacing the fragmented inline navbars that existed in every view.

---

## Phase 15: Learning Frontend

### What Was Built

All frontend views, composables, and components needed to power the complete CodeLume learning workflow were implemented.

### New Composables

**`frontend/src/composables/useLearning.js`**
- `getModules()` — fetches language cards with per-language completion percentage from `GET /learn/modules`
- `getPhases(slug)` — fetches phases for a language from `GET /learn/modules/{slug}/phases`
- `getTopics(phaseId)` — fetches topic list for a phase from `GET /learn/phases/{id}/topics`
- `getTopic(slug)` — fetches full topic detail from `GET /learn/topics/{slug}`
- `markComplete(slug)` / `unmarkComplete(slug)` — progress tracking
- `getProgress()` — full per-language, per-phase breakdown from `GET /learn/progress`

**`frontend/src/composables/useCompiler.js`**
- `run(code, language)` — POST to `/compiler/run`, returns `RunOutput`
- `check(code, language, expectedOutput)` — POST to `/compiler/check`, returns `CheckOutput`

**`frontend/src/composables/useExplainer.js`**
- `analyze(code, language)` — POST to `/explainer/analyze`, returns concept list + explanation
- `getConcept(name, language)` — GET `/explainer/concept/{name}`, returns concept detail

### New Views

| View | Route | Description |
|------|-------|-------------|
| `HomeView.vue` | `/` | Module cards with progress bars, quick-links |
| `ModuleView.vue` | `/learn/:language` | Phase list with per-phase completion |
| `PhaseView.vue` | `/learn/:language/:phase` | Topic list with completion checkmarks |
| `TopicView.vue` | `/learn/:language/:phase/:slug` | Theory (Markdown) + live visualizer + quiz + challenge + mark complete |
| `CompilerView.vue` | `/compiler` | Unified editor: Run, Visualize, and Explain in one view |
| `ExplainerView.vue` | `/explainer` | Code input → concept chips → `ConceptPanel` slide-in |
| `ProgressView.vue` | `/progress` | Overall + per-language + per-phase progress display |

### New Components

**`frontend/src/components/ConceptPanel.vue`**
- Slide-in panel that renders full concept detail from the explainer API
- Props: `concept` (object), `language` (string)
- Emits: `close`

### Router

`frontend/src/router/index.js` was expanded from 2 routes to 11 routes, with `meta: { requiresAuth: true }` enforced on progress-related and auth-required routes.

### Dependencies Added

```bash
npm install marked
```

`marked` is used in `TopicView.vue` to render `topic.content` (Markdown stored in the database) into HTML via `marked.parse()`.

---

## Phase 15: Global Navbar, Landing Page & Auth-Gated Dashboard

### Problem

Every view contained a duplicated inline `<nav class="navbar">` block with its own CSS and static link list. There was no landing page for unauthenticated visitors, and no dedicated authenticated home dashboard.

### What Was Built

#### `frontend/src/components/NavBar.vue` (new)

A global sticky navbar rendered in `App.vue` above `<router-view />`. Auth-aware — re-checks `localStorage.token` on every route change.

**Unauthenticated state:**
- Brand logo → `/`
- Theme toggle (sun / moon)
- Login link
- Register button (primary style)

**Authenticated state:**
- Brand logo → `/`
- Theme toggle
- Home → `/home`
- Learn dropdown (hover) → Python `/learn/python`, Java `/learn/java`
- Explainer → `/explainer`
- Visualizer → `/visualizer`
- Logout (clears token, redirects to `/`)

Theme changes are persisted to `localStorage` and dispatched via a `codelume:theme` custom event so that views like `DashboardView` (which pass theme to Monaco Editor) can react without being coupled to the NavBar.

#### `frontend/src/views/LandingView.vue` (new)

Public marketing landing page served at `/`.

Sections:
- **Hero** — Headline, sub-headline, "Get started free" CTA, "Log in" ghost button, decorative code-trace preview widget
- **Features** — 3 feature cards: Step-by-Step Visualizer, Structured Curriculum, AI Code Explainer
- **How It Works** — 3-step numbered cards
- **CTA Banner** — Secondary call to action
- **Footer** — Brand + tech attribution

#### `frontend/src/views/HomeView.vue` (reworked)

Moved from `/` to `/home` (requires auth). Serves as the authenticated user dashboard.

Contents:
- **Learning Progress section** — Per-language cards, each showing: language icon (SVG), name, overall completion %, per-phase mini progress bars with percentage labels, overall progress bar, completed/total count, "Continue →" CTA
- **Quick Access section** — Shortcut cards for Explainer, Visualizer, and History
- **"View full progress report"** button linking to `/progress`

#### Language Icons

Two SVG icon files created in `frontend/public/`:
- `python-icon.svg` — Python logo (blue/yellow intertwined snakes, brand colors `#306998` / `#ffd43b`)
- `java-icon.svg` — Java logo (orange coffee cup with steam, brand color `#e76f00`)

Icons are referenced using `mod.slug` to construct the URL: `/${mod.slug}-icon.svg`.

### Router Changes

| Route | Before | After |
|-------|--------|-------|
| `/` | `HomeView` (public) | `LandingView` (public) |
| `/home` | — | `HomeView` (requiresAuth) |
| All others | Unchanged | Unchanged |

Login redirect after successful auth was already using `{ name: 'home' }`, which now correctly resolves to `/home`.

### Inline Navbar Removal

All 9 views that contained inline `<nav class="navbar">` blocks had them stripped:

| View | Change |
|------|--------|
| `DashboardView.vue` | Nav removed; language select, example select, connection dot moved to editor panel toolbar; AI toggle moved to right panel header; `useRouter`/`logout`/`toggleTheme`/`isLoggedIn` removed from script; theme synced via `codelume:theme` event; height changed to `calc(100vh - 62px)` |
| `ExplainerView.vue` | Nav and related CSS removed; `isLoggedIn` ref removed |
| `ModuleView.vue` | Nav removed; breadcrumb updated to link to `/home` |
| `PhaseView.vue` | Nav removed; breadcrumb updated to link to `/home` |
| `TopicView.vue` | Nav removed; breadcrumb updated to link to `/home`; `isLoggedIn` retained (used in `completeTopic()`) |
| `ProgressView.vue` | Nav removed; `isLoggedIn` ref removed |
| `HistoryView.vue` | Nav removed; `logout` function removed; `isLoggedIn` ref removed |
| `LoginView.vue` | Nav removed; navbar CSS stripped |
| `RegisterView.vue` | Nav removed; navbar CSS stripped |
| `CompilerView.vue` | Nav removed; `isLoggedIn` ref removed |

All affected views have `min-height` adjusted to `calc(100vh - 62px)` to account for the global navbar height.

### Emoji Cleanup

All emoji removed from `HomeView.vue`: heading, progress button, and quick-link icons replaced with clean text / Unicode arrow `→`. Language card icons replaced with `<img>` tags pointing to SVG files.

---

## Files Changed Summary

### Created
- `frontend/src/components/NavBar.vue`
- `frontend/src/views/LandingView.vue`
- `frontend/public/python-icon.svg`
- `frontend/public/java-icon.svg`
- `frontend/src/composables/useLearning.js`
- `frontend/src/composables/useCompiler.js`
- `frontend/src/composables/useExplainer.js`
- `frontend/src/components/ConceptPanel.vue`
- `frontend/src/views/ModuleView.vue`
- `frontend/src/views/PhaseView.vue`
- `frontend/src/views/TopicView.vue`
- `frontend/src/views/CompilerView.vue`
- `frontend/src/views/ExplainerView.vue`
- `frontend/src/views/ProgressView.vue`

### Modified
- `frontend/src/App.vue` — Added `<NavBar />`
- `frontend/src/router/index.js` — Updated route map
- `frontend/src/views/HomeView.vue` — Reworked as auth dashboard
- `frontend/src/views/DashboardView.vue` — Nav stripped, toolbar restructured
- `frontend/src/views/HistoryView.vue` — Nav stripped
- `frontend/src/views/LoginView.vue` — Nav stripped
- `frontend/src/views/RegisterView.vue` — Nav stripped

---

## Verification

Vite dev server (`npm run dev`) starts cleanly with zero build errors across all modified views.
