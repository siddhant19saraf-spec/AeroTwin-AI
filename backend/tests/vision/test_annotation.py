"""Tests for the annotation engine."""

import os
import tempfile

import cv2
import numpy as np
import pytest

from app.vision.annotation.annotator import Annotator
from app.vision.models.enums import ComponentCategory, DefectType, SeverityLevel
from app.vision.models.schemas import BoundingBox, DetectionResult


@pytest.fixture
def test_image():
    img = np.ones((480, 640, 3), dtype=np.uint8) * 200
    tmp = tempfile.mkstemp(suffix=".jpg")
    os.close(tmp[0])
    cv2.imwrite(tmp[1], img)
    yield tmp[1]
    try:
        os.unlink(tmp[1])
    except PermissionError:
        pass


@pytest.fixture
def sample_detections():
    return [
        DetectionResult(
            defect_type=DefectType.crack,
            component_category=ComponentCategory.tower_structure,
            severity=SeverityLevel.critical,
            confidence_score=0.92,
            bbox=BoundingBox(x_min=0.1, y_min=0.1, x_max=0.4, y_max=0.4, width=0.3, height=0.3),
        ),
        DetectionResult(
            defect_type=DefectType.rust,
            component_category=ComponentCategory.tower_structure,
            severity=SeverityLevel.low,
            confidence_score=0.65,
            bbox=BoundingBox(x_min=0.5, y_min=0.5, x_max=0.8, y_max=0.8, width=0.3, height=0.3),
        ),
    ]


@pytest.mark.asyncio
async def test_annotate_creates_file(test_image, sample_detections):
    annotator = Annotator()
    result = await annotator.annotate(test_image, sample_detections)
    assert result is not None
    assert os.path.exists(result)
    assert "annotated" in result


@pytest.mark.asyncio
async def test_annotate_with_severity_filter(test_image, sample_detections):
    annotator = Annotator()
    result = await annotator.annotate(
        test_image, sample_detections, severity_filter="critical"
    )
    assert result is not None
    assert os.path.exists(result)


@pytest.mark.asyncio
async def test_annotate_without_labels(test_image, sample_detections):
    annotator = Annotator()
    result = await annotator.annotate(
        test_image, sample_detections, show_labels=False
    )
    assert result is not None
    assert os.path.exists(result)


@pytest.mark.asyncio
async def test_annotate_batch(test_image, sample_detections):
    annotator = Annotator()
    result = await annotator.annotate_batch(test_image, sample_detections)
    assert "all" in result
    assert "critical" in result
    assert result["all"] is not None
    assert os.path.exists(result["all"])


@pytest.mark.asyncio
async def test_annotate_nonexistent_image():
    annotator = Annotator()
    with pytest.raises(FileNotFoundError):
        await annotator.annotate("/nonexistent/path.jpg", [])


@pytest.mark.asyncio
async def test_annotate_empty_detections(test_image):
    annotator = Annotator()
    result = await annotator.annotate(test_image, [])
    assert result is not None
    assert os.path.exists(result)
