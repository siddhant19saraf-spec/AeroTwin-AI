"""Tests for vision engine Pydantic models and enums."""

from app.vision.models.enums import (
    DEFECT_TO_COMPONENT,
    DEFECT_TO_DEFAULT_SEVERITY,
    ComponentCategory,
    DefectType,
    ProcessingStage,
    QueueStatus,
    RepairPriority,
    SeverityLevel,
)
from app.vision.models.schemas import (
    BoundingBox,
    DefectSummary,
    DetectionResult,
    ExplanationEntry,
    InferenceQueueItem,
    InspectionReport,
    ProcessingOptions,
)


class TestDefectTypes:
    def test_all_defect_types_present(self):
        types = [d.value for d in DefectType]
        expected = [
            "rust", "corrosion", "crack", "broken_bolt", "loose_bolt",
            "bent_member", "damaged_antenna", "cable_damage", "missing_component",
            "paint_failure", "bird_nest", "vegetation", "structural_deformation",
            "water_leakage", "surface_damage", "unknown_anomaly",
        ]
        for e in expected:
            assert e in types, f"Missing defect type: {e}"
        assert len(types) == 16

    def test_all_defects_have_component_mapping(self):
        for d in DefectType:
            assert d.value in DEFECT_TO_COMPONENT, f"Missing component mapping: {d.value}"

    def test_all_defects_have_default_severity(self):
        for d in DefectType:
            assert d.value in DEFECT_TO_DEFAULT_SEVERITY, f"Missing default severity: {d.value}"


class TestSeverityLevel:
    def test_normal_added(self):
        assert SeverityLevel.normal.value == "normal"

    def test_numeric_values(self):
        assert SeverityLevel.critical.numeric == 4
        assert SeverityLevel.high.numeric == 3
        assert SeverityLevel.medium.numeric == 2
        assert SeverityLevel.low.numeric == 1
        assert SeverityLevel.normal.numeric == 0


class TestNewEnums:
    def test_queue_status(self):
        assert QueueStatus.queued.value == "queued"
        assert QueueStatus.processing.value == "processing"
        assert QueueStatus.completed.value == "completed"
        assert QueueStatus.failed.value == "failed"
        assert QueueStatus.cancelled.value == "cancelled"

    def test_repair_priority(self):
        assert RepairPriority.immediate.value == "immediate"
        assert RepairPriority.urgent.value == "urgent"
        assert RepairPriority.scheduled.value == "scheduled"
        assert RepairPriority.monitor.value == "monitor"


class TestDetectionResult:
    def test_detection_result_creation(self):
        bbox = BoundingBox(x_min=0.1, y_min=0.2, x_max=0.5, y_max=0.6, width=0.4, height=0.4)
        det = DetectionResult(
            defect_type=DefectType.crack,
            component_category=ComponentCategory.tower_structure,
            severity=SeverityLevel.critical,
            confidence_score=0.92,
            bbox=bbox,
        )
        assert det.detection_id is not None
        assert det.defect_type == DefectType.crack
        assert det.severity == SeverityLevel.critical
        assert det.repair_priority == RepairPriority.monitor

    def test_detection_result_with_repair_priority(self):
        bbox = BoundingBox(x_min=0, y_min=0, x_max=0.5, y_max=0.5, width=0.5, height=0.5)
        det = DetectionResult(
            defect_type=DefectType.corrosion,
            component_category=ComponentCategory.tower_structure,
            severity=SeverityLevel.critical,
            confidence_score=0.95,
            bbox=bbox,
            repair_priority=RepairPriority.immediate,
        )
        assert det.repair_priority == RepairPriority.immediate

    def test_detection_result_new_fields(self):
        bbox = BoundingBox(x_min=0, y_min=0, x_max=0.5, y_max=0.5, width=0.5, height=0.5)
        det = DetectionResult(
            defect_type=DefectType.structural_deformation,
            component_category=ComponentCategory.tower_structure,
            severity=SeverityLevel.high,
            confidence_score=0.85,
            bbox=bbox,
            affected_area_description="Lower diagonal brace",
            recommended_inspection="Ultrasonic thickness testing",
            recommended_repair="Replace deformed member",
        )
        assert det.affected_area_description == "Lower diagonal brace"
        assert det.recommended_inspection is not None
        assert det.recommended_repair is not None


class TestExplanationEntry:
    def test_explanation_entry_new_fields(self):
        exp = ExplanationEntry(
            detection_id="test-1",
            defect_type=DefectType.crack,
            confidence_score=0.91,
            reasoning="Edge detection reveals fracture line",
            confidence_explanation="High edge response consistent with crack patterns",
            affected_area="Welded joint at node 4",
            recommended_inspection="Magnetic particle inspection",
            recommended_repair="Weld repair per AWS D1.1",
        )
        assert exp.confidence_explanation is not None
        assert exp.affected_area == "Welded joint at node 4"
        assert exp.recommended_inspection is not None
        assert exp.recommended_repair is not None


class TestInspectionReport:
    def test_report_has_new_fields(self):
        report = InspectionReport()
        assert report.annotated_image_path is None
        assert report.detector_used == "yolo"
        assert report.mission_id is None

    def test_report_with_detections(self):
        bbox = BoundingBox(x_min=0, y_min=0, x_max=0.5, y_max=0.5, width=0.5, height=0.5)
        det = DetectionResult(
            defect_type=DefectType.rust,
            component_category=ComponentCategory.tower_structure,
            severity=SeverityLevel.low,
            confidence_score=0.65,
            bbox=bbox,
        )
        report = InspectionReport(detections=[det])
        assert len(report.detections) == 1
        assert report.detector_used == "yolo"


class TestDefectSummary:
    def test_summary_has_priority_and_normal(self):
        summary = DefectSummary()
        assert summary.by_priority is not None
        assert summary.normal_count == 0

    def test_processing_stage_has_annotation(self):
        assert ProcessingStage.annotation.value == "annotation"


class TestInferenceQueueItem:
    def test_queue_item_creation(self):
        item = InferenceQueueItem(
            image_path="/tmp/test.jpg",
            original_filename="test.jpg",
        )
        assert item.image_path == "/tmp/test.jpg"
        assert item.status.value == "queued"
        assert item.detector == "yolo"
        assert item.max_retries == 3


class TestProcessingOptions:
    def test_options_new_fields(self):
        opts = ProcessingOptions(detector="rt-detr", generate_annotated_image=True)
        assert opts.detector == "rt-detr"
        assert opts.generate_annotated_image is True
