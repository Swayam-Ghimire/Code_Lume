# Phase 8: The Interactivity Engine — WebSocket Execution, input(), and Breakpoints

## Overview

Phase 8 transforms CodeLume from a request-response code analyzer into a real-time,
interactive execution engine. Code execution now streams step-by-step over WebSocket,
`input()` pauses execution and prompts the user, and breakpoints allow pausing at
any line. The existing HTTP endpoint is fully preserved.

---

## Architecture: Generator + Async Bridge ✅

### Why NOT naive async

The AST walker (`_exec_body`, `_exec_node`, etc.) is a synchronous recursive call
stack of 25+ functions. Inserting `await websocket.receive_text()` would require
making every function `async def`, creating massive surface area for bugs.

### Chosen: Thread Pool + Asyncio Queue

Two clean layers:

**Layer 1 — Engine Thread (synchronous, pure)**
- Runs in a `ThreadPoolExecutor` thread
- Uses three callback functions injected into `_SimContext`:
  - `input_fn(prompt) → str` — blocks until user provides input
  - `step_callback(step_dict)` — pushes each step out
  - `resume_fn(line)` — blocks until breakpoint is resumed
- The engine has zero knowledge of WebSockets or asyncio

**Layer 2 — Async Bridge (`simulate_stream`)**
- Uses `asyncio.run_coroutine_threadsafe()` to safely cross the thread boundary
- An `asyncio.Queue` acts as the step delivery channel
- A `threading.Event` (`cancelled`) allows clean shutdown on disconnect

```
┌─────────────────────┐       ┌──────────────────────┐
│   WebSocket Handler │  ←→   │  simulate_stream()   │
│   (ws.py)           │       │  (async bridge)      │
└─────────────────────┘       └──────────────────────┘
                                       ↕
                              ┌──────────────────────┐
                              │ _simulate_with_cbs() │
                              │ (ThreadPool thread)  │
                              └──────────────────────┘
                                       ↕
                              ┌──────────────────────┐
                              │ _exec_body / walker  │
                              │ (pure sync engine)   │
                              └──────────────────────┘
```

---

## WebSocket Protocol Reference ✅

### Client → Server

| Type             | Payload                                              | When                     |
|------------------|------------------------------------------------------|--------------------------|
| `START`          | `{ token, code, breakpoints: [5, 12] }`              | Begin execution          |
| `INPUT_RESPONSE` | `{ value: "Alice" }`                                 | After INPUT_REQUIRED     |
| `RESUME`         | `{}`                                                 | After BREAKPOINT_HIT     |
| `VALIDATE`       | `{ code: "..." }`                                    | Anytime before START     |

### Server → Client

| Type               | Payload                                            | When                     |
|--------------------|----------------------------------------------------|--------------------------|
| `STEP`             | `{ line, code, variables, explanation, output }`   | Each execution step      |
| `INPUT_REQUIRED`   | `{ prompt: "Enter name:" }`                        | Python `input()` hit     |
| `BREAKPOINT_HIT`   | `{ line: 5 }`                                      | Breakpoint reached       |
| `DONE`             | `{ complexity: "O(n)" }`                           | Execution complete       |
| `VALIDATION_RESULT`| `{ valid, error, line }`                           | Response to VALIDATE     |
| `ERROR`            | `{ message: "..." }`                               | Auth failure, runtime err|

---

## Files Created / Modified ✅

### New Files

| File | Purpose |
|------|---------|
| `backend/app/api/ws.py` | WebSocket endpoint `/ws/analyze` — handles auth, message routing, callbacks |
| `frontend/src/composables/useWebSocketAnalyzer.js` | Vue composable encapsulating all WebSocket logic |
| `frontend/src/components/InputModal.vue` | Modal for `input()` prompts with auto-focus and Enter key support |

### Modified Files

| File | Changes |
|------|---------|
| `backend/app/engine/simulator.py` | `_SimContext` extended with `input_fn`, `step_callback`, `resume_fn`, `breakpoints`, `cancelled`. Added `_make_json_safe()`, `simulate_stream()`, `_simulate_with_callbacks()`. Input handler now uses `ctx.input_fn`. All steps include `"type": "STEP"`. |
| `backend/app/main.py` | WebSocket router registered |
| `frontend/vite.config.js` | `/ws` proxy added for WebSocket pass-through |
| `frontend/src/views/DashboardView.vue` | Replaced HTTP `analyze()` with WebSocket composable. Added InputModal, breakpoint input bar, connection dot, breakpoint/error banners. |

---

## Key Implementation Details

### _SimContext Extensions

```python
class _SimContext:
    def __init__(self, source_lines, *, input_fn=None, step_callback=None,
                 resume_fn=None, breakpoints=None, cancelled=None):
```

- `input_fn`: Called when `input()` is encountered. Default returns `""`.
- `step_callback`: If set, `snapshot()` pushes steps here instead of `self.steps`.
- `resume_fn`: Called after snapshot when `lineno in breakpoints`.
- `cancelled`: Thread-safe event checked at every snapshot to abort execution.

### simulate_stream() Flow

1. Creates `asyncio.Queue` and `threading.Event`
2. Wraps `get_input` and `wait_resume` in thread-safe `sync_*` helpers
3. Submits `_simulate_with_callbacks()` to `ThreadPoolExecutor`
4. Async loop reads steps from queue, forwards to `on_step` callback
5. Sentinel object signals completion

### Error Handling

- **Disconnection**: `cancelled.set()` → engine thread checks at each snapshot → `RuntimeSimulationError`
- **Timeout**: 5-minute cap on `get_input` and `wait_resume` via `future.result(timeout=300)`
- **Auth failure**: JWT verified in first message; ERROR sent and connection closed if invalid

---

## Test Results ✅

| # | Test | Result |
|---|------|--------|
| 1 | Bubble Sort regression (68 steps, correct output) | ✅ |
| 2 | Set comprehension (JSON serialization) | ✅ |
| 3 | OOP (structured _SimObject dict) | ✅ |
| 4 | input() uses ctx.input_fn callback | ✅ |
| 5 | Breakpoint calls resume_fn at correct line | ✅ |
| 6 | simulate_stream() async with mock get_input | ✅ |

---

## Backward Compatibility ✅

- `simulate(source)` remains a pure synchronous function
- All existing HTTP endpoints (`POST /code/analyze`, `POST /code/validate`) unchanged
- `ExecutionPlayback.vue` and `HistoryView.vue` unchanged
- Steps now include `"type": "STEP"` field — additive, non-breaking

---

## Known Limitations

1. **Breakpoint UI**: Currently uses a text input for comma-separated line numbers.
   A future enhancement could add Monaco gutter click support.
2. **No step-back**: WebSocket execution is forward-only; use the playback controls
   after execution completes to review steps.
3. **Thread pool size**: Fixed at 10 concurrent executions. Scale via config if needed.
4. **No persistence**: WebSocket executions are not saved to the database (by design —
   use the HTTP endpoint for saving to history).
