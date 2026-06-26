from __future__ import annotations

from unittest.mock import AsyncMock, patch

from httpx import AsyncClient

from app.schemas.compiler import CheckOutput, RunOutput


PYTHON_SUCCESS = RunOutput(
    stdout="Hello, World!\n",
    stderr="",
    exit_code=0,
    timed_out=False,
    compile_error=False,
)

RUNTIME_ERROR = RunOutput(
    stdout="",
    stderr="NameError: name 'x' is not defined",
    exit_code=1,
    timed_out=False,
    compile_error=False,
)

TIMEOUT_RESULT = RunOutput(
    stdout="",
    stderr="",
    exit_code=1,
    timed_out=True,
    compile_error=False,
)

COMPILE_ERROR = RunOutput(
    stdout="",
    stderr="Main.java:3: error: ';' expected",
    exit_code=1,
    timed_out=False,
    compile_error=True,
)


async def test_run_python_success(client: AsyncClient):
    with patch(
        "app.api.compiler.compiler_service.run_code",
        new=AsyncMock(return_value=PYTHON_SUCCESS),
    ):
        r = await client.post(
            "/compiler/run",
            json={"code": "print('Hello, World!')", "language": "python"},
        )
    assert r.status_code == 200
    data = r.json()
    assert data["stdout"] == "Hello, World!\n"
    assert data["stderr"] == ""
    assert data["exit_code"] == 0
    assert data["timed_out"] is False
    assert data["compile_error"] is False


async def test_run_java_success(client: AsyncClient):
    with patch(
        "app.api.compiler.compiler_service.run_code",
        new=AsyncMock(return_value=PYTHON_SUCCESS),
    ):
        r = await client.post(
            "/compiler/run",
            json={"code": "public class Main {}", "language": "java"},
        )
    assert r.status_code == 200


async def test_run_unsupported_language_returns_422(client: AsyncClient):
    r = await client.post(
        "/compiler/run",
        json={"code": "console.log('hi')", "language": "javascript"},
    )
    assert r.status_code == 422


async def test_run_runtime_error(client: AsyncClient):
    with patch(
        "app.api.compiler.compiler_service.run_code",
        new=AsyncMock(return_value=RUNTIME_ERROR),
    ):
        r = await client.post(
            "/compiler/run",
            json={"code": "print(x)", "language": "python"},
        )
    assert r.status_code == 200
    data = r.json()
    assert data["exit_code"] == 1
    assert "NameError" in data["stderr"]
    assert data["timed_out"] is False
    assert data["compile_error"] is False


async def test_run_timeout(client: AsyncClient):
    with patch(
        "app.api.compiler.compiler_service.run_code",
        new=AsyncMock(return_value=TIMEOUT_RESULT),
    ):
        r = await client.post(
            "/compiler/run",
            json={"code": "while True: pass", "language": "python"},
        )
    assert r.status_code == 200
    assert r.json()["timed_out"] is True


async def test_run_java_compile_error(client: AsyncClient):
    with patch(
        "app.api.compiler.compiler_service.run_code",
        new=AsyncMock(return_value=COMPILE_ERROR),
    ):
        r = await client.post(
            "/compiler/run",
            json={"code": "bad java", "language": "java"},
        )
    assert r.status_code == 200
    data = r.json()
    assert data["compile_error"] is True
    assert data["exit_code"] == 1


async def test_run_no_auth_required(client: AsyncClient):
    with patch(
        "app.api.compiler.compiler_service.run_code",
        new=AsyncMock(return_value=PYTHON_SUCCESS),
    ):
        r = await client.post(
            "/compiler/run",
            json={"code": "print(1)", "language": "python"},
        )
    assert r.status_code == 200


async def test_run_passes_stdin_to_service(client: AsyncClient):
    with patch(
        "app.api.compiler.compiler_service.run_code",
        new=AsyncMock(return_value=PYTHON_SUCCESS),
    ) as mock_run:
        await client.post(
            "/compiler/run",
            json={"code": "print(input())", "language": "python", "stdin": "hello"},
        )
    mock_run.assert_called_once_with(code="print(input())", language="python", stdin="hello")


async def test_check_passed(client: AsyncClient):
    mock_result = CheckOutput(
        passed=True,
        actual_output="42",
        expected_output="42",
        stdout="42\n",
        stderr="",
        exit_code=0,
        timed_out=False,
        compile_error=False,
    )
    with patch(
        "app.api.compiler.compiler_service.check_output",
        new=AsyncMock(return_value=mock_result),
    ):
        r = await client.post(
            "/compiler/check",
            json={"code": "print(6*7)", "language": "python", "expected_output": "42"},
        )
    assert r.status_code == 200
    data = r.json()
    assert data["passed"] is True
    assert data["actual_output"] == "42"
    assert data["expected_output"] == "42"


async def test_check_failed(client: AsyncClient):
    mock_result = CheckOutput(
        passed=False,
        actual_output="41",
        expected_output="42",
        stdout="41\n",
        stderr="",
        exit_code=0,
        timed_out=False,
        compile_error=False,
    )
    with patch(
        "app.api.compiler.compiler_service.check_output",
        new=AsyncMock(return_value=mock_result),
    ):
        r = await client.post(
            "/compiler/check",
            json={"code": "print(41)", "language": "python", "expected_output": "42"},
        )
    assert r.status_code == 200
    assert r.json()["passed"] is False


async def test_check_unsupported_language_returns_422(client: AsyncClient):
    r = await client.post(
        "/compiler/check",
        json={"code": "x", "language": "ruby", "expected_output": "1"},
    )
    assert r.status_code == 422


async def test_get_languages(client: AsyncClient):
    r = await client.get("/compiler/languages")
    assert r.status_code == 200
    data = r.json()
    languages = [entry["language"] for entry in data]
    assert "python" in languages
    assert "java" in languages
    for entry in data:
        assert "language" in entry
        assert "version" in entry
