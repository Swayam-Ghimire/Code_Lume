"""
WebSocket endpoint for real-time code execution.

Protocol:
    Client -> Server:
        { "type": "START",          "token": "jwt...", "code": "...", "breakpoints": [5, 12], "language": "python" }
        { "type": "INPUT_RESPONSE", "value": "Alice" }
        { "type": "RESUME" }
        { "type": "VALIDATE",       "code": "...", "language": "python" }

    Server -> Client:
        { "type": "STEP",              "line": 3, "code": "x = 5", ... }
        { "type": "STEP_AI",          "step_index": 0, "ai_explanation": "..." }
        { "type": "INPUT_REQUIRED",    "prompt": "Enter name: " }
        { "type": "BREAKPOINT_HIT",    "line": 5 }
        { "type": "DONE",             "complexity": "O(n)" }
        { "type": "VALIDATION_RESULT", "valid": true, ... }
        { "type": "ERROR",            "message": "..." }
"""

from __future__ import annotations

import asyncio
import json
import logging

logger = logging.getLogger(__name__)

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.security import decode_access_token
from app.core.database import SessionLocal
from app.languages.registry import get_adapter, is_supported
from app.repositories import analysis_repo
from app.services.analysis_service import validate_syntax
from app.services.step_ai_service import build_step_ai_map, enrich_trace_with_ai

router = APIRouter()


@router.websocket("/ws/analyze")
async def ws_analyze(websocket: WebSocket) -> None:
    """WebSocket endpoint that streams execution step-by-step."""
    await websocket.accept()
    try:
        await _handle_session(websocket)
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        try:
            await websocket.send_json({"type": "ERROR", "message": str(exc)})
        except Exception:
            pass




async def _handle_session(websocket: WebSocket) -> None:
    """Handle a complete WebSocket session — auth, validation, and execution."""

    # 1. Wait for initial message — may be VALIDATE or START
    raw = await websocket.receive_text()
    msg = json.loads(raw)

    # Handle pre-execution VALIDATE messages
    while msg.get("type") == "VALIDATE":
        language = msg.get("language", "python")
        if not is_supported(language):
            await websocket.send_json({
                "type": "VALIDATION_RESULT",
                "valid": False,
                "error": f"Unsupported language: '{language}'",
                "line": None,
            })
        else:
            result = validate_syntax(msg.get("code", ""), language)
            await websocket.send_json({
                "type": "VALIDATION_RESULT",
                "valid": result.valid,
                "error": result.error,
                "line": result.line,
            })
        raw = await websocket.receive_text()
        msg = json.loads(raw)

    # 2. Expect START message
    if msg.get("type") != "START":
        await websocket.send_json({"type": "ERROR", "message": "Expected START message"})
        return

    # 3. Authenticate via JWT in the message body
    payload = decode_access_token(msg.get("token", ""))
    if payload is None:
        await websocket.send_json({"type": "ERROR", "message": "Invalid or expired token"})
        return

    user_id: int = int(payload.get("sub"))
    code: str = msg.get("code", "")
    breakpoints: set[int] = set(msg.get("breakpoints", []))
    language: str = msg.get("language", "python")
    ai_mode: bool = msg.get("ai_mode", False)

    if not is_supported(language):
        await websocket.send_json({
            "type": "ERROR",
            "message": f"Unsupported language: '{language}'",
        })
        return

    adapter = get_adapter(language)

    # 4. Accumulate steps for DB persistence
    collected_steps: list[dict] = []

    # ── Callback implementations ──

    async def on_step(step: dict) -> None:
        """Send each execution step to the client and accumulate for history."""
        step_with_index = dict(step)
        step_with_index["step_index"] = len(collected_steps)
        collected_steps.append(step_with_index)
        await websocket.send_json(step_with_index)

    async def get_input(prompt: str) -> str:
        """Send INPUT_REQUIRED and wait for INPUT_RESPONSE from client."""
        await websocket.send_json({"type": "INPUT_REQUIRED", "prompt": prompt})
        while True:
            raw = await websocket.receive_text()
            response = json.loads(raw)
            if response.get("type") == "INPUT_RESPONSE":
                return response.get("value", "")

    async def wait_resume(line: int) -> None:
        """Send BREAKPOINT_HIT and wait for RESUME from client."""
        await websocket.send_json({"type": "BREAKPOINT_HIT", "line": line})
        while True:
            raw = await websocket.receive_text()
            response = json.loads(raw)
            if response.get("type") == "RESUME":
                return

    # 5. Run the simulation
    await adapter.simulate_stream(code, breakpoints, on_step, get_input, wait_resume)

    # 6. Compute complexity
    complexity = adapter.estimate_complexity(code)

    # 6b. Step-level AI enrichment (best-effort, after execution completes)
    print(f"[ws] Execution complete. ai_mode={ai_mode}, steps={len(collected_steps)}")
    enriched_steps = collected_steps
    if ai_mode:
        try:
            print("[ws] Starting AI enrichment...")
            step_map = await build_step_ai_map(code, collected_steps, language, complexity)
            print(f"[ws] AI enrichment complete. Map size: {len(step_map)}")
            enriched_steps = enrich_trace_with_ai(collected_steps, step_map)

            for idx, step in enumerate(enriched_steps):
                ai_explanation = step.get("ai_explanation")
                if ai_explanation:
                    await websocket.send_json({
                        "type": "STEP_AI",
                        "step_index": idx,
                        "ai_explanation": ai_explanation,
                    })
            print(f"[ws] Sent {len(step_map)} AI explanations to client.")
        except Exception as e:
            print(f"[ws] AI enrichment failed: {e}")

    # 7. Save to database (failure is logged but does not break the session)
    try:
        db = SessionLocal()
        try:
            analysis_repo.create_analysis(
                db=db,
                user_id=user_id,
                code=code,
                trace_json=enriched_steps,
                complexity=complexity,
                language=language,
            )
        finally:
            db.close()
    except Exception:
        pass

    # 8. Send completion
    await websocket.send_json({"type": "DONE", "complexity": complexity})
