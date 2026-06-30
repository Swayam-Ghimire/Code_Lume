# CodeLume — Project Workflow

How every feature flows from user action to server response and back to the UI.

---

## System Architecture Overview

```
Browser (Vue 3 + Vite — localhost:5173)
        │
        ├── HTTP (Axios)      ──►  FastAPI (localhost:8000)
        │                              │
        └── WebSocket (ws://)  ──►     │
                                       ├── SQLite (codelume.db)
                                       ├── Piston API (localhost:2000)  ← compiler
                                       └── LLM Provider API             ← AI features
```

---

## 1. Authentication Workflow

### Register

```
User fills Register form
  → POST /auth/register { name, email, password }
    → user_repo.get_by_email()  ─ if exists → 400 "Email already registered"
    → security.hash_password(password)
    → user_repo.create_user()
    ← 201 { id, name, email, created_at }
  → Router.push('/login')
```

### Login

```
User fills Login form
  → POST /auth/login { email, password }
    → user_repo.get_by_email()  ─ if not found → 401
    → security.verify_password()  ─ if wrong → 401
    → security.create_access_token(user.id, expires_in=60min)
    ← 200 { access_token, token_type: "bearer" }
  → localStorage.setItem('token', access_token)
  → Router.push('/home')
```

### Auth guard (every protected page)

```
User navigates to /home, /visualizer, /learn/*, etc.
  → router.beforeEach() checks localStorage.getItem('token')
    ─ token missing → redirect to /login
    ─ token present → allow navigation

  On any API call:
    → api.js interceptor adds: Authorization: Bearer <token>
    ← 401 from server → api.js interceptor clears token → redirect to /login
```

### WebSocket auth

```
Frontend connects to ws://localhost:8000/ws/analyze
  → Sends START message: { type: "START", code, language, token: "<JWT>", breakpoints: [] }
    → ws.py decodes token → gets user_id
    ─ invalid token → sends ERROR message → closes connection
    ─ valid → begins execution streaming
```

---

## 2. Visualizer Workflow (WebSocket)

The visualizer is the core feature — it streams code execution step by step in real time.

```
User writes code in Monaco Editor → clicks "Visualize"
  │
  ├─ useWebSocketAnalyzer.startAnalysis(code, breakpoints, language)
  │     → opens WebSocket to ws://localhost:8000/ws/analyze
  │     → sends START { code, language, token, breakpoints }
  │
  └─ Server: ws.py receives START
       → get_adapter(language)  ── gets PythonAdapter or JavaAdapter
       → adapter.validate(code) ── syntax check
         ─ invalid → sends ERROR { message } → closes
       → adapter.simulate_stream(code, on_step, get_input, wait_resume, breakpoints)
           ├─ For each executed line:
           │     on_step(ExecutionStep) →
           │       server sends STEP { line, variables, call_stack, heap, output, ... }
           │         → frontend: steps.value.push(step)
           │         → ExecutionPlayback component renders the step
           │
           ├─ If input() is encountered:
           │     server sends INPUT_REQUIRED { prompt }
           │       → frontend: InputModal appears
           │       → user types value → sends INPUT { value }
           │         → get_input() resolves → simulator continues
           │
           ├─ If breakpoint line reached:
           │     server sends BREAKPOINT_HIT { line }
           │       → frontend: resume button appears
           │       → user clicks Resume → sends RESUME
           │         → wait_resume() resolves → simulator continues
           │
           └─ After all lines:
                 → analysis_repo.create_analysis(code, language, steps, complexity)
                 → server sends DONE { complexity }
                   → frontend: analyzing.value = false
```

---

## 3. Learning Workflow

### Browsing curriculum

```
User visits /home (authenticated)
  → HomeView mounts
  → useLearning.getModules()  →  GET /learn/modules
       → language_repo.get_all()
       → for each language: progress_repo.completion_stats(user_id, language_id)
       ← [{ slug, name, icon, total_topics, completion_pct }, ...]
  → HomeView renders language cards with progress bars

User clicks a language card → /learn/python
  → ModuleView mounts
  → useLearning.getPhases('python')  →  GET /learn/modules/python/phases
       → language_repo.get_by_slug('python')
       → phase_repo.get_by_language_id(language.id)
       → for each phase: progress_repo.phase_stats(user_id, phase.id)
       ← [{ id, name, slug, description, completed_count, topic_count, completion_pct }, ...]

User clicks a phase → /learn/python/fundamentals
  → PhaseView mounts
  → useLearning.getTopics(phase.id)  →  GET /learn/phases/{id}/topics
       → topic_repo.get_by_phase_id(phase_id)
       → for each topic: progress_repo.is_completed(user_id, topic.id)
       ← [{ id, title, slug, difficulty, is_completed }, ...]

User clicks a topic → /learn/python/fundamentals/variables
  → TopicView mounts
  → useLearning.getTopic('variables')  →  GET /learn/topics/variables
       → topic_repo.get_by_slug('variables')
       → progress_repo.is_completed(user_id, topic.id)
       → topic_repo.get_sibling_topics(topic)  ← for prev/next navigation
       ← { title, content (Markdown), syntax_example, live_example,
            quiz_code, quiz_answer, challenge_desc, challenge_start,
            challenge_out, is_completed, prev_topic, next_topic }
  → TopicView renders: Theory → Syntax → Live Example → Quiz → Challenge → Mark Complete
```

### Completing a topic

```
User solves Challenge → challenge passes (challengePassed = true)
  → "Mark as Complete" button becomes enabled
  → User clicks it
  → useLearning.markComplete(slug)  →  POST /learn/topics/{slug}/complete
       → topic_repo.get_by_slug(slug)
       → progress_repo.mark_complete(user_id, topic.id)
       ← { topic_id, completed_at }
  → isCompleted.value = true  →  "Done" badge appears on topic title
  → HomeView progress bars update on next visit
```

---

## 4. Challenge / Compiler Workflow

```
User writes code in Challenge editor → clicks "Check Answer"
  → useCompiler.check(code, language, topic.challenge_out)
  → POST /compiler/check { code, language, expected_output }
       → compiler_service.check_output(code, language, expected_output)
            → compiler_service.run_code(code, language)
                 → POST http://localhost:2000/api/v2/piston/execute
                      { language, version, files: [{ name, content: code }] }
                 ← { run: { stdout, stderr, exit_code } }
            → actual = run.stdout.strip()
            → passed = (actual == expected_output.strip())
       ← CheckOutput { passed, actual_output, expected_output, stderr, ... }
  → if passed: challengePassed = true → "Mark as Complete" unlocks
  → if failed: shows "Got: X — Expected: Y"
  → if error: shows compiler error message
```

---

## 5. Code Explainer Workflow

```
User pastes code → clicks "Analyze Code"
  → useExplainer.analyze(code, language)
  → POST /explainer/analyze { code, language }
       → explainer_service.analyze_code(code, language, db)
            → topic_repo.get_all_slugs_for_language(language)  ← curriculum context
            → get_provider()  ← from factory (reads LLM_PROVIDER env)
            → provider.generate_explanation(
                prompt_override=build_concept_detection_prompt(code, language, topic_slugs)
              )
              ← LLM returns JSON: { explanation, concepts: [{ name, slug, confidence }] }
            → _parse_llm_json()  ← robust parsing with fallback
       ← ExplainerOutput { explanation, concepts: [...], error? }
  → Renders: explanation text + concept chips

User clicks a concept chip (e.g. "for-loop")
  → useExplainer.getConcept('for-loop', 'python')
  → GET /explainer/concept/for-loop?language=python
       → explainer_service.explain_concept('for-loop', 'python', db)
            → topic_repo.find_by_slug('for-loop')  ← links to curriculum
            → provider.generate_explanation(
                prompt_override=build_concept_detail_prompt('for-loop', 'python')
              )
            ← ConceptDetailOutput { name, description, syntax_example, code_example, topic_slug }
       → if topic_slug found: includes link to learning topic
  → ConceptPanel slide-in shows concept detail + link to topic
```

---

## 6. AI Insights Workflow (Visualizer)

```
User enables "AI Insights" toggle in Visualizer → clicks Visualize
  → After WebSocket execution completes:
  → POST /code/ai-explain { code, language, ai_mode: true }
       → analysis_service performs full HTTP analysis (same as below)
       → ai_service.generate_ai_explanation(analysis_id, code, language, steps)
            → get_provider()
            → provider.generate_explanation(
                prompt_override=build_explanation_prompt(code, language)
              )
            ← ai_explanation markdown string
       → ai_response_repo.create(analysis_id, explanation, prompt_type)
       ← { explanation }
  → Renders AI explanation Markdown in right panel below execution trace
```

---

## 7. Progress Tracking Workflow

```
User visits /progress
  → ProgressView mounts
  → useLearning.getProgress()  →  GET /learn/progress
       → language_repo.get_all()
       → for each language:
            → phase_repo.get_by_language_id()
            → for each phase:
                 → topic_repo.get_by_phase_id()
                 → progress_repo.completed_topics_in_phase(user_id, phase.id)
            → aggregate: completed / total per phase, per language
       → aggregate: overall completed / total
       ← ProgressResponse {
            total_completed, total_topics, overall_pct,
            languages: [
              { name, slug, completed, total, pct,
                phases: [{ id, name, slug, completed, total, pct }]
              }
            ]
          }
  → ProgressView renders: overall bar → per-language bars → per-phase bars with links
```

---

## 8. Data Flow Summary

```
┌─────────────────────────────────────────────────────────┐
│                       BROWSER                           │
│                                                         │
│  Views          Composables         api.js (Axios)      │
│  ──────         ──────────         ──────────────────   │
│  HomeView   →   useLearning    →   GET /learn/modules   │
│  TopicView  →   useLearning    →   GET /learn/topics/*  │
│  TopicView  →   useCompiler    →   POST /compiler/check │
│  Dashboard  →   useWebSocket   →   WS  /ws/analyze      │
│  Explainer  →   useExplainer   →   POST /explainer/*    │
└───────────────────────────┬─────────────────────────────┘
                            │ HTTP / WebSocket
┌───────────────────────────▼─────────────────────────────┐
│                     FASTAPI SERVER                      │
│                                                         │
│  Routes  →  Services  →  Repositories  →  SQLite        │
│                    ↓                                    │
│              External APIs                              │
│         ┌────────────────────┐                          │
│         │  Piston (port 2000)│  ← compiler/check/run   │
│         │  LLM Provider      │  ← AI explanation        │
│         └────────────────────┘                          │
└─────────────────────────────────────────────────────────┘
```

---

## 9. File → Feature Map

| Feature     | Frontend files                                                               | Backend files                                                            |
| ----------- | ---------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| Auth        | `LoginView`, `RegisterView`, `api.js`                                        | `auth.py`, `security.py`, `user_repo.py`                                 |
| Visualizer  | `DashboardView`, `useWebSocketAnalyzer`, `ExecutionPlayback`, `MonacoEditor` | `ws.py`, `languages/`, `analysis_repo.py`                                |
| Learning    | `HomeView`, `ModuleView`, `PhaseView`, `TopicView`, `useLearning`            | `learn.py`, `language_repo`, `phase_repo`, `topic_repo`, `progress_repo` |
| Compiler    | `CompilerView`, `TopicView` (challenge), `useCompiler`                       | `compiler.py`, `compiler_service.py`                                     |
| Explainer   | `ExplainerView`, `ConceptPanel`, `useExplainer`                              | `explainer.py`, `explainer_service.py`                                   |
| AI Insights | `DashboardView` (AI toggle)                                                  | `code.py`, `ai_service.py`, `step_ai_service.py`, `llm/`                 |
| Progress    | `HomeView`, `ProgressView`, `useLearning`                                    | `learn.py`, `progress_repo.py`                                           |
| NavBar      | `NavBar.vue`, `App.vue`, `router/index.js`                                   | —                                                                        |
