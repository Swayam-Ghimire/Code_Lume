# Phase 7: Bug Fixes & UI Polish Documentation (Plan)

## Overview
Phase 7 focuses on resolving critical stability issues identified in the integrated application, improving the reliability of the history management system, and adding missing UI controls for AI insights.

## Identified Issues

### 1. Analysis Failures with Modern Python Constructs
- **Symptoms**: Users receive a generic "Analysis failed. Please check your syntax" error when visualizing code with set comprehensions, dictionary comprehensions, or complex objects.
- **Root Cause**: The execution engine's snapshot mechanism captures `set` and `tuple` objects in the variable state. These types are not natively JSON-serializable by the backend's database layer (SQLAlchemy JSON) or API layer (Pydantic), leading to a 500 internal server error.
- **Planned Fix**: Implement serialization safety in `simulator.py` to recursively convert non-JSON-serializable types into lists or strings before snapshotting.

### 2. History & Navigation Bugs
- **Symptoms**:
    - Clicking "View Visualization" in the History tab redirects to the home page but fails to load the code or the execution trace.
    - Selecting an example from the dropdown sometimes fails to load the correct code or doesn't update the visualization state.
- **Root Cause**:
    - `DashboardView.vue` is missing the `onMounted` logic required to check `localStorage` for a "pending analysis" from the history page.
    - Lack of a centralized state reset when switching between visualizations and examples.
- **Planned Fix**: Update the Dashboard's lifecycle hooks to prioritize loading data from the history service and ensure the UI resets completely upon new selection.

### 3. Missing AI Toggle UI
- **Symptoms**: The "AI Insights" feature is hardcoded to `true` in the code, but there is no way for the user to enable/disable it from the interface.
- **Planned Fix**: Implement a premium toggle component in the Dashboard header. This toggle will control the `ai_mode` parameter in the analysis request.

## Proposed Implementation Steps

### Task A: Backend Serialization Safety
- Modify `_copy_value` in `backend/app/engine/simulator.py` to handle `set`, `tuple`, and complex types by converting them to JSON-compatible formats.

### Task B: Dashboard Lifecycle & State Loading
- Add a check in `DashboardView.vue` (`onMounted`) to detect and load analysis data from `localStorage`.
- Ensure the editor markers and playback state are cleared when a new analysis starts.

### Task C: AI Control Component
- Add an `aiEnabled` switch to the `DashboardView.vue` component.
- Connect the switch to the `api.post('/code/analyze', ...)` call.

## Verification Notes
- **Regression Testing**: Ensure the Bubble Sort and Simple Functions templates still work flawlessly.
- **Integration Testing**: Verify that clicking an item in History correctly hydrates the Dashboard with the exact state (including variable table and AI summary) from that session.

---

*This document serves as the roadmap for Phase 7 execution.*
