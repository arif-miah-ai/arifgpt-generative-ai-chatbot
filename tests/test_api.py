import json
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import create_app
from app.core.config import Settings
from app.core.errors import AppError
from app.services.provider import Delta

API_KEY = "test-service-key-not-a-real-secret-123456"
A = {"X-API-Key":API_KEY,"X-Workspace-Token":"a"*43}
B = {"X-API-Key":API_KEY,"X-Workspace-Token":"b"*43}

class FakeProvider:
    def __init__(self):
        self.calls = []
        self.fail = False
        self.empty = False
    def stream(self,messages,*,temperature,max_tokens):
        self.calls.append((messages,temperature,max_tokens))
        if self.empty: return
        yield Delta("Hello ")
        if self.fail: raise AppError("rate_limited","Simulated rate limit.",429)
        yield Delta("বাংলা",finish_reason="stop",prompt_tokens=12,completion_tokens=3,total_tokens=15)

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.provider = FakeProvider()
        self.settings = Settings(_env_file=None,groq_api_key="",arifgpt_api_key=API_KEY,
            database_path=Path(self.temp.name)/"test.sqlite3",memory_max_turns=2)
        self.app = create_app(self.settings,self.provider)
        self.client = self.enterContext(TestClient(self.app,raise_server_exceptions=False))

    def session(self,headers=A, title="New conversation"):
        r=self.client.post("/v1/sessions",headers=headers,json={"title":title})
        self.assertEqual(r.status_code,201)
        return r.json()["id"]

    def chat(self,sid,message="Hello",headers=A):
        return self.client.post("/v1/chat",headers=headers,json={"session_id":sid,"message":message})

    def history(self,sid,headers=A):
        return self.client.get(f"/v1/sessions/{sid}/messages",headers=headers)

    def test_health_and_root(self):
        self.assertEqual(self.client.get("/").status_code,200)
        self.assertEqual(self.client.get("/health").json()["database"],"connected")
        self.assertEqual(self.client.get("/docs").status_code,200)

    def test_auth(self):
        self.assertEqual(self.client.get("/v1/sessions").status_code,401)
        self.assertEqual(self.client.get("/v1/sessions",headers={**A,"X-API-Key":"wrong"}).status_code,401)
        self.assertEqual(self.client.get("/v1/sessions",headers={"X-API-Key":API_KEY}).status_code,401)

    def test_metadata(self):
        response=self.client.get("/v1/metadata",headers=A)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()["model"],"openai/gpt-oss-20b")
        self.assertNotIn(API_KEY,response.text)

    def test_session_crud(self):
        sid=self.session()
        listing=self.client.get("/v1/sessions",headers=A).json()
        self.assertEqual(listing[0]["id"],sid)
        renamed=self.client.patch(f"/v1/sessions/{sid}",headers=A,json={"title":"Renamed"})
        self.assertEqual(renamed.json()["title"],"Renamed")
        self.assertEqual(self.client.delete(f"/v1/sessions/{sid}",headers=A).status_code,204)
        self.assertEqual(self.history(sid).status_code,404)

    def test_workspace_isolation(self):
        sid=self.session()
        self.assertEqual(self.client.get("/v1/sessions",headers=B).json(),[])
        self.assertEqual(self.history(sid,B).status_code,404)
        self.assertEqual(self.chat(sid,headers=B).status_code,404)
        self.assertEqual(self.client.patch(f"/v1/sessions/{sid}",headers=B,json={"title":"x"}).status_code,404)
        self.assertEqual(self.client.delete(f"/v1/sessions/{sid}",headers=B).status_code,404)
        self.assertEqual(self.client.delete(f"/v1/sessions/{sid}/messages",headers=B).status_code,404)
        self.assertEqual(self.provider.calls,[])

    def test_chat_persists_and_auto_titles(self):
        sid=self.session()
        response=self.chat(sid,"My name is Arif")
        self.assertEqual(response.status_code,200,response.text)
        self.assertEqual(response.json()["answer"],"Hello বাংলা")
        self.assertEqual(response.json()["total_tokens"],15)
        self.assertEqual([m["role"] for m in self.history(sid).json()],["user","assistant"])
        self.assertEqual(self.client.get("/v1/sessions",headers=A).json()[0]["title"],"My name is Arif")

    def test_memory_window(self):
        sid=self.session()
        for msg in ("first","second","third"):
            self.assertEqual(self.chat(sid,msg).status_code,200)
        payload=self.provider.calls[-1][0]
        self.assertEqual([m["role"] for m in payload],["system","user","assistant","user"])
        self.assertEqual(payload[1]["content"],"second")
        self.assertEqual(len(self.history(sid).json()),6)

    def test_generation_settings(self):
        sid=self.session()
        response=self.client.post("/v1/chat",headers=A,json={"session_id":sid,"message":"Hi","temperature":0,"max_tokens":256})
        self.assertEqual(response.status_code,200)
        self.assertEqual(self.provider.calls[-1][1:],(0,256))

    def test_streaming_protocol(self):
        sid=self.session()
        with self.client.stream("POST","/v1/chat/stream",headers=A,json={"session_id":sid,"message":"হ্যালো"}) as r:
            self.assertEqual(r.status_code,200)
            self.assertIn("application/x-ndjson",r.headers["content-type"])
            events=[json.loads(x) for x in r.iter_lines() if x]
        self.assertEqual([x["type"] for x in events],["delta","delta","done"])
        self.assertEqual(events[-1]["answer"],"Hello বাংলা")
        self.assertEqual(len(self.history(sid).json()),2)

    def test_failure_rolls_back(self):
        sid=self.session()
        self.provider.fail=True
        self.assertEqual(self.chat(sid).status_code,429)
        self.assertEqual(self.history(sid).json(),[])
        with self.client.stream("POST","/v1/chat/stream",headers=A,json={"session_id":sid,"message":"Hi"}) as r:
            events=[json.loads(x) for x in r.iter_lines() if x]
        self.assertEqual(events[-1]["type"],"error")
        self.assertEqual(events[-1]["status"],429)
        self.assertEqual(self.history(sid).json(),[])

    def test_empty_response_rolls_back(self):
        sid=self.session()
        self.provider.empty=True
        self.assertEqual(self.chat(sid).status_code,502)
        self.assertEqual(self.history(sid).json(),[])

    def test_validation(self):
        sid=self.session()
        self.assertEqual(self.chat(sid,"  ").status_code,422)
        self.assertEqual(self.chat(sid,"x"*4001).status_code,422)
        r=self.client.post("/v1/chat",headers=A,json={"session_id":sid,"message":"hi","temperature":3})
        self.assertEqual(r.status_code,422)

    def test_clear(self):
        sid=self.session()
        self.chat(sid)
        self.assertEqual(self.client.delete(f"/v1/sessions/{sid}/messages",headers=A).status_code,204)
        self.assertEqual(self.history(sid).json(),[])
        self.assertEqual(self.chat(sid,"new").status_code,200)
        self.assertEqual(len(self.history(sid).json()),2)

    def test_db_survives_app_restart(self):
        sid=self.session()
        self.chat(sid)
        with TestClient(create_app(self.settings,FakeProvider())) as restarted:
            self.assertEqual(len(restarted.get(f"/v1/sessions/{sid}/messages",headers=A).json()),2)

    def test_optimistic_conflict(self):
        from app.schemas import ChatRequest
        from app.core.security import hashlib
        owner=hashlib.sha256(A["X-Workspace-Token"].encode()).hexdigest()
        sid=self.session()
        service=self.app.state.chat
        request=ChatRequest(session_id=sid,message="Hi")
        prepared=service.prepare(owner,request)
        self.app.state.store.clear(owner,sid)
        with self.assertRaises(AppError) as cm:
            list(service.events(owner,request,prepared))
        self.assertEqual(cm.exception.status,409)
        self.assertEqual(self.history(sid).json(),[])

    def test_busy_limit(self):
        sid=self.session()
        service=self.app.state.chat
        for _ in range(self.settings.max_concurrent_generations): service.slots.acquire()
        try:
            self.assertEqual(self.chat(sid).status_code,429)
        finally:
            for _ in range(self.settings.max_concurrent_generations): service.slots.release()

    def test_missing_service_key_fails_closed(self):
        settings=self.settings.model_copy(update={"arifgpt_api_key":type(self.settings.arifgpt_api_key)("")})
        with TestClient(create_app(settings,FakeProvider())) as client:
            self.assertEqual(client.get("/v1/sessions",headers=A).status_code,503)

if __name__=="__main__":
    unittest.main()
