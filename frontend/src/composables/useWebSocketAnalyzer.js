/**
 * useWebSocketAnalyzer — Vue composable for WebSocket-based code execution.
 *
 * Encapsulates all WebSocket logic so the Dashboard component never touches
 * raw WebSocket APIs directly.
 *
 * Usage:
 *   const { steps, complexity, analyzing, connectionState, inputPrompt,
 *           pausedAtLine, error, startAnalysis, submitInput, resume, disconnect } = useWebSocketAnalyzer()
 */

import { ref } from "vue";

// Derive WebSocket URL from current page — handles both dev proxy and production
const WS_BASE = window.location.origin
  .replace("http://", "ws://")
  .replace("https://", "wss://");

export function useWebSocketAnalyzer() {
  // ── reactive state ──
  const steps = ref([]);
  const complexity = ref("");
  const analyzing = ref(false);
  const connectionState = ref("idle");
  // 'idle' | 'connecting' | 'running' | 'paused_input' | 'paused_breakpoint' | 'done' | 'error'
  const inputPrompt = ref(null);
  const pausedAtLine = ref(null);
  const error = ref(null);

  let ws = null;
  let inputResolve = null; // resolve function for the pending input promise
  let resumeResolve = null; // resolve function for the pending breakpoint resume
  let sessionEnded = false;

  // ── public methods ──

  /**
   * Start a new execution session over WebSocket.
   * @param {string} code       - Source code to execute
   * @param {number[]} breakpoints - Line numbers to pause at
   * @param {string} language   - Language identifier (e.g. 'python')
   */
  async function startAnalysis(code, breakpoints = [], language = "python", ai_mode = false) {
    // Clean up any previous connection
    disconnect();

    sessionEnded = false;

    // Reset state
    steps.value = [];
    complexity.value = "";
    error.value = null;
    inputPrompt.value = null;
    pausedAtLine.value = null;
    analyzing.value = true;
    connectionState.value = "connecting";

    const token = localStorage.getItem("token");
    if (!token) {
      error.value = "Not authenticated";
      connectionState.value = "error";
      analyzing.value = false;
      return;
    }

    return new Promise((resolve) => {
      const socket = new WebSocket(`${WS_BASE}/ws/analyze`);
      ws = socket;

      socket.onopen = () => {
        if (ws !== socket) return;
        connectionState.value = "running";
        // Send START message with JWT, code, and ai_mode
        socket.send(
          JSON.stringify({
            type: "START",
            token,
            code,
            breakpoints,
            language,
            ai_mode,
          }),
        );
      };

      socket.onmessage = (event) => {
        if (ws !== socket) return;
        let msg;
        try {
          msg = JSON.parse(event.data);
        } catch {
          return;
        }

        switch (msg.type) {
          case "STEP":
            steps.value.push(msg);
            connectionState.value = "running";
            break;

          case "STEP_AI": {
            const idx = Number.isInteger(msg.step_index) ? msg.step_index : -1;
            if (idx >= 0 && steps.value[idx]) {
              // Create a new array reference with the updated object to ensure reactivity
              const newSteps = [...steps.value];
              newSteps[idx] = {
                ...newSteps[idx],
                ai_explanation: msg.ai_explanation || "",
              };
              steps.value = newSteps;
            }
            break;
          }

          case "INPUT_REQUIRED":
            inputPrompt.value = msg.prompt || "Enter input:";
            connectionState.value = "paused_input";
            break;

          case "BREAKPOINT_HIT":
            pausedAtLine.value = msg.line;
            connectionState.value = "paused_breakpoint";
            break;

          case "DONE":
            complexity.value = msg.complexity || "";
            connectionState.value = "done";
            analyzing.value = false;
            sessionEnded = true;
            resolve();
            break;

          case "VALIDATION_RESULT":
            // Handled separately if needed
            break;

          case "ERROR":
            error.value = msg.message || "Unknown error";
            connectionState.value = "error";
            analyzing.value = false;
            sessionEnded = true;
            resolve();
            break;
        }
      };

      socket.onerror = () => {
        if (ws !== socket) return;
        error.value = "WebSocket connection failed";
        connectionState.value = "error";
        analyzing.value = false;
        sessionEnded = true;
        resolve();
      };

      socket.onclose = () => {
        if (ws !== socket) return;
        if (
          !sessionEnded &&
          (connectionState.value === "running" ||
            connectionState.value === "connecting")
        ) {
          error.value = "Connection closed unexpectedly";
          connectionState.value = "error";
          analyzing.value = false;
        }
        resolve();
      };
    });
  }

  /**
   * Submit a value in response to an input() prompt.
   * @param {string} value — The user's typed input
   */
  function submitInput(value) {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: "INPUT_RESPONSE", value }));
      inputPrompt.value = null;
      connectionState.value = "running";
    }
  }

  /**
   * Resume execution from a breakpoint pause.
   */
  function resume() {
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: "RESUME" }));
      pausedAtLine.value = null;
      connectionState.value = "running";
    }
  }

  /**
   * Disconnect and clean up the WebSocket connection.
   */
  function disconnect() {
    if (ws) {
      try {
        ws.close();
      } catch {
        // ignore
      }
      ws = null;
    }
    analyzing.value = false;
    sessionEnded = true;
  }

  /**
   * Send a VALIDATE message over the WebSocket (if connected).
   * Falls back to returning null if the socket is not open.
   * @param {string} code
   * @returns {Promise<object|null>}
   */
  function validate(code) {
    return new Promise((resolve) => {
      if (!ws || ws.readyState !== WebSocket.OPEN) {
        resolve(null); // caller should fall back to HTTP
        return;
      }
      // Listen for the next VALIDATION_RESULT
      const handler = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === "VALIDATION_RESULT") {
            ws.removeEventListener("message", handler);
            resolve(msg);
          }
        } catch {
          // ignore parse errors
        }
      };
      ws.addEventListener("message", handler);
      ws.send(JSON.stringify({ type: "VALIDATE", code }));
    });
  }

  /**
   * Load a previously saved snapshot into the composable state.
   * Used by the Dashboard to hydrate from History page navigation.
   * @param {Array} traceSteps — Previously saved step array
   * @param {string} traceComplexity — Previously saved complexity string
   */
  function loadSnapshot(traceSteps, traceComplexity) {
    steps.value = traceSteps || [];
    complexity.value = traceComplexity || "";
    connectionState.value = "done";
    analyzing.value = false;
    error.value = null;
  }

  return {
    steps,
    complexity,
    analyzing,
    connectionState,
    inputPrompt,
    pausedAtLine,
    error,
    startAnalysis,
    submitInput,
    resume,
    disconnect,
    validate,
    loadSnapshot,
  };
}
