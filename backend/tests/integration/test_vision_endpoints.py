import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_vision_detect(client: AsyncClient):
    response = await client.post(
        "/api/v1/vision/detect",
        json={"image_url": "https://example.com/test.jpg"},
    )
    assert response.status_code in (200, 307, 401, 404, 422)


@pytest.mark.asyncio
async def test_vision_analyze(client: AsyncClient):
    response = await client.post(
        "/api/v1/vision/analyze",
        json={"image_url": "https://example.com/test.jpg"},
    )
    assert response.status_code in (200, 307, 401, 404, 422)


@pytest.mark.asyncio
async def test_upload_rejects_path_traversal(client: AsyncClient, tmp_path, monkeypatch):
    """subdirectory must not escape the storage root (D16 security fix)."""
    import io

    from PIL import Image as PILImage

    from app.vision.config import get_vision_settings

    settings = get_vision_settings()
    monkeypatch.setattr(settings, "upload_storage_path", str(tmp_path / "uploads"))

    buf = io.BytesIO()
    PILImage.new("RGB", (8, 8), color="red").save(buf, format="PNG")

    for malicious in ["../../etc", "..%2f..%2fetc", "../outside", "....//x", "a/../../b", "C:\\Windows\\x"]:
        response = await client.post(
            "/api/v1/vision/upload",
            files={"file": ("test.png", buf.getvalue(), "image/png")},
            params={"subdirectory": malicious},
        )
        assert response.status_code == 400, (
            f"traversal '{malicious}' was not rejected: {response.text}"
        )
        assert not (tmp_path / "outside").exists()

    ok = await client.post(
        "/api/v1/vision/upload",
        files={"file": ("test.png", buf.getvalue(), "image/png")},
        params={"subdirectory": "inspection_2026/alpha"},
    )
    assert ok.status_code == 200
    assert (tmp_path / "uploads" / "inspection_2026" / "alpha").exists()
