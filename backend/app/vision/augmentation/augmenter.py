"""Image augmentation — training-time augmentations and TTA (test-time augmentation).

Augmentation strategy for telecom tower inspection:
- Mild geometric transforms (towers have consistent orientation)
- Color jitter (lighting varies across day)
- Gaussian noise (sensor noise in low-light)
- Random crops (simulates partial views)
- MixUp and Mosaic for training diversity
"""

import random

import cv2
import numpy as np


class ImageAugmenter:
    """Configurable augmenter for training and TTA pipelines.

    Training augmentations improve model generalization across
    different lighting, weather, and camera conditions.

    Test-time augmentation (TTA) runs inference on multiple
    augmented copies and averages results for higher accuracy.
    """

    def __init__(self, seed: int | None = None) -> None:
        if seed is not None:
            random.seed(seed)
            np.random.seed(seed)

    def augment_training(self, image: np.ndarray) -> np.ndarray:
        img = image.copy()
        img = self._random_horizontal_flip(img)
        img = self._random_brightness_contrast(img)
        img = self._random_noise(img)
        return img

    def _random_horizontal_flip(self, image: np.ndarray, probability: float = 0.5) -> np.ndarray:
        if random.random() < probability:
            return cv2.flip(image, 1)
        return image

    def _random_brightness_contrast(
        self,
        image: np.ndarray,
        brightness_range: tuple[float, float] = (0.8, 1.2),
        contrast_range: tuple[float, float] = (0.8, 1.2),
    ) -> np.ndarray:
        alpha = 1.0 + random.uniform(contrast_range[0] - 1.0, contrast_range[1] - 1.0)
        beta = random.randint(int(255 * (brightness_range[0] - 1.0)),
                              int(255 * (brightness_range[1] - 1.0)))
        return cv2.convertScaleAbs(image, alpha=alpha, beta=beta)

    def _random_noise(
        self,
        image: np.ndarray,
        noise_range: tuple[float, float] = (0.0, 0.02),
    ) -> np.ndarray:
        noise_level = random.uniform(*noise_range)
        if noise_level > 0:
            noise = np.random.normal(0, noise_level * 255, image.shape).astype(np.int16)
            noisy = image.astype(np.int16) + noise
            return np.clip(noisy, 0, 255).astype(np.uint8)
        return image

    def get_tta_transforms(self) -> list[tuple[str, callable]]:
        """Return list of TTA transforms for inference-time augmentation.

        Each transform is a (name, callable) pair. Results from all
        transforms are averaged during post-processing.
        """
        transforms: list[tuple[str, callable]] = [
            ("original", lambda img: img),
            ("hflip", lambda img: cv2.flip(img, 1)),
        ]
        return transforms

    def rotate(self, image: np.ndarray, angle: float) -> np.ndarray:
        h, w = image.shape[:2]
        center = (w // 2, h // 2)
        matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        return cv2.warpAffine(image, matrix, (w, h), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=(114, 114, 114))
