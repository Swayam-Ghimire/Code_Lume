from __future__ import annotations
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient
from app.schemas.explainer import ConceptDetailOutput, ConceptItem, ExplainerOutput

MOCK_SUCCESS = ExplainerOutput(
    explanation="This code iterates over a list.",
    concepts=[
        ConceptItem(name="For Loops", description="Repeats code for each item.",
                    syntax_example="for i in range(5): print(i)", topic_slug="loops"),
    ],
    language="python",
)

MOCK_NO_PROVIDER = ExplainerOutput(
    explanation=None, concepts=[], language="python",
    error="AI features are not configured. Set LLM_PROVIDER in your .env file.",
)

MOCK_CONCEPT = ConceptDetailOutput(
    name="For Loops", description="A for loop repeats code for each element in a sequence.",
    syntax_example="for i in range(5):\n    print(i)",
    code_example="total = 0\nfor n in [1,2,3]: total += n\nprint(total)",
    language="python", topic_slug="loops",
)


async def test_analyze_success(client: AsyncClient):
    with patch("app.api.explainer.explainer_service.analyze_code",
               new=AsyncMock(return_value=MOCK_SUCCESS)):
        r = await client.post("/explainer/analyze",
                              json={"code": "for x in [1,2,3]: print(x)", "language": "python"})
    assert r.status_code == 200
    data = r.json()
    assert data["explanation"] is not None
    assert len(data["concepts"]) == 1
    assert data["concepts"][0]["topic_slug"] == "loops"
    assert data["error"] is None


async def test_analyze_no_provider_graceful(client: AsyncClient):
    with patch("app.api.explainer.explainer_service.analyze_code",
               new=AsyncMock(return_value=MOCK_NO_PROVIDER)):
        r = await client.post("/explainer/analyze", json={"code": "x=5", "language": "python"})
    assert r.status_code == 200
    data = r.json()
    assert data["explanation"] is None
    assert data["concepts"] == []
    assert "not configured" in data["error"]


async def test_analyze_unsupported_language(client: AsyncClient):
    r = await client.post("/explainer/analyze",
                          json={"code": "console.log(1)", "language": "javascript"})
    assert r.status_code == 422


async def test_analyze_no_auth_required(client: AsyncClient):
    with patch("app.api.explainer.explainer_service.analyze_code",
               new=AsyncMock(return_value=MOCK_SUCCESS)):
        r = await client.post("/explainer/analyze",
                              json={"code": "print(1)", "language": "python"})
    assert r.status_code == 200


async def test_get_concept_success(client: AsyncClient):
    with patch("app.api.explainer.explainer_service.explain_concept",
               new=AsyncMock(return_value=MOCK_CONCEPT)):
        r = await client.get("/explainer/concept/loops?language=python")
    assert r.status_code == 200
    data = r.json()
    assert data["name"] == "For Loops"
    assert data["topic_slug"] == "loops"
    assert data["code_example"] is not None


async def test_get_concept_default_language_python(client: AsyncClient):
    with patch("app.api.explainer.explainer_service.explain_concept",
               new=AsyncMock(return_value=MOCK_CONCEPT)) as mock:
        await client.get("/explainer/concept/loops")
    assert mock.call_args.args[1] == "python"


async def test_get_concept_unsupported_language(client: AsyncClient):
    r = await client.get("/explainer/concept/loops?language=ruby")
    assert r.status_code == 422


async def test_get_concept_no_auth_required(client: AsyncClient):
    with patch("app.api.explainer.explainer_service.explain_concept",
               new=AsyncMock(return_value=MOCK_CONCEPT)):
        r = await client.get("/explainer/concept/functions")
    assert r.status_code == 200
