"""Backend tests for iAriya AI: health, contact, chat endpoints."""
import os
import uuid
import time
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    # fallback to reading frontend env file
    try:
        with open("/app/frontend/.env") as f:
            for line in f:
                if line.startswith("REACT_APP_BACKEND_URL="):
                    BASE_URL = line.split("=", 1)[1].strip().rstrip("/")
                    break
    except Exception:
        pass

API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# ---------- Health ----------
class TestHealth:
    def test_health_ok(self, session):
        r = session.get(f"{API}/health", timeout=20)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["status"] == "ok"
        assert data["service"] == "iariya-ai"


# ---------- Contact ----------
class TestContact:
    def test_contact_valid_submission_and_persistence(self, session):
        unique = uuid.uuid4().hex[:8]
        payload = {
            "name": f"TEST_User_{unique}",
            "email": f"test_{unique}@example.com",
            "business_type": "Plumber",
            "message": "Hello from automated test — please ignore.",
        }
        r = session.post(f"{API}/contact", json=payload, timeout=30)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["name"] == payload["name"]
        assert data["email"] == payload["email"]
        assert data["business_type"] == payload["business_type"]
        assert data["message"] == payload["message"]
        assert "id" in data and len(data["id"]) > 0
        submission_id = data["id"]

        # Verify persistence via GET /api/contact
        time.sleep(0.5)
        list_r = session.get(f"{API}/contact", timeout=20)
        assert list_r.status_code == 200
        rows = list_r.json()
        assert isinstance(rows, list)
        ids = [row.get("id") for row in rows]
        assert submission_id in ids, "Submission not persisted to MongoDB"

    def test_contact_invalid_email_returns_422(self, session):
        payload = {
            "name": "TEST_Invalid",
            "email": "not-a-valid-email",
            "business_type": "Plumber",
            "message": "bad email test",
        }
        r = session.post(f"{API}/contact", json=payload, timeout=20)
        assert r.status_code == 422, f"Expected 422 got {r.status_code}: {r.text}"

    def test_contact_missing_field_returns_422(self, session):
        payload = {
            "name": "TEST_Missing",
            "email": "ok@example.com",
            # missing business_type and message
        }
        r = session.post(f"{API}/contact", json=payload, timeout=20)
        assert r.status_code == 422, f"Expected 422 got {r.status_code}: {r.text}"


# ---------- Chat ----------
class TestChat:
    def test_chat_single_turn_returns_reply(self, session):
        session_id = f"test_{uuid.uuid4().hex[:10]}"
        payload = {"session_id": session_id, "message": "Hi Ariya, in one sentence — what do you do?"}
        r = session.post(f"{API}/chat", json=payload, timeout=90)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["session_id"] == session_id
        assert isinstance(data["reply"], str)
        assert len(data["reply"].strip()) > 0

    def test_chat_multi_turn_persists_history(self, session):
        session_id = f"test_multi_{uuid.uuid4().hex[:10]}"
        # turn 1
        r1 = session.post(
            f"{API}/chat",
            json={"session_id": session_id, "message": "I'm a plumber, can you help?"},
            timeout=90,
        )
        assert r1.status_code == 200, r1.text
        reply1 = r1.json()["reply"]
        assert len(reply1.strip()) > 0

        # turn 2
        r2 = session.post(
            f"{API}/chat",
            json={"session_id": session_id, "message": "How long does setup take?"},
            timeout=90,
        )
        assert r2.status_code == 200, r2.text
        reply2 = r2.json()["reply"]
        assert len(reply2.strip()) > 0

        # Verify chat session was persisted with both turns. We connect to Mongo directly.
        import asyncio
        from motor.motor_asyncio import AsyncIOMotorClient

        async def _check():
            mongo_url = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
            db_name = os.environ.get("DB_NAME", "test_database")
            client = AsyncIOMotorClient(mongo_url)
            try:
                db = client[db_name]
                doc = await db.chat_sessions.find_one({"session_id": session_id})
                return doc
            finally:
                client.close()

        doc = asyncio.get_event_loop().run_until_complete(_check()) if False else asyncio.run(_check())
        assert doc is not None, "chat_sessions doc not stored"
        msgs = doc.get("messages", [])
        # 2 turns x (user + assistant) = 4 messages
        assert len(msgs) >= 4, f"Expected >=4 messages, got {len(msgs)}"
        roles = [m["role"] for m in msgs]
        assert roles.count("user") >= 2
        assert roles.count("assistant") >= 2
