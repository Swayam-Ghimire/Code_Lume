from __future__ import annotations

import logging

import httpx

from app.core.config import settings
from app.schemas.compiler import RunOutput, CheckOutput

logger = logging.getLogger(__name__)

PISTON_RUNTIMES: dict[str, dict[str, str]] = {
    "python": {"language": "python", "version": "3.10.0", "file": "code.py"},
    "java":   {"language": "java",   "version": "15.0.2", "file": "Main"},    # Piston appends .java automatically
}

_RUN_TIMEOUT_MS     = 3_000
_COMPILE_TIMEOUT_MS = 10_000


def is_supported(language: str) -> bool:
    return language in PISTON_RUNTIMES


def supported_languages() -> list[str]:
    return list(PISTON_RUNTIMES.keys())


async def run_code(code: str, language: str, stdin: str = "") -> RunOutput:
    runtime = PISTON_RUNTIMES.get(language)
    if runtime is None:
        return RunOutput(
            stdout="",
            stderr=f"Unsupported language '{language}'. Supported: {supported_languages()}",
            exit_code=1,
            timed_out=False,
            compile_error=False,
        )

    payload = {
        "language":        runtime["language"],
        "version":         runtime["version"],
        "files":           [{"name": runtime["file"], "content": code}],
        "stdin":           stdin,
        "run_timeout":     _RUN_TIMEOUT_MS,
        "compile_timeout": _COMPILE_TIMEOUT_MS,
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                f"{settings.PISTON_URL}/execute",
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

    except httpx.TimeoutException:
        return RunOutput(
            stdout="",
            stderr="Request to execution engine timed out.",
            exit_code=1,
            timed_out=True,
            compile_error=False,
        )
    except httpx.HTTPStatusError as exc:
        logger.warning("Piston HTTP error %s: %s", exc.response.status_code, exc.response.text[:200])
        return RunOutput(
            stdout="",
            stderr=f"Execution engine error ({exc.response.status_code}).",
            exit_code=1,
            timed_out=False,
            compile_error=False,
        )
    except Exception as exc:
        logger.error("Compiler service unexpected error: %s", exc, exc_info=True)
        return RunOutput(
            stdout="",
            stderr="Execution engine is unavailable.",
            exit_code=1,
            timed_out=False,
            compile_error=False,
        )

    compile_block = data.get("compile")
    run_block = data.get("run", {})

    # Compile failure reported in the dedicated compile block (most languages)
    if compile_block and compile_block.get("code", 0) != 0:
        return RunOutput(
            stdout="",
            stderr=compile_block.get("stderr", "") or compile_block.get("output", ""),
            exit_code=compile_block.get("code", 1),
            timed_out=False,
            compile_error=True,
        )

    # Some Piston runtimes (Java 15) fold compile errors into the run block.
    # Detect by checking for the canonical javac failure marker in stderr.
    run_stderr = run_block.get("stderr", "")
    run_exit = run_block.get("code", 0)
    if run_exit != 0 and "error: compilation failed" in run_stderr:
        return RunOutput(
            stdout="",
            stderr=run_stderr,
            exit_code=run_exit,
            timed_out=False,
            compile_error=True,
        )

    timed_out = run_block.get("signal") == "SIGKILL"

    return RunOutput(
        stdout=run_block.get("stdout", ""),
        stderr=run_block.get("stderr", ""),
        exit_code=run_block.get("code", 0),
        timed_out=timed_out,
        compile_error=False,
    )


async def check_output(
    code: str,
    language: str,
    expected_output: str,
    stdin: str = "",
) -> CheckOutput:
    result = await run_code(code, language, stdin)

    actual = result.stdout.strip()
    expected = expected_output.strip()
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
