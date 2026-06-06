# Phase 10: Multi-Language Architecture - CodeLume

## Overview

Phase 10 introduces a language plugin architecture that removes all Python-only
assumptions from the API layer. The backend now routes all validation, simulation,
and complexity analysis through a language registry, and the frontend loads its
language selector dynamically from the backend.

Supported languages in this phase:
- Python 3 (full AST simulation, input(), breakpoints)
- Java 17 (AST simulation via javalang, step-by-step)

---

## Architecture: Three-Layer Plugin Model

```
┌─────────────────────────────────────────────────────────────┐
│  API Layer  (code.py, ws.py)                                │
│  Receives HTTP/WebSocket messages.                          │
│  Asks the registry for the right adapter.                   │
│  Never imports any language-specific code directly.         │
└────────────────────────┬────────────────────────────────────┘
                         │ get_adapter(language_id)
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  Language Registry  (languages/registry.py)                 │
│  Maps language_id strings to adapter instances.             │
│  Single source of truth for supported languages.            │
└────────────────────────┬────────────────────────────────────┘
                         │ adapter.validate() / .simulate() / etc.
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  Language Adapters  (languages/python/, languages/java/, ...)│
│  Each adapter is fully self-contained.                      │
│  All implement BaseLanguageAdapter interface.               │
└─────────────────────────────────────────────────────────────┘
```

---

## Files Created / Modified

### New Files

| File | Purpose |
|------|---------|
| `backend/app/languages/base.py` | BaseLanguageAdapter contract and metadata serialization |
| `backend/app/languages/registry.py` | Registry and adapter lookup |
| `backend/app/languages/python/adapter.py` | Python adapter wrapper |
| `backend/app/languages/java/adapter.py` | Java adapter (javalang AST) |
| `backend/app/languages/java/simulator.py` | Java AST simulator |
| `backend/app/languages/java/explainer.py` | Java step explainer |
| `backend/app/languages/java/complexity.py` | Java AST complexity estimator |
| `backend/alembic/versions/xxxx_language_index.py` | Index on analyses.language |
| `Phase10_Doc.md` | This phase documentation |

### Moved Files

| File | New Location |
|------|--------------|
| `backend/app/engine/simulator.py` | `backend/app/languages/python/simulator.py` |
| `backend/app/engine/explainer.py` | `backend/app/languages/python/explainer.py` |
| `backend/app/engine/complexity.py` | `backend/app/languages/python/complexity.py` |

### Modified Files

| File | Changes |
|------|---------|
| `backend/app/services/analysis_service.py` | Language-agnostic pipeline using adapters |
| `backend/app/schemas/code.py` | Added `language` field to requests |
| `backend/app/api/code.py` | Added `GET /code/languages`, language-aware validate/analyze |
| `backend/app/api/ws.py` | Language-aware START handling and adapter dispatch |
| `frontend/src/views/DashboardView.vue` | Language selector, dynamic default code, language-aware validation and WS start |
| `frontend/src/composables/useWebSocketAnalyzer.js` | START message now includes language |

---

## Key Implementation Details

### BaseLanguageAdapter Contract

- `validate()` must be fast and non-executing (called on debounced keystrokes).
- `simulate()` must never raise exceptions - return error steps instead.
- `simulate_stream()` streams steps and handles breakpoints via callbacks.
- `supports_input()` and `supports_breakpoints()` expose feature support to the UI.

### Language Registry

- Single source of truth for supported languages.
- `get_adapter()` is the only place that maps language_id to an adapter.
- Adding a new language requires one adapter file and one registry line.

### Java Execution

- Parses with javalang and simulates execution using an interpreter.
- Produces step-by-step traces consistent with the Python engine.

### Java Subset (v1)

Supported:
- Primitive types and String variables
- Arrays, array access, and `.length`
- Arithmetic, comparison, and boolean operators
- String concatenation with `+`
- `if / else if / else`
- `for`, enhanced `for`, and `while` loops
- `++` / `--` (prefix and postfix)
- Static methods and `return`
- `System.out.print` / `System.out.println`

Out of scope:
- Scanner / System.in input
- Collections (ArrayList, HashMap), generics
- Exceptions (try/catch/throw)
- Classes beyond single `Main`
- Lambdas and streams

---

## Verification Checklist

### Architecture
- [ ] engine/ folder removed
- [ ] No imports from app.engine.* remain
- [ ] API layer contains no language-specific logic
- [ ] Adding a 4th language requires only: adapter file + registry line

### Python (Regression)
- [ ] Bubble sort still produces correct trace
- [ ] Set comprehension works without HTTP 500
- [ ] OOP (class Person) works end to end
- [ ] input() modal appears and resumes correctly
- [ ] History saves after WebSocket execution

### Java
- [ ] Selecting Java switches Monaco to Java mode
- [ ] Bubble sort simulates step-by-step
- [ ] Syntax error returns error with line number

### Frontend
- [ ] Language selector visible in navbar
- [ ] Switching language clears trace and loads default code
- [ ] Validate endpoint receives correct language
- [ ] WebSocket START message includes language

---

## Known Limitations

1. Java subset is intentionally limited (no Scanner, generics, exceptions, or streams).
2. History cards do not yet display language badges.
