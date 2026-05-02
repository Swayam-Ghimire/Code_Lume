# Phase 2: Core Execution Engine Documentation

## Overview
Phase 2 implemented the core logic of the CodeLume backend: the AST-based code simulator, the natural language step explainer, and the Big-O complexity analyzer.

## Implementation Details ✅

The underlying mechanism uses Python's built-in `ast` module to parse incoming strings of code safely without executing arbitrary evaluation functions like `eval()` or `exec()`.

### 1. The Step Simulator (`engine/simulator.py`) ✅
- **AST Walking Strategy**: Recursively visits AST nodes (`Assign`, `For`, `While`, `If`, `Expr`).
- **State Management**: Maintains a dictionary (`ctx.variables`) mimicking the running program's namespace.
- **Snapshot Extraction**: At each meaningful node evaluation, a "snapshot" is saved containing the current line number, variables state, any printed output, and a natural language explanation of the step.
- **Safety Measures**: 
  - Iterations (loops) are strictly bound to `MAX_LOOP_ITERATIONS = 200`.
  - Total steps per run are capped at `MAX_TOTAL_STEPS = 1000`.
- **Supported Operations**: Arithmetic, assignments, conditionals, loops, `print()`, and basic built-ins (`range`, `len`, etc).
- **Graceful Failures**: Raises customized exceptions (`UnsupportedConstructError`, `RuntimeSimulationError`) that are caught and safely added to the trace as final error steps instead of crashing the server.

### 2. Rule-Based Explainer (`engine/explainer.py`) ✅
- Maps specific AST nodes to English templates.
- Dynamically resolves variable values inline where possible (e.g., `"Variable 'y' updated with += 5 → now 15"`).
- Distinguishes loop initializations and iterations to give clear step-by-step guidance.

### 3. Big-O Complexity Analyzer (`engine/complexity.py`) ✅
- Acts as a pre-processing step before simulation.
- Walks the AST specifically looking for `For` and `While` nodes.
- Calculates the maximum static nesting depth.
- **Rules applied**:
  - Depth 0 -> `O(1)`
  - Depth 1 -> `O(n)`
  - Depth *k* -> `O(n^k)`

## Architectural Decisions
- Decoupling the simulation from HTTP endpoints sets us up easily for Phase 3 (API logic).
- Strict whitelist parsing via `ast` ensures we do not have remote code execution vulnerabilities.
