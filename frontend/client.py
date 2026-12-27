"""Small HTTP client shared by Streamlit and local smoke tests."""
import json
import httpx

class ClientError(Exception):
    pass

class ArifClient:
    def __init__(self, base_url, api_key, workspace_token):
        self.base_url = base_url.rstrip("/")
        self.headers = {"X-API-Key": api_key, "X-Workspace-Token": workspace_token}
        self.timeout = httpx.Timeout(180.0, connect=30.0)

    @staticmethod
    def _check(response):
        if response.is_success:
            return
        try:
            error = response.json().get("error", {})
            message = error.get("message", f"API returned HTTP {response.status_code}")
        except (ValueError, AttributeError):
            message = f"API returned HTTP {response.status_code}"
        raise ClientError(message)

    def request(self, method, path, **kwargs):
        try:
            with httpx.Client(timeout=self.timeout, trust_env=False) as client:
                r = client.request(method,self.base_url+path,headers=self.headers,**kwargs)
                self._check(r)
                return None if r.status_code == 204 else r.json()
        except httpx.HTTPError:
            raise ClientError("Cannot reach API. Check its URL, health endpoint and deployment status.") from None

    def stream(self, session_id, message, temperature, max_tokens):
        body = {"session_id":session_id,"message":message,"temperature":temperature,"max_tokens":max_tokens}
        try:
            with httpx.Client(timeout=self.timeout, trust_env=False) as client:
                with client.stream("POST",self.base_url+"/v1/chat/stream",headers=self.headers,json=body) as response:
                    if not response.is_success:
                        response.read()
                        self._check(response)
                    done = False
                    for line in response.iter_lines():
                        if not line.strip(): continue
                        event = json.loads(line)
                        if event.get("type") == "error":
                            raise ClientError(event.get("message","Generation failed."))
                        if event.get("type") == "done":
                            done = True
                        yield event
                    if not done: raise ClientError("The response ended early. Reload history before retrying.")
        except (httpx.HTTPError, ValueError):
            raise ClientError("Streaming connection interrupted. Reload history before retrying.") from None
