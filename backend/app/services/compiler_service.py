from __future__ import annotations

import asyncio
import logging
import os
import subprocess
import sys
import tempfile

import httpx

from app.core.config import settings
from app.schemas.compiler import RunOutput, CheckOutput

logger = logging.getLogger(__name__)

PISTON_RUNTIMES: dict[str, dict[str, str]] = {
    "python": {"language": "python", "version": "3.10.0", "file": "code.py"},
    "java":   {"language": "java",   "version": "15.0.2", "file": "Main"},
}

_RUN_TIMEOUT_S      = 5      # seconds for local subprocess
_PISTON_TIMEOUT_S   = 10     # seconds for Piston HTTP call


def is_supported(language: str) -> bool:
    return language in PISTON_RUNTIMES


def supported_languages() -> list[str]:
    return list(PISTON_RUNTIMES.keys())


# ---------------------------------------------------------------------------
# Local subprocess fallback
# ---------------------------------------------------------------------------

def _run_python_local(code: str, stdin: str = "") -> RunOutput:
    """Execute Python code in a subprocess using the current interpreter."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as f:
        f.write(code)
        tmp_path = f.name

    try:
        result = subprocess.run(
            [sys.executable, tmp_path],
            input=stdin,
            capture_output=True,
            text=True,
            timeout=_RUN_TIMEOUT_S,
            encoding="utf-8",
            errors="replace",
        )
        return RunOutput(
            stdout=result.stdout,
            stderr=result.stderr,
            exit_code=result.returncode,
            timed_out=False,
            compile_error=False,
        )
    except subprocess.TimeoutExpired:
        return RunOutput(
            stdout="", stderr="", exit_code=1, timed_out=True, compile_error=False
        )
    except Exception as exc:
        return RunOutput(
            stdout="", stderr=str(exc), exit_code=1, timed_out=False, compile_error=False
        )
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def _run_java_local(code: str, stdin: str = "") -> RunOutput:
    """Compile and execute Java code locally (requires javac + java on PATH)."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        src_path = os.path.join(tmp_dir, "Main.java")
        with open(src_path, "w", encoding="utf-8") as f:
            f.write(code)

        # Compile
        compile_result = subprocess.run(
            ["javac", src_path],
            capture_output=True, text=True,
            timeout=_RUN_TIMEOUT_S * 2,
            encoding="utf-8", errors="replace",
        )
        if compile_result.returncode != 0:
            return RunOutput(
                stdout="",
                stderr=compile_result.stderr or compile_result.stdout,
                exit_code=compile_result.returncode,
                timed_out=False,
                compile_error=True,
            )

        # Run
        try:
            run_result = subprocess.run(
                ["java", "-cp", tmp_dir, "Main"],
                input=stdin,
                capture_output=True, text=True,
                timeout=_RUN_TIMEOUT_S,
                encoding="utf-8", errors="replace",
            )
            return RunOutput(
                stdout=run_result.stdout,
                stderr=run_result.stderr,
                exit_code=run_result.returncode,
                timed_out=False,
                compile_error=False,
            )
        except subprocess.TimeoutExpired:
            return RunOutput(
                stdout="", stderr="", exit_code=1, timed_out=True, compile_error=False
            )
        except FileNotFoundError:
            return RunOutput(
                stdout="",
                stderr="'java' not found on PATH. Install JDK to run Java challenges.",
                exit_code=1, timed_out=False, compile_error=False,
            )


async def _run_local(code: str, language: str, stdin: str = "") -> RunOutput:
    """Run code locally via subprocess (fallback when Piston is unavailable)."""
    loop = asyncio.get_event_loop()
    if language == "python":
        return await loop.run_in_executor(None, _run_python_local, code, stdin)
    elif language == "java":
        return await loop.run_in_executor(None, _run_java_local, code, stdin)
    return RunOutput(
        stdout="",
        stderr=f"No local runner for language '{language}'.",
        exit_code=1, timed_out=False, compile_error=False,
    )


# ---------------------------------------------------------------------------
# Piston execution
# ---------------------------------------------------------------------------

async def _run_via_piston(code: str, language: str, stdin: str = "") -> RunOutput:
    """Attempt to run code via the Piston engine. Raises on any connection error."""
    runtime = PISTON_RUNTIMES[language]
    payload = {
        "language":        runtime["language"],
        "version":         runtime["version"],
        "files":           [{"name": runtime["file"], "content": code}],
        "stdin":           stdin,
        "run_timeout":     _RUN_TIMEOUT_S * 1000,
        "compile_timeout": _PISTON_TIMEOUT_S * 1000,
    }

    async with httpx.AsyncClient(timeout=_PISTON_TIMEOUT_S) as client:
        response = await client.post(
            f"{settings.PISTON_URL}/execute",
            json=payload,
        )
        response.raise_for_status()
        data = response.json()

    compile_block = data.get("compile")
    run_block = data.get("run", {})

    if compile_block and compile_block.get("code", 0) != 0:
        return RunOutput(
            stdout="",
            stderr=compile_block.get("stderr", "") or compile_block.get("output", ""),
            exit_code=compile_block.get("code", 1),
            timed_out=False,
            compile_error=True,
        )

    run_stderr = run_block.get("stderr", "")
    run_exit = run_block.get("code", 0)
    if run_exit != 0 and "error: compilation failed" in run_stderr:
        return RunOutput(
            stdout="", stderr=run_stderr, exit_code=run_exit,
            timed_out=False, compile_error=True,
        )

    timed_out = run_block.get("signal") == "SIGKILL"
    return RunOutput(
        stdout=run_block.get("stdout", ""),
        stderr=run_block.get("stderr", ""),
        exit_code=run_block.get("code", 0),
        timed_out=timed_out,
        compile_error=False,
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def run_code(code: str, language: str, stdin: str = "") -> RunOutput:
    """
    Run code via Piston if available, otherwise fall back to local subprocess.
    Never raises — always returns a RunOutput.
    """
    if language not in PISTON_RUNTIMES:
        return RunOutput(
            stdout="",
            stderr=f"Unsupported language '{language}'. Supported: {supported_languages()}",
            exit_code=1, timed_out=False, compile_error=False,
        )

    # Try Piston first
    try:
        return await _run_via_piston(code, language, stdin)
    except (httpx.ConnectError, httpx.TimeoutException):
        logger.info("Piston unavailable — falling back to local execution for '%s'.", language)
    except httpx.HTTPStatusError as exc:
        logger.warning("Piston HTTP %s — falling back to local execution.", exc.response.status_code)
    except Exception as exc:
        logger.warning("Piston error (%s) — falling back to local execution.", exc)

    # Fall back to local subprocess
    return await _run_local(code, language, stdin)


async def check_output(
    code: str,
    language: str,
    expected_output: str,
    stdin: str = "",
) -> CheckOutput:
    result = await run_code(code, language, stdin)

    actual   = result.stdout.strip().replace('\r\n', '\n')
    expected = expected_output.strip().replace('\r\n', '\n')
    passed = (
        not result.timed_out
        and not result.compile_error
        and actual == expected
    )

    return CheckOutput(
        passed=passed,
        actual_output=actual,
        expected_output=expected,
        stdout=result.stdout,
        stderr=result.stderr,
        exit_code=result.exit_code,
        timed_out=result.timed_out,
        compile_error=result.compile_error,
    )
