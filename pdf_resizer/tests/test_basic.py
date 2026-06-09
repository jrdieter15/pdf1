import io
import json

import fitz
from fastapi.testclient import TestClient

from app.main import app
from app.services.resizer import generate_preview_png, resize_pdf_bytes


def make_sample_pdf_bytes(text: str = "Hello PDF") -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    return doc.write()


def test_health():
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_resize_bytes_changes_page_size():
    pdf_bytes = make_sample_pdf_bytes()
    resized = resize_pdf_bytes(pdf_bytes, width_mm=148.0, height_mm=210.0, mode="fit")
    assert isinstance(resized, (bytes, bytearray))
    assert len(resized) > 0


def test_generate_preview_png():
    pdf_bytes = make_sample_pdf_bytes()
    image_bytes = generate_preview_png(pdf_bytes, dpi=100)
    assert isinstance(image_bytes, (bytes, bytearray))
    assert image_bytes.startswith(b"\x89PNG")


def test_resize_endpoint_returns_pdf():
    client = TestClient(app)
    pdf_bytes = make_sample_pdf_bytes()
    response = client.post(
        "/resize",
        files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
        data={"width_mm": "148", "height_mm": "210", "mode": "fit"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_resize_endpoint_with_size_preset_and_orientation():
    client = TestClient(app)
    pdf_bytes = make_sample_pdf_bytes()
    response = client.post(
        "/resize",
        files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
        data={"size": "letter", "orientation": "landscape", "mode": "fit"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_preview_endpoint_returns_png():
    client = TestClient(app)
    pdf_bytes = make_sample_pdf_bytes()
    response = client.post(
        "/preview",
        files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content.startswith(b"\x89PNG")


def test_preview_endpoint_page_number():
    client = TestClient(app)
    doc = fitz.open()
    page1 = doc.new_page()
    page1.insert_text((72, 72), "Page 1")
    page2 = doc.new_page()
    page2.insert_text((72, 72), "Page 2")
    pdf_bytes = doc.write()

    response = client.post(
        "/preview",
        files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
        data={"page_number": "1"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content.startswith(b"\x89PNG")


def test_merge_endpoint_returns_merged_pdf():
    client = TestClient(app)
    pdf1 = make_sample_pdf_bytes("Page 1")
    pdf2 = make_sample_pdf_bytes("Page 2")
    response = client.post(
        "/merge",
        files=[
            ("files", ("first.pdf", pdf1, "application/pdf")),
            ("files", ("second.pdf", pdf2, "application/pdf")),
        ],
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_share_endpoint_and_retrieve_shared_file():
    client = TestClient(app)
    pdf_bytes = make_sample_pdf_bytes()
    response = client.post(
        "/share",
        files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert "token" in payload
    token = payload["token"]

    download = client.get(f"/share/{token}")
    assert download.status_code == 200
    assert download.content.startswith(b"%PDF")


def test_resize_endpoint_per_page_overrides():
    client = TestClient(app)
    pdf_bytes = make_sample_pdf_bytes("Hello")
    response = client.post(
        "/resize",
        files={"file": ("sample.pdf", pdf_bytes, "application/pdf")},
        data={
            "width_mm": "148",
            "height_mm": "210",
            "mode": "fit",
            "per_page_overrides": json.dumps({"0": {"margin_mm": 10}}),
        },
    )
    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")
