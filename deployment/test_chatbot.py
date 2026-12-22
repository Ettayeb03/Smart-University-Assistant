"""Authenticated end-to-end test against an isolated deployment."""
import json
import secrets
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:18080"


def request(path, payload=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = json.dumps(payload).encode() if payload is not None else None
    with urllib.request.urlopen(
        urllib.request.Request(BASE + path, data=data, headers=headers),
        timeout=240,
    ) as response:
        return json.load(response)


def main():
    credentials = {
        "email": f"cd-{secrets.token_hex(8)}@example.com",
        "password": secrets.token_urlsafe(24),
    }
    request("/auth/register", {"full_name": "CD Test", **credentials})
    token = request("/auth/login", credentials)["access_token"]
    result = request(
        "/chat/ask", {"question": "En quelle annee l'EMSI a-t-elle ete fondee?"},
        token,
    )
    assert "1986" in result["answer"], result
    assert result["sources"], result
    messages = request(
        f"/chat/conversations/{result['conversation_id']}/messages", token=token
    )
    assert any(m["role"] == "assistant" for m in messages)
    Path("performance-results/chatbot.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("Chatbot E2E passed")


if __name__ == "__main__":
    main()
