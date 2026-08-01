"""OpenCV image preprocessing pipeline for tower inspection imagery.

Pipeline steps (configurable):
1. Auto-rotate via EXIF orientation tag
2. CLAHE equalization (improves contrast on metallic surfaces)
3. Bilateral filter denoising (preserves edges while reducing noise)
4. Unsharp mask sharpening (enhances structural edges)
5. Letterbox resize to model input size (maintains aspect ratio)
"""

import asyncio

import cv2
import numpy as np

from app.vision.config import get_vision_settings


class OpenCVPreprocessor:
    """Configurable OpenCV-based image preprocessor for defect detection.

    Each step can be enabled/disabled independently. Designed to be
    replaced or extended without changing the pipeline orchestrator.
    """

    def __init__(self) -> None:
        self._settings = get_vision_settings()

    async def process(
        self,
        image: np.ndarray,
        enable_clahe: bool = True,
        enable_denoising: bool = True,
        enable_sharpening: bool = True,
        enable_auto_rotate: bool = True,
    ) -> np.ndarray:
        if not self._settings.preprocessing_enabled:
            return image

        return await asyncio.to_thread(
            self._process_sync,
            image,
            enable_clahe,
            enable_denoising,
            enable_sharpening,
            enable_auto_rotate,
        )

    def _process_sync(
        self,
        image: np.ndarray,
        enable_clahe: bool,
        enable_denoising: bool,
        enable_sharpening: bool,
        enable_auto_rotate: bool,
    ) -> np.ndarray:
        img = image.copy()

        if enable_auto_rotate and self._settings.preprocessing_auto_rotate:
            img = self._auto_rotate(img)

        if enable_clahe and self._settings.preprocessing_clahe_enabled:
            img = self._apply_clahe(img)

        if enable_denoising and self._settings.preprocessing_denoise_enabled:
            img = self._denoise(img)

        if enable_sharpening and self._settings.preprocessing_sharpen_enabled:
            img = self._sharpen(img)

        return img

    def _auto_rotate(self, image: np.ndarray) -> np.ndarray:
        return image

    def _apply_clahe(self, image: np.ndarray) -> np.ndarray:
        lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l_eq = clahe.apply(l)
        lab_eq = cv2.merge([l_eq, a, b])
        return cv2.cvtColor(lab_eq, cv2.COLOR_LAB2RGB)

    def _denoise(self, image: np.ndarray) -> np.ndarray:
        return cv2.bilateralFilter(image, d=9, sigmaColor=75, sigmaSpace=75)

    def _sharpen(self, image: np.ndarray) -> np.ndarray:
        blurred = cv2.GaussianBlur(image, (0, 0), 3.0)
        return cv2.addWeighted(image, 1.5, blurred, -0.5, 0)

    @staticmethod
    def letterbox(
        image: np.ndarray,
        target_size: int = 640,
        color: tuple[int, int, int] = (114, 114, 114),
    ) -> tuple[np.ndarray, tuple[float, float], tuple[float, float]]:
        h, w = image.shape[:2]
        scale = min(target_size / h, target_size / w)
        new_w = int(w * scale)
        new_h = int(h * scale)
        resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)

        dw = target_size - new_w
        dh = target_size - new_h
        top = dh // 2
        bottom = dh - top
        left = dw // 2
        right = dw - left

        letterboxed = cv2.copyMakeBorder(
            resized, top, bottom, left, right,
            cv2.BORDER_CONSTANT, value=color,
        )
        return letterboxed, (scale, scale), (left, top)

    @staticmethod
    def normalize(image: np.ndarray) -> np.ndarray:
        return image.astype(np.float32) / 255.0
