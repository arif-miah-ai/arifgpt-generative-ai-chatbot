"""Opt-in live end-to-end API smoke test. Makes one billable/quota-limited LLM call."""
import json
import secrets
import sys
from pathlib import Path
from dotenv import load_dotenv
import os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"frontend"))
from client import ArifClient, ClientError
load_dotenv(Path(__file__).resolve().parents[1]/".env")
if "--live" not in sys.argv:
    raise SystemExit("Run with --live to authorize a provider API request.")
api = ArifClient(os.getenv("ARIFGPT_API_URL","http://127.0.0.1:8000"),
                 os.getenv("ARIFGPT_API_KEY",""),secrets.token_urlsafe(32))
session = None
try:
    print("Health:",api.request("GET","/health"))
    session = api.request("POST","/v1/sessions",json={"title":"Smoke test"})
    result = api.request("POST","/v1/chat",json={"session_id":session["id"],"message":"Reply only with READY.","max_tokens":512})
    print("Response:",result["answer"])
    assert result["answer"].strip().upper()=="READY", "Expected READY"
    assert len(api.request("GET",f"/v1/sessions/{session['id']}/messages"))==2
    print("Live smoke test passed. Latency:",result["latency_s"])
finally:
    if session:
        try: api.request("DELETE",f"/v1/sessions/{session['id']}")
        except ClientError: print("Could not clean up smoke-test session.")
