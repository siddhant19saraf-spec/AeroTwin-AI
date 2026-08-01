"""Comprehensive tests for the Computer Vision Inspection Engine."""

import io
import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from app.vision.augmentation.augmenter import ImageAugmenter
from app.vision.config import VisionSettings
from app.vision.engine.base import (
    DETECTOR_REGISTRY,
    BaseDetector,
    DetectorMetadata,
    get_detector,
    register_detector,
)
from app.vision.engine.yolo_detector import YOLO_DEFECT_CLASSES, YOLODetector
from app.vision.explanation.explainer import EXPLANATION_TEMPLATES, DefectExplainer
from app.vision.models.enums import (
    COMPONENT_CRITICALITY,
    DEFECT_TO_COMPONENT,
    DEFECT_TO_DEFAULT_SEVERITY,
    DefectType,
    InspectionStatus,
    ProcessingStage,
    SeverityLevel,
)
from app.vision.models.schemas import (
    BatchDetectionResult,
    BoundingBox,
    DefectSummary,
    DetectionResult,
    ExplanationEntry,
    ImageMetadata,
    ImageUploadResponse,
    InspectionReport,
    ProcessingOptions,
)
from app.vision.pipeline import InspectionPipeline
from app.vision.postprocessing.nms import _iou, nms_filter
from app.vision.postprocessing.scoring import (
    compute_defect_summary,
    compute_risk_score,
    confidence_filter,
    filter_by_confidence,
)
from app.vision.preprocessing.opencv_pipeline import OpenCVPreprocessor
from app.vision.storage.file_handler import FileHandler, ImageValidator

# ── Fixtures ──────────────────────────────────────────────────────────────


@pytest.fixture
def sample_rgb_image() -> np.ndarray:
    return np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)


@pytest.fixture
def real_jpeg_bytes() -> bytes:
    buf = io.BytesIO()
    img = Image.fromarray(np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8))
    img.save(buf, "JPEG")
    return buf.getvalue()


@pytest.fixture
def sample_bbox() -> BoundingBox:
    return BoundingBox(x_min=10.0, y_min=20.0, x_max=100.0, y_max=150.0, width=90.0, height=130.0)


@pytest.fixture
def sample_detection(sample_bbox: BoundingBox) -> DetectionResult:
    return DetectionResult(
        defect_type=DefectType.corrosion,
        component_category="tower_structure",
        severity=SeverityLevel.high,
        confidence_score=0.87,
        bbox=sample_bbox,
        image_width=640,
        image_height=480,
    )


@pytest.fixture
def sample_jpeg(tmp_path: Path) -> Path:
    path = tmp_path / "test_tower.jpg"
    img = Image.fromarray(np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8))
    img.save(path, "JPEG")
    return path


# ── Model Schema Tests ────────────────────────────────────────────────────


class TestBoundingBox:
    def test_area(self, sample_bbox: BoundingBox):
        assert sample_bbox.area == pytest.approx(90.0 * 130.0)

    def test_center(self, sample_bbox: BoundingBox):
        cx, cy = sample_bbox.center
        assert cx == pytest.approx(55.0)
        assert cy == pytest.approx(85.0)

    def test_negative_values_rejected(self):
        with pytest.raises(ValueError):
            BoundingBox(x_min=-1, y_min=0, x_max=10, y_max=10, width=10, height=10)


class TestDetectionResult:
    def test_default_detection_id(self):
        d = DetectionResult(
            defect_type=DefectType.crack,
            component_category="tower_structure",
            severity=SeverityLevel.critical,
            confidence_score=0.95,
            bbox=BoundingBox(x_min=0, y_min=0, x_max=10, y_max=10, width=10, height=10),
        )
        assert d.detection_id is not None
        assert d.requires_manual_review is False

    def test_confidence_bounds(self):
        with pytest.raises(ValueError):
            DetectionResult(
                defect_type=DefectType.rust,
                component_category="tower_structure",
                severity=SeverityLevel.low,
                confidence_score=1.5,
                bbox=BoundingBox(x_min=0, y_min=0, x_max=10, y_max=10, width=10, height=10),
            )

    def test_all_defect_types(self):
        for defect in DefectType:
            d = DetectionResult(
                defect_type=defect,
                component_category="tower_structure",
                severity=SeverityLevel.medium,
                confidence_score=0.7,
                bbox=BoundingBox(x_min=0, y_min=0, x_max=10, y_max=10, width=10, height=10),
            )
            assert d.defect_type == defect


class TestBatchDetectionResult:
    def test_defaults(self):
        b = BatchDetectionResult()
        assert b.status == InspectionStatus.completed
        assert b.images_processed == 0
        assert b.total_defects_found == 0


class TestInspectionReport:
    def test_defaults(self):
        r = InspectionReport()
        assert r.status == InspectionStatus.pending
        assert r.current_stage == ProcessingStage.upload
        assert r.total_processing_time_ms is None

    def test_with_detections(self, sample_detection: DetectionResult):
        r = InspectionReport(detections=[sample_detection])
        assert len(r.detections) == 1

    def test_serialization(self, sample_detection: DetectionResult):
        r = InspectionReport(detections=[sample_detection])
        data = r.model_dump()
        assert "detections" in data
        assert data["detections"][0]["defect_type"] == "corrosion"

    def test_failed_status(self):
        r = InspectionReport(status=InspectionStatus.failed, error_message="Model not loaded")
        assert r.status == InspectionStatus.failed
        assert "not loaded" in r.error_message


class TestImageMetadata:
    def test_valid(self):
        m = ImageMetadata(
            filename="test.jpg",
            file_size_bytes=1024,
            format="jpg",
            width_px=640,
            height_px=480,
        )
        assert m.color_channels == 3

    def test_gps_optional(self):
        m = ImageMetadata(
            filename="test.jpg",
            file_size_bytes=1024,
            format="jpg",
            width_px=640,
            height_px=480,
            gps_coordinates={"lat": 40.7128, "lon": -74.0060},
        )
        assert m.gps_coordinates["lat"] == 40.7128


class TestProcessingOptions:
    def test_defaults(self):
        o = ProcessingOptions()
        assert o.enable_preprocessing is True
        assert o.enable_explanation is True
        assert o.max_detections_per_image == 300

    def test_partial_override(self):
        o = ProcessingOptions(conf_threshold=0.5)
        assert o.conf_threshold == 0.5
        assert o.enable_preprocessing is True


class TestImageUploadResponse:
    def test_default_upload_id(self):
        r = ImageUploadResponse(
            filename="test.jpg",
            storage_path="uploads/test.jpg",
            file_size_bytes=512,
            width_px=100,
            height_px=100,
            format="jpg",
            content_type="image/jpeg",
        )
        assert r.upload_id is not None


class TestDefectSummary:
    def test_defaults(self):
        s = DefectSummary()
        assert s.total_defects == 0
        assert s.overall_risk_score == 0.0
        assert s.by_severity["low"] == 0

    def test_counts(self):
        s = DefectSummary(
            total_defects=5,
            critical_count=2,
            high_count=1,
            medium_count=1,
            low_count=1,
            requires_manual_review=1,
        )
        assert s.critical_count == 2
        assert s.high_count == 1


# ── Enum Tests ────────────────────────────────────────────────────────────


class TestDefectType:
    def test_all_members_have_severity(self):
        for defect in DefectType:
            assert defect.value in DEFECT_TO_DEFAULT_SEVERITY, f"Missing severity for {defect}"

    def test_all_members_have_component(self):
        for defect in DefectType:
            assert defect.value in DEFECT_TO_COMPONENT, f"Missing component for {defect}"

    def test_all_defects_present(self):
        assert len(DefectType) == 16


class TestSeverityLevel:
    def test_numeric_ordering(self):
        assert SeverityLevel.critical.numeric > SeverityLevel.high.numeric
        assert SeverityLevel.high.numeric > SeverityLevel.medium.numeric
        assert SeverityLevel.medium.numeric > SeverityLevel.low.numeric
        assert SeverityLevel.low.numeric > SeverityLevel.normal.numeric

    def test_component_criticality_all_present(self):
        categories = ["tower_structure", "antenna", "cable", "insulator", "fastener", "foundation", "lighting", "vegetation", "other"]
        for cat in categories:
            assert cat in COMPONENT_CRITICALITY, f"Missing criticality for {cat}"


# ── Detector Registry Tests ──────────────────────────────────────────────


class TestDetectorRegistry:
    def test_yolo_registered(self):
        assert "yolo" in DETECTOR_REGISTRY
        assert "yolov8" in DETECTOR_REGISTRY

    def test_get_detector_yolo(self):
        detector = get_detector("yolo")
        assert isinstance(detector, BaseDetector)
        assert isinstance(detector, YOLODetector)

    def test_get_detector_unknown(self):
        with pytest.raises(ValueError, match="Unknown detector"):
            get_detector("nonexistent")

    def test_register_custom(self):
        @register_detector("test_detector")
        class TestDetector(BaseDetector):
            async def load_model(self): ...
            async def detect(self, image, options=None): return []
            @property
            def metadata(self):
                return DetectorMetadata(name="test", version="1", framework="mock", input_size=(640, 640), supported_defects=["crack"])

        assert "test_detector" in DETECTOR_REGISTRY

    def test_yolo_defect_classes(self):
        assert len(YOLO_DEFECT_CLASSES) == 12
        assert YOLO_DEFECT_CLASSES[0] == "rust"
        assert YOLO_DEFECT_CLASSES[11] == "paint_deterioration"


class TestYOLODetector:
    def test_metadata(self):
        detector = YOLODetector()
        meta = detector.metadata
        assert meta.name == "yolov8"
        assert meta.framework == "ultralytics"
        assert len(meta.supported_defects) == 16

    def test_not_loaded_by_default(self):
        detector = YOLODetector()
        assert detector.is_loaded is False


# ── Post-Processing Tests ─────────────────────────────────────────────────


class TestConfidenceFilter:
    def test_filters_below_threshold(self, sample_detection: DetectionResult):
        low_conf = DetectionResult(
            defect_type=DefectType.rust,
            component_category="tower_structure",
            severity=SeverityLevel.low,
            confidence_score=0.20,
            bbox=BoundingBox(x_min=0, y_min=0, x_max=10, y_max=10, width=10, height=10),
        )
        reportable, low = confidence_filter([sample_detection, low_conf], reportable_threshold=0.6, low_threshold=0.3)
        assert len(reportable) == 1
        assert sample_detection in reportable
        assert len(low) == 1
        assert low_conf in low

    def test_empty_list(self):
        reportable, low = confidence_filter([])
        assert reportable == []
        assert low == []


class TestFilterByConfidence:
    def test_range_filter(self, sample_detection: DetectionResult):
        d1 = DetectionResult(
            defect_type=DefectType.rust,
            component_category="tower_structure",
            severity=SeverityLevel.low,
            confidence_score=0.3,
            bbox=BoundingBox(x_min=0, y_min=0, x_max=10, y_max=10, width=10, height=10),
        )
        d2 = DetectionResult(
            defect_type=DefectType.crack,
            component_category="tower_structure",
            severity=SeverityLevel.critical,
            confidence_score=0.9,
            bbox=BoundingBox(x_min=0, y_min=0, x_max=10, y_max=10, width=10, height=10),
        )
        result = filter_by_confidence([d1, d2], min_confidence=0.5)
        assert len(result) == 1
        assert result[0] == d2

    def test_all_pass(self, sample_detection: DetectionResult):
        result = filter_by_confidence([sample_detection])
        assert len(result) == 1


class TestNMS:
    def test_empty(self):
        assert nms_filter([]) == []

    def test_removes_overlapping(self, sample_bbox: BoundingBox):
        d1 = DetectionResult(
            defect_type=DefectType.crack,
            component_category="tower_structure",
            severity=SeverityLevel.critical,
            confidence_score=0.95,
            bbox=sample_bbox,
        )
        overlapping_bbox = BoundingBox(
            x_min=sample_bbox.x_min + 5,
            y_min=sample_bbox.y_min + 5,
            x_max=sample_bbox.x_max - 5,
            y_max=sample_bbox.y_max - 5,
            width=sample_bbox.width - 10,
            height=sample_bbox.height - 10,
        )
        d2 = DetectionResult(
            defect_type=DefectType.crack,
            component_category="tower_structure",
            severity=SeverityLevel.critical,
            confidence_score=0.60,
            bbox=overlapping_bbox,
        )
        result = nms_filter([d1, d2], iou_threshold=0.3)
        assert len(result) == 1
        assert result[0].confidence_score == 0.95

    def test_keeps_different_classes(self):
        bbox1 = BoundingBox(x_min=0, y_min=0, x_max=100, y_max=100, width=100, height=100)
        bbox2 = BoundingBox(x_min=0, y_min=0, x_max=100, y_max=100, width=100, height=100)
        d1 = DetectionResult(
            defect_type=DefectType.crack,
            component_category="tower_structure",
            severity=SeverityLevel.critical,
            confidence_score=0.9,
            bbox=bbox1,
        )
        d2 = DetectionResult(
            defect_type=DefectType.rust,
            component_category="tower_structure",
            severity=SeverityLevel.low,
            confidence_score=0.8,
            bbox=bbox2,
        )
        result = nms_filter([d1, d2], iou_threshold=0.5)
        assert len(result) == 2

    def test_iou_zero_for_non_overlapping(self):
        a = BoundingBox(x_min=0, y_min=0, x_max=10, y_max=10, width=10, height=10)
        b = BoundingBox(x_min=100, y_min=100, x_max=110, y_max=110, width=10, height=10)
        assert _iou(a, b) == 0.0

    def test_iou_perfect_overlap(self):
        a = BoundingBox(x_min=0, y_min=0, x_max=10, y_max=10, width=10, height=10)
        b = BoundingBox(x_min=0, y_min=0, x_max=10, y_max=10, width=10, height=10)
        assert _iou(a, b) == pytest.approx(1.0)


class TestRiskScore:
    def test_empty_detections(self):
        assert compute_risk_score([]) == 0.0

    def test_single_detection(self, sample_detection: DetectionResult):
        score = compute_risk_score([sample_detection])
        assert 0.0 <= score <= 1.0

    def test_critical_higher_than_low(self):
        bbox = BoundingBox(x_min=0, y_min=0, x_max=10, y_max=10, width=10, height=10)
        critical = DetectionResult(
            defect_type=DefectType.crack,
            component_category="tower_structure",
            severity=SeverityLevel.critical,
            confidence_score=0.95,
            bbox=bbox,
        )
        low = DetectionResult(
            defect_type=DefectType.rust,
            component_category="tower_structure",
            severity=SeverityLevel.low,
            confidence_score=0.40,
            bbox=bbox,
        )
        crit_score = compute_risk_score([critical])
        low_score = compute_risk_score([low])
        assert crit_score > low_score


class TestDefectSummaryCalculation:
    def test_empty(self):
        s = compute_defect_summary([])
        assert s.total_defects == 0

    def test_summary_with_detections(self, sample_detection: DetectionResult):
        s = compute_defect_summary([sample_detection])
        assert s.total_defects == 1
        assert s.by_severity["high"] == 1
        assert s.by_type["corrosion"] == 1
        assert 0.0 <= s.average_confidence <= 1.0
        assert 0.0 <= s.overall_risk_score <= 1.0


# ── Explanation Tests ─────────────────────────────────────────────────────


class TestDefectExplainer:
    @pytest.mark.asyncio
    async def test_explain_known_defect(self, sample_detection: DetectionResult):
        explainer = DefectExplainer()
        entry = await explainer.explain(sample_detection)
        assert isinstance(entry, ExplanationEntry)
        assert entry.defect_type == DefectType.corrosion
        assert len(entry.visual_cues) > 0
        assert "reasoning" in entry.model_dump()

    @pytest.mark.asyncio
    async def test_explain_all_defect_types(self):
        explainer = DefectExplainer()
        bbox = BoundingBox(x_min=0, y_min=0, x_max=10, y_max=10, width=10, height=10)
        for defect in DefectType:
            d = DetectionResult(
                defect_type=defect,
                component_category="tower_structure",
                severity=SeverityLevel.medium,
                confidence_score=0.8,
                bbox=bbox,
            )
            entry = await explainer.explain(d)
            assert entry.defect_type == defect
            assert entry.reasoning is not None

    @pytest.mark.asyncio
    async def test_all_templates_have_required_keys(self):
        for defect_key, template in EXPLANATION_TEMPLATES.items():
            assert "reasoning" in template, f"Missing reasoning in {defect_key}"
            assert "visual_cues" in template, f"Missing visual_cues in {defect_key}"
            assert "recommendation" in template, f"Missing recommendation in {defect_key}"

    @pytest.mark.asyncio
    async def test_explain_batch_respects_max(self, sample_detection: DetectionResult):
        explainer = DefectExplainer()
        detections = [sample_detection] * 20
        entries = await explainer.explain_batch(detections, max_explanations=5)
        assert len(entries) == 5


# ── Preprocessing Tests ────────────────────────────────────────────────────


class TestOpenCVPreprocessor:
    @pytest.mark.asyncio
    async def test_process_passthrough(self, sample_rgb_image: np.ndarray):
        preprocessor = OpenCVPreprocessor()
        result = await preprocessor.process(sample_rgb_image, enable_clahe=False, enable_denoising=False, enable_sharpening=False)
        assert result.shape == sample_rgb_image.shape
        assert result.dtype == sample_rgb_image.dtype

    @pytest.mark.asyncio
    async def test_clahe_changes_image(self, sample_rgb_image: np.ndarray):
        preprocessor = OpenCVPreprocessor()
        result = await preprocessor.process(sample_rgb_image, enable_clahe=True, enable_denoising=False, enable_sharpening=False)
        assert not np.array_equal(result, sample_rgb_image)

    @pytest.mark.asyncio
    async def test_denoise_changes_image(self, sample_rgb_image: np.ndarray):
        preprocessor = OpenCVPreprocessor()
        result = await preprocessor.process(sample_rgb_image, enable_clahe=False, enable_denoising=True, enable_sharpening=False)
        assert not np.array_equal(result, sample_rgb_image)

    def test_letterbox_maintains_aspect(self, sample_rgb_image: np.ndarray):
        result, scale, padding = OpenCVPreprocessor.letterbox(sample_rgb_image, target_size=640)
        assert result.shape[0] == 640
        assert result.shape[1] == 640

    def test_normalize_range(self, sample_rgb_image: np.ndarray):
        normalized = OpenCVPreprocessor.normalize(sample_rgb_image)
        assert normalized.min() >= 0.0
        assert normalized.max() <= 1.0


# ── File Handler / Validation Tests ────────────────────────────────────────


class TestImageValidator:
    def test_accepts_valid_format(self, real_jpeg_bytes: bytes):
        validator = ImageValidator()
        validator.validate("test.jpg", real_jpeg_bytes)

    def test_rejects_invalid_format(self):
        validator = ImageValidator()
        with pytest.raises(ValueError, match="Format"):
            validator.validate("test.exe", b"data" * 100)

    def test_rejects_oversized_file(self, real_jpeg_bytes: bytes):
        validator = ImageValidator()
        large_data = real_jpeg_bytes * 10000
        with pytest.raises(ValueError, match="too large"):
            validator.validate("test.jpg", large_data)

    @pytest.mark.asyncio
    async def test_extract_metadata(self, sample_jpeg: Path):
        meta = await ImageValidator.extract_metadata(sample_jpeg)
        assert meta.width_px == 640
        assert meta.height_px == 480
        assert meta.format == "jpg"
        assert meta.file_size_bytes > 0


class TestFileHandler:
    @pytest.mark.asyncio
    async def test_save_upload(self, tmp_path: Path, real_jpeg_bytes: bytes):
        handler = FileHandler()
        content = real_jpeg_bytes
        response = await handler.save_upload("test_image.jpg", content)
        assert isinstance(response, ImageUploadResponse)
        assert response.format == "jpg"
        assert response.file_size_bytes == len(content)

    @pytest.mark.asyncio
    async def test_read_nonexistent_image(self, tmp_path: Path):
        handler = FileHandler()
        with pytest.raises(FileNotFoundError):
            await handler.read_image(str(tmp_path / "nonexistent.jpg"))

    @pytest.mark.asyncio
    async def test_optimize_image_downscale(self, sample_rgb_image: np.ndarray):
        handler = FileHandler()
        optimized = await handler.optimize_image(sample_rgb_image, max_dimension=320)
        assert max(optimized.shape[:2]) <= 320

    @pytest.mark.asyncio
    async def test_optimize_image_no_change(self, sample_rgb_image: np.ndarray):
        handler = FileHandler()
        optimized = await handler.optimize_image(sample_rgb_image, max_dimension=4000)
        assert optimized.shape == sample_rgb_image.shape


# ── Augmentation Tests ─────────────────────────────────────────────────────


class TestImageAugmenter:
    def test_training_augment(self, sample_rgb_image: np.ndarray):
        augmenter = ImageAugmenter(seed=42)
        augmented = augmenter.augment_training(sample_rgb_image)
        assert augmented.shape == sample_rgb_image.shape
        assert augmented.dtype == np.uint8

    def test_tta_transforms(self):
        augmenter = ImageAugmenter()
        transforms = augmenter.get_tta_transforms()
        assert len(transforms) == 2
        names = [t[0] for t in transforms]
        assert "original" in names
        assert "hflip" in names

    def test_rotate(self, sample_rgb_image: np.ndarray):
        augmenter = ImageAugmenter()
        rotated = augmenter.rotate(sample_rgb_image, 90)
        assert rotated.shape[:2] == sample_rgb_image.shape[:2]


# ── Pipeline Tests ─────────────────────────────────────────────────────────


class TestInspectionPipeline:
    @pytest.mark.asyncio
    async def test_process_single_returns_report(self, sample_jpeg: Path):
        pipeline = InspectionPipeline()
        report = await pipeline.process_single(sample_jpeg)
        assert isinstance(report, InspectionReport)
        assert report.image_metadata is not None
        assert report.image_metadata.width_px == 640

    @pytest.mark.asyncio
    async def test_process_single_failed_for_missing(self):
        pipeline = InspectionPipeline()
        report = await pipeline.process_single("/nonexistent/path.jpg")
        assert report.status == InspectionStatus.failed

    @pytest.mark.asyncio
    async def test_detect_returns_list(self, sample_rgb_image: np.ndarray):
        pipeline = InspectionPipeline()
        detections = await pipeline.detect(sample_rgb_image)
        assert isinstance(detections, list)

    @pytest.mark.asyncio
    async def test_process_batch_empty(self):
        pipeline = InspectionPipeline()
        with pytest.raises(ValueError, match="Batch size"):
            large_list = ["fake.jpg"] * 100
            await pipeline.process_batch(large_list)


# ── Config Tests ────────────────────────────────────────────────────────────


class TestVisionSettings:
    def test_defaults(self):
        settings = VisionSettings()
        assert settings.model_conf_threshold == 0.25
        assert settings.model_iou_threshold == 0.45
        assert settings.upload_max_size_mb == 50
        assert settings.batch_max_images == 50
        assert settings.confidence_threshold_reportable == 0.60

    def test_allowed_formats(self):
        settings = VisionSettings()
        assert "jpg" in settings.allowed_formats_list
        assert "png" in settings.allowed_formats_list
        assert "exe" not in settings.allowed_formats_list

    def test_upload_max_bytes(self):
        settings = VisionSettings()
        assert settings.upload_max_size_bytes == 50 * 1024 * 1024

    def test_risk_weights(self):
        settings = VisionSettings()
        weights = settings.risk_weights
        assert "severity" in weights
        assert "confidence" in weights
        assert "component_criticality" in weights


# ── Serialization Tests ────────────────────────────────────────────────────


class TestSerialization:
    def test_detection_result_json(self, sample_detection: DetectionResult):
        data = sample_detection.model_dump()
        json_str = json.dumps(data, default=str)
        restored = json.loads(json_str)
        assert restored["defect_type"] == "corrosion"
        assert restored["severity"] == "high"
        assert restored["confidence_score"] == 0.87

    def test_inspection_report_json(self, sample_detection: DetectionResult):
        report = InspectionReport(detections=[sample_detection], status=InspectionStatus.completed)
        data = report.model_dump()
        assert data["status"] == "completed"
        assert len(data["detections"]) == 1

    def test_batch_result_json(self, sample_detection: DetectionResult):
        batch = BatchDetectionResult(
            images_processed=2,
            total_defects_found=3,
            results=[sample_detection],
        )
        data = batch.model_dump()
        assert data["images_processed"] == 2
        assert data["total_defects_found"] == 3
