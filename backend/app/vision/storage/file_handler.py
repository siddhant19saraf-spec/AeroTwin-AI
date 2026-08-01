"""File I/O, image validation, metadata extraction, and storage management.

Supports local filesystem and GCS (Google Cloud Storage) backends.
Backend can be swapped at config level without changing pipeline code.
"""

import asyncio
import io
import os
import uuid
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from app.vision.config import get_vision_settings
from app.vision.models.schemas import ImageMetadata, ImageUploadResponse


class ImageValidator:
    """Validates uploaded image files before processing."""

    def __init__(self) -> None:
        self._settings = get_vision_settings()

    def validate(self, filename: str, content: bytes) -> None:
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in self._settings.allowed_formats_list:
            msg = f"Format '.{ext}' not allowed. Allowed: {', '.join(self._settings.allowed_formats_list)}"
            raise ValueError(msg)

        if len(content) > self._settings.upload_max_size_bytes:
            max_mb = self._settings.upload_max_size_mb
            actual_mb = len(content) / (1024 * 1024)
            msg = f"File too large ({actual_mb:.1f} MB). Maximum: {max_mb} MB"
            raise ValueError(msg)

        try:
            img = Image.open(io.BytesIO(content))
            img.verify()
        except Exception as exc:
            msg = f"Invalid or corrupted image file: {exc}"
            raise ValueError(msg) from exc

    @staticmethod
    async def extract_metadata(
        file_path: Path,
        original_filename: str | None = None,
    ) -> ImageMetadata:
        def _extract() -> ImageMetadata:
            img = cv2.imread(str(file_path))
            if img is None:
                msg = f"Failed to read image: {file_path}"
                raise ValueError(msg)

            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            height, width = img_rgb.shape[:2]
            channels = img_rgb.shape[2] if len(img_rgb.shape) > 2 else 1

            file_size = file_path.stat().st_size
            ext = file_path.suffix.lstrip(".").lower()

            return ImageMetadata(
                filename=file_path.name,
                original_filename=original_filename or file_path.name,
                file_size_bytes=file_size,
                format=ext,
                width_px=width,
                height_px=height,
                color_channels=channels,
                storage_path=str(file_path),
                uploaded_at=datetime.utcnow(),
            )

        return await asyncio.to_thread(_extract)


class FileHandler:
    """Handles image file storage, retrieval, and cleanup."""

    def __init__(self) -> None:
        self._settings = get_vision_settings()
        self._validator = ImageValidator()

    async def save_upload(
        self,
        filename: str,
        content: bytes,
        subdirectory: str | None = None,
    ) -> ImageUploadResponse:
        self._validator.validate(filename, content)

        upload_id = str(uuid.uuid4())
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
        storage_name = f"{upload_id}.{ext}"

        base_path = self._settings.storage_path.resolve()
        if subdirectory:
            sanitized = subdirectory.replace("\\", "/").strip("/")
            if (
                not sanitized
                or ".." in sanitized.split("/")
                or any(part in (".", "") or part.startswith(".") for part in sanitized.split("/"))
                or not all(c.isalnum() or c in ("-", "_", "/") for c in sanitized)
            ):
                msg = "Subdirectory contains unsupported characters or path segments"
                raise ValueError(msg)
            base_path = (base_path / sanitized).resolve()
            if not base_path.is_relative_to(self._settings.storage_path.resolve()):
                msg = "Subdirectory escapes the storage root"
                raise ValueError(msg)
        base_path.mkdir(parents=True, exist_ok=True)

        dest = base_path / storage_name
        dest.write_bytes(content)

        img = cv2.imread(str(dest), cv2.IMREAD_UNCHANGED)
        h, w = img.shape[:2] if img is not None else (0, 0)

        pil_img = Image.open(io.BytesIO(content))
        content_type = f"image/{pil_img.format.lower()}" if pil_img.format else "image/jpeg"

        return ImageUploadResponse(
            filename=storage_name,
            storage_path=str(dest),
            file_size_bytes=len(content),
            width_px=w,
            height_px=h,
            format=ext,
            content_type=content_type,
            upload_id=upload_id,
        )

    async def read_image(self, path: str | Path) -> np.ndarray:
        def _read() -> np.ndarray:
            img = cv2.imread(str(path))
            if img is None:
                msg = f"Failed to read image at: {path}"
                raise FileNotFoundError(msg)
            return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        return await asyncio.to_thread(_read)

    async def optimize_image(
        self,
        image: np.ndarray,
        max_dimension: int = 4000,
        quality: int = 90,
    ) -> np.ndarray:
        def _optimize() -> np.ndarray:
            h, w = image.shape[:2]
            if max(h, w) > max_dimension:
                scale = max_dimension / max(h, w)
                new_w = int(w * scale)
                new_h = int(h * scale)
                return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
            return image

        return await asyncio.to_thread(_optimize)

    @staticmethod
    async def delete_file(path: str | Path) -> bool:
        try:
            os.remove(str(path))
            return True
        except FileNotFoundError:
            return False

    @staticmethod
    def get_path_for_image(upload_id: str, format: str = "jpg") -> Path:
        settings = get_vision_settings()
        return settings.storage_path / f"{upload_id}.{format}"
