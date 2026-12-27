import socket
import threading
import time
import tempfile
import unittest
from pathlib import Path
import uvicorn
from app.main import create_app
from app.core.config import Settings
from frontend.client import ArifClient, ClientError
from tests.test_api import FakeProvider, API_KEY

class HttpIntegrationTests(unittest.TestCase):
    """Real loopback HTTP transport with a mocked model, no provider API calls."""
    def test_client_end_to_end(self):
        with tempfile.TemporaryDirectory() as folder:
            settings=Settings(_env_file=None,arifgpt_api_key=API_KEY,
                database_path=Path(folder)/"test.sqlite3")
            app=create_app(settings,FakeProvider())
            sock=socket.socket()
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
            server=uvicorn.Server(uvicorn.Config(app,log_level="warning",lifespan="on"))
            thread=threading.Thread(target=server.run,kwargs={"sockets":[sock]},daemon=True)
            thread.start()
            try:
                deadline=time.monotonic()+10
                while not server.started and time.monotonic()<deadline:
                    time.sleep(0.03)
                self.assertTrue(server.started)
                client=ArifClient(f"http://127.0.0.1:{port}",API_KEY,"z"*43)
                self.assertEqual(client.request("GET","/health")["status"],"ok")
                sid=client.request("POST","/v1/sessions",json={})["id"]
                events=list(client.stream(sid,"বাংলা",0.2,2048))
                self.assertEqual([e["type"] for e in events],["delta","delta","done"])
                history=client.request("GET",f"/v1/sessions/{sid}/messages")
                self.assertEqual(history[-1]["content"],"Hello বাংলা")
                with self.assertRaises(ClientError):
                    ArifClient(client.base_url,"wrong","z"*43).request("GET","/v1/sessions")
                client.request("DELETE",f"/v1/sessions/{sid}")
                self.assertEqual(client.request("GET","/v1/sessions"),[])
            finally:
                server.should_exit=True
                thread.join(timeout=5)
                sock.close()
