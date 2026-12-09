"""Testes mínimos do servidor local, sem acessar a rede externa."""
import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from server import Handler


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def test_health(self):
        with urllib.request.urlopen(self.base + "/api/health") as resp:
            body = json.load(resp)
        self.assertEqual(body["status"], "ok")

    def test_landing_page(self):
        with urllib.request.urlopen(self.base + "/") as resp:
            page = resp.read().decode()
        self.assertIn("Rede Imobiliária", page)

    def test_aurora_is_optional(self):
        req = urllib.request.Request(
            self.base + "/api/interpret",
            data=json.dumps({"text": "Casa em Sorriso"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(req)
        self.assertEqual(error.exception.code, 503)

    def test_invalid_payload(self):
        req = urllib.request.Request(
            self.base + "/api/interpret",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(req)
        self.assertEqual(error.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
