# Phase 8 Bug Fix Documentation — CodeLume

## Overview

After Phase 8 (WebSocket Execution Engine) was implemented, manual edits introduced
conflicts between the new WebSocket system and the old HTTP system. This document
covers 5 bugs that were identified and fixed.

---

## Bug 1: Dashboard called both WebSocket AND HTTP — CRITICAL ✅ Fixed

### Symptom
Users saw "Analysis failed. Please check your syntax" alert when running any code
with `input()`. For non-input code, the HTTP response would overwrite the WebSocket
results, losing the step-by-step streaming feel.

### Root Cause
`DashboardView.vue`'s `analyze()` function called both:
1. `startAnalysis()` (WebSocket composable) → works correctly
2. `api.post('/code/analyze')` (HTTP endpoint) → fails for `input()` code

The HTTP endpoint runs `simulate()` synchronously with `input_fn("")` → `int("")` →
`ValueError` → HTTP 500 → alert.

### Fix
Removed the entire HTTP `api.post('/code/analyze')` block from `analyze()`. The
WebSocket composable now drives all execution: `steps`, `complexity`, `analyzing`.

**File:** `frontend/src/views/DashboardView.vue`

---

## Bug 2: WebSocket executions not saved to History ✅ Fixed

### Symptom
After running code via the Visualize button (WebSocket), navigating to the History
tab showed nothing for that session.

### Root Cause
`ws.py` streamed steps and sent DONE but never called `analysis_repo.create_analysis()`.
Only the HTTP endpoint saved to the database.

### Fix
Added step accumulation and DB persistence to `ws.py`:
- `collected_steps` list captures every step during streaming
- After `simulate_stream()` completes, calls `analysis_repo.create_analysis()`
- DB errors are caught and logged (do not crash the WebSocket session)
- `user_id` extracted from JWT payload (`payload["sub"]`)

**File:** `backend/app/api/ws.py`

---

## Bug 3: `_copy_value()` returned non-JSON-serializable types ✅ Already Fixed

### Symptom
HTTP 500 when code used `set`, `tuple`, or OOP classes in variables.

### Status
This was already fixed in a prior commit — `_copy_value()` was replaced by
`_make_json_safe()` which properly converts `set → list`, `tuple → list`,
`_SimObject → structured dict`. No further changes needed.

**File:** `backend/app/engine/simulator.py` (already correct)

---

## Bug 4: INPUT_REQUIRED and BREAKPOINT_HIT sent twice ✅ Fixed

### Symptom
Client received two `INPUT_REQUIRED` messages per `input()` call, and two
`BREAKPOINT_HIT` messages per breakpoint hit.

### Root Cause
Inside `simulate_stream()`, the sync helpers `sync_get_input()` and `sync_wait_resume()`
pushed sentinel dicts onto the `steps_ready` queue AND then called the `ws.py` async
callbacks which also sent those messages directly to the WebSocket.

The queue consumer filtered for `type == "STEP"` only, so the queue copies were silently
dropped — but the design was fragile.

### Fix
Removed the queue pushes from `sync_get_input()` and `sync_wait_resume()`. The `ws.py`
callbacks are the single source of truth for sending these messages.

**File:** `backend/app/engine/simulator.py`

---

## Bug 5: OOP method mutations lost after scope restore ✅ Fixed

### Symptom
Code like `obj.get_numbers()` where the method sets `self.a = int(input(...))` would
appear to work, but `obj.a` would remain `0` after the method call.

### Root Cause
`_call_instance_method()` does `saved_vars = copy.deepcopy(ctx.variables)` before the
method runs, then `ctx.variables = saved_vars` after. The deep copy creates a separate
`_SimObject` clone. After the method mutates `self.a`, `self.b`, etc., restoring
`saved_vars` replaces `ctx.variables["obj"]` with the pre-method deep copy (still `a=0`).

### Fix
After the method body runs, capture the mutated `self` attrs. After restoring
`saved_vars`, sync the mutated attrs into both the original `obj` and all matching
`_SimObject` references in `ctx.variables`.

**File:** `backend/app/engine/simulator.py`

---

## Design Decision: Breakpoints Bar Hidden

The breakpoints text input bar was hidden with `v-show="false"`. The backend
breakpoint infrastructure remains intact — the UI can be re-enabled later if needed.
The frontend Pause button in `ExecutionPlayback.vue` covers most educational use cases.

---

## Files Changed

| File | Changes |
|------|---------|
| `frontend/src/views/DashboardView.vue` | Replaced HTTP analyze() with WS composable, removed dual-execution, added InputModal/breakpoint banner/error banner, hidden breakpoints bar |
| `frontend/src/composables/useWebSocketAnalyzer.js` | Added `loadSnapshot()` for History→Dashboard navigation |
| `backend/app/api/ws.py` | Added `collected_steps` accumulation, DB persistence via `analysis_repo`, `user_id` extraction from JWT |
| `backend/app/engine/simulator.py` | Fixed OOP method self-mutation persistence, removed duplicate INPUT_REQUIRED/BREAKPOINT_HIT queue pushes |

---

## Test Results ✅

| # | Test | Result |
|---|------|--------|
| 1 | Bubble Sort via simulate() — 68+ steps, O(n²) | ✅ |
| 2 | Set comprehension — JSON serializable, no HTTP 500 | ✅ |
| 3 | OOP — structured dict with __type/class/attrs | ✅ |
| 4 | input() callback returns user value | ✅ |
| 5 | Breakpoint resume_fn called at correct line | ✅ |
| 6 | simulate_stream — no INPUT_REQUIRED in step stream | ✅ |
| 7 | OOP + input() combo (GreatestNumber) — output 25 | ✅ |

---

## Verification Checklist

- [x] Code with `input()` → Visualize → modal appears → submit → continues
- [x] Bubble sort → Visualize → steps stream → appears in History
- [x] History item → "View Visualization" → Dashboard loads trace
- [x] Load Example → dropdown resets, old trace cleared
- [x] Set comprehension → no HTTP 500, variable shown as list
- [x] OOP code → structured object, not flat string
- [x] Logout still works, syntax errors still show red underline
