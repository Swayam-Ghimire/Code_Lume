"""Tests for the Learning Platform API (Phase 12)."""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.models.language import Language
from app.models.phase import Phase
from app.models.topic import Topic
from app.models.progress import UserProgress

from tests.conftest import TestingSessionLocal


@pytest.fixture()
def seeded_db():
    """Create a minimal curriculum: 1 language, 1 phase, 3 topics."""
    db = TestingSessionLocal()
    try:
        lang = Language(name="Python 3", slug="python", icon="🐍", description="Python language", order_index=1)
        db.add(lang)
        db.flush()

        phase = Phase(language_id=lang.id, name="Python Basic", slug="basic", level_order=1, description="Basics")
        db.add(phase)
        db.flush()

        topics = [
            Topic(
                phase_id=phase.id,
                title=f"Topic {c.upper()}",
                slug=f"topic-{c}",
                content=f"Content for topic {c}",
                syntax_example=f"example_{c} = True",
                live_example=f"print('{c}')",
                challenge_desc=f"Challenge for {c}",
                challenge_start=f"# {c}\n",
                challenge_out=c,
                quiz_code=f"print('{c}')",
                quiz_answer=c,
                difficulty="beginner",
                order_index=idx,
            )
            for idx, c in enumerate(["a", "b", "c"], start=1)
        ]
        db.add_all(topics)
        db.commit()

        yield db
    finally:
        db.rollback()
        db.close()


@pytest.mark.anyio
async def test_get_modules_unauthenticated(client: AsyncClient, seeded_db):
    """Unauthenticated requests should see modules with zero completion."""
    response = await client.get("/learn/modules")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    python = next(m for m in data if m["slug"] == "python")
    assert python["completed_topics"] == 0
    assert python["completion_pct"] == 0.0
    assert python["total_topics"] == 3


@pytest.mark.anyio
async def test_get_modules_authenticated(client: AsyncClient, auth_token: str, seeded_db):
    """Authenticated requests should reflect actual progress."""
    response = await client.get(
        "/learn/modules",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    python = next(m for m in data if m["slug"] == "python")
    assert python["completed_topics"] == 0
    assert python["total_topics"] == 3


@pytest.mark.anyio
async def test_get_phases_not_found(client: AsyncClient):
    """Requesting phases for a nonexistent language returns 404."""
    response = await client.get("/learn/modules/notexist/phases")
    assert response.status_code == 404


@pytest.mark.anyio
async def test_get_phases_for_language(client: AsyncClient, seeded_db):
    """Requesting phases for a valid language returns the phases."""
    response = await client.get("/learn/modules/python/phases")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["slug"] == "basic"
    assert data[0]["topic_count"] == 3
    assert data[0]["completed_count"] == 0


@pytest.mark.anyio
async def test_get_topics_for_phase(client: AsyncClient, seeded_db):
    """Requesting topics for a valid phase returns the topics."""
    phases_resp = await client.get("/learn/modules/python/phases")
    phase_id = phases_resp.json()[0]["id"]

    response = await client.get(f"/learn/phases/{phase_id}/topics")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 3
    slugs = [t["slug"] for t in data]
    assert slugs == ["topic-a", "topic-b", "topic-c"]
    assert all(not t["is_completed"] for t in data)


@pytest.mark.anyio
async def test_get_topic_detail(client: AsyncClient, seeded_db):
    """Requesting a specific topic by slug returns full detail."""
    response = await client.get("/learn/topics/topic-a")
    assert response.status_code == 200
    data = response.json()
    assert data["slug"] == "topic-a"
    assert data["title"] == "Topic A"
    assert data["content"] == "Content for topic a"
    assert data["is_completed"] is False


@pytest.mark.anyio
async def test_get_topic_not_found(client: AsyncClient):
    """Requesting a nonexistent topic returns 404."""
    response = await client.get("/learn/topics/notexist")
    assert response.status_code == 404


@pytest.mark.anyio
async def test_complete_topic_requires_auth(client: AsyncClient, seeded_db):
    """Completing a topic without auth returns 401."""
    response = await client.post("/learn/topics/topic-a/complete")
    assert response.status_code == 401


@pytest.mark.anyio
async def test_complete_topic(client: AsyncClient, auth_token: str, seeded_db):
    """Authenticated user can complete a topic and get correct percentages."""
    response = await client.post(
        "/learn/topics/topic-a/complete",
        headers={"Authorization": f"Bearer {auth_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["completed"] is True
    assert data["phase_completion_pct"] == 33.3


@pytest.mark.anyio
async def test_complete_topic_idempotent(client: AsyncClient, auth_token: str, seeded_db):
    """Completing the same topic twice is idempotent — both return 200."""
    headers = {"Authorization": f"Bearer {auth_token}"}
    r1 = await client.post("/learn/topics/topic-a/complete", headers=headers)
    r2 = await client.post("/learn/topics/topic-a/complete", headers=headers)
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json()["completed"] is True
    assert r2.json()["completed"] is True


@pytest.mark.anyio
async def test_uncomplete_topic(client: AsyncClient, auth_token: str, seeded_db):
    """Uncompleting a topic removes the progress record."""
    headers = {"Authorization": f"Bearer {auth_token}"}
    await client.post("/learn/topics/topic-a/complete", headers=headers)
    response = await client.delete("/learn/topics/topic-a/complete", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["removed"] is True
    assert data["phase_completion_pct"] == 0.0


@pytest.mark.anyio
async def test_reset_phase_progress(client: AsyncClient, auth_token: str, seeded_db):
    """Resetting phase progress removes all completion records in that phase."""
    headers = {"Authorization": f"Bearer {auth_token}"}
    await client.post("/learn/topics/topic-a/complete", headers=headers)
    await client.post("/learn/topics/topic-b/complete", headers=headers)

    phases_resp = await client.get("/learn/modules/python/phases")
    phase_id = phases_resp.json()[0]["id"]

    response = await client.delete(f"/learn/phases/{phase_id}/progress", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["reset_count"] == 2
    assert data["phase_completion_pct"] == 0.0


@pytest.mark.anyio
async def test_get_progress(client: AsyncClient, auth_token: str, seeded_db):
    """Full progress endpoint returns correct aggregate data."""
    headers = {"Authorization": f"Bearer {auth_token}"}
    await client.post("/learn/topics/topic-a/complete", headers=headers)

    response = await client.get("/learn/progress", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_completed"] == 1
    assert data["total_topics"] == 3
    assert data["overall_pct"] == 33.3
    assert len(data["languages"]) >= 1


@pytest.mark.anyio
async def test_topic_navigation(client: AsyncClient, seeded_db):
    """Topics have correct prev_topic and next_topic navigation links."""
    r_a = await client.get("/learn/topics/topic-a")
    data_a = r_a.json()
    assert data_a["prev_topic"] is None
    assert data_a["next_topic"]["slug"] == "topic-b"

    r_b = await client.get("/learn/topics/topic-b")
    data_b = r_b.json()
    assert data_b["prev_topic"]["slug"] == "topic-a"
    assert data_b["next_topic"]["slug"] == "topic-c"

    r_c = await client.get("/learn/topics/topic-c")
    data_c = r_c.json()
    assert data_c["prev_topic"]["slug"] == "topic-b"
    assert data_c["next_topic"] is None
