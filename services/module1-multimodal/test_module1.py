"""Quick smoke tests for Module 1 FastAPI schemas, health, error handling, and live Gemini call."""

import io
import sys
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

SERVICE_DIR = Path(__file__).resolve().parent
SERVICES_DIR = SERVICE_DIR.parent
for path in (str(SERVICE_DIR), str(SERVICES_DIR)):
    if path not in sys.path:
        sys.path.insert(0, path)

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health() -> None:
    r = client.get("/health")
    assert r.status_code == 200, r.text
    body = r.json()
    print("[HEALTH]", body)
    assert body["service"] == "module1-multimodal"


def test_error_json_envelope() -> None:
    # 1. Validation error (query too short)
    r = client.post("/api/m1/text", json={"query": "a"})
    assert r.status_code == 422, r.text
    assert "error" in r.json() and r.json()["error"]["code"] == "VALIDATION_ERROR"
    print("[ERROR 422 OK]", r.json()["error"]["code"])

    # 2. Unsupported image type
    r = client.post(
        "/api/m1/image",
        files={"file": ("notes.txt", b"not an image", "text/plain")},
    )
    assert r.status_code == 415, r.text
    assert "error" in r.json() and r.json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"
    print("[ERROR 415 OK]", r.json()["error"]["code"])


def test_live_text() -> None:
    r = client.post("/api/m1/text", json={"query": "Clean Code by Robert C. Martin"})
    print("[TEXT STATUS]", r.status_code)
    print("[TEXT BODY]", r.text[:1000])
    assert r.status_code == 200, r.text
    data = r.json()
    assert set(data.keys()) == {"recommendations", "summary", "level"}
    assert len(data["recommendations"]) >= 1


def test_live_image() -> None:
    # Generate a simple synthetic book cover image to verify the image pipeline end-to-end.
    img = Image.new("RGB", (600, 800), color=(25, 42, 86))
    draw = ImageDraw.Draw(img)
    draw.rectangle([40, 40, 560, 760], outline=(245, 205, 121), width=6)
    draw.text((110, 220), "CLEAN CODE", fill=(255, 255, 255))
    draw.text((110, 290), "A Handbook of Agile", fill=(220, 220, 220))
    draw.text((110, 320), "Software Craftsmanship", fill=(220, 220, 220))
    draw.text((110, 500), "Robert C. Martin", fill=(245, 205, 121))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    r = client.post(
        "/api/m1/image",
        files={"file": ("clean_code_cover.png", buf.getvalue(), "image/png")},
    )
    print("[IMAGE STATUS]", r.status_code)
    print("[IMAGE BODY]", r.text[:1000])
    assert r.status_code == 200, r.text
    data = r.json()
    assert set(data.keys()) == {"title", "author", "shelf_hint"}


if __name__ == "__main__":
    test_health()
    test_error_json_envelope()
    if "--live" in sys.argv:
        test_live_text()
        test_live_image()
    print("Smoke tests finished.")
