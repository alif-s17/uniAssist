"""Optional local LLM through Ollama's HTTP API (plain `requests`, no torch needed)."""
from __future__ import annotations

import requests


class OllamaLLM:
    def __init__(self, model: str, url: str = "http://127.0.0.1:11434", timeout: float = 180.0):
        self.model = model
        self.url = url.rstrip("/")
        self.timeout = timeout

    def available(self) -> bool:
        try:
            return requests.get(f"{self.url}/api/tags", timeout=2).status_code == 200
        except requests.RequestException:
            return False

    def generate(self, prompt: str, max_new_tokens: int = 150, temperature: float = 0.1) -> str:
        resp = requests.post(
            f"{self.url}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "num_predict": max_new_tokens,
                    "temperature": temperature,
                    "num_ctx": 2048,  # small context window = less RAM on weak machines
                },
            },
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()
