from uniassist.server import create_app


def test_api(bot):
    client = create_app(bot).test_client()

    h = client.get("/api/health").get_json()
    assert h["status"] == "ok" and h["chunks"] > 0 and h["id_records"] == 5

    r = client.post("/api/ask", json={"question": "library opening hours"})
    assert r.status_code == 200 and "8:00 AM" in r.get_json()["answer"]

    assert client.post("/api/ask", json={"question": ""}).status_code == 400
    assert client.post("/api/ask", json={"question": "x" * 501}).status_code == 400
    assert client.post("/api/ask", data="not json").status_code == 400
    assert b"UniAssist" in client.get("/").data
