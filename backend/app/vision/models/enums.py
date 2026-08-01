"""Enumerations for the computer vision inspection engine."""

from enum import Enum


class DefectType(str, Enum):
    rust = "rust"
    corrosion = "corrosion"
    crack = "crack"
    broken_bolt = "broken_bolt"
    loose_bolt = "loose_bolt"
    bent_member = "bent_member"
    damaged_antenna = "damaged_antenna"
    cable_damage = "cable_damage"
    missing_component = "missing_component"
    paint_failure = "paint_failure"
    bird_nest = "bird_nest"
    vegetation = "vegetation"
    structural_deformation = "structural_deformation"
    water_leakage = "water_leakage"
    surface_damage = "surface_damage"
    unknown_anomaly = "unknown_anomaly"


SEVERITY_ORDER: dict[str, int] = {
    "critical": 4,
    "high": 3,
    "medium": 2,
    "low": 1,
    "normal": 0,
}


class SeverityLevel(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"
    normal = "normal"

    @property
    def numeric(self) -> int:
        return SEVERITY_ORDER.get(self.value, 0)


class ComponentCategory(str, Enum):
    tower_structure = "tower_structure"
    antenna = "antenna"
    cable = "cable"
    insulator = "insulator"
    fastener = "fastener"
    foundation = "foundation"
    lighting = "lighting"
    vegetation = "vegetation"
    other = "other"


DEFECT_TO_COMPONENT: dict[str, str] = {
    "rust": "tower_structure",
    "corrosion": "tower_structure",
    "crack": "tower_structure",
    "broken_bolt": "fastener",
    "loose_bolt": "fastener",
    "bent_member": "tower_structure",
    "damaged_antenna": "antenna",
    "cable_damage": "cable",
    "missing_component": "fastener",
    "paint_failure": "tower_structure",
    "bird_nest": "antenna",
    "vegetation": "vegetation",
    "structural_deformation": "tower_structure",
    "water_leakage": "foundation",
    "surface_damage": "tower_structure",
    "unknown_anomaly": "other",
}

DEFECT_TO_DEFAULT_SEVERITY: dict[str, str] = {
    "rust": "low",
    "corrosion": "high",
    "crack": "critical",
    "broken_bolt": "high",
    "loose_bolt": "medium",
    "bent_member": "high",
    "damaged_antenna": "high",
    "cable_damage": "high",
    "missing_component": "high",
    "paint_failure": "low",
    "bird_nest": "medium",
    "vegetation": "medium",
    "structural_deformation": "critical",
    "water_leakage": "medium",
    "surface_damage": "low",
    "unknown_anomaly": "medium",
}

SEVERITY_RISK_WEIGHTS: dict[str, float] = {
    "critical": 1.0,
    "high": 0.75,
    "medium": 0.5,
    "low": 0.25,
    "normal": 0.0,
}

COMPONENT_CRITICALITY: dict[str, float] = {
    "tower_structure": 1.0,
    "antenna": 0.9,
    "cable": 0.8,
    "insulator": 0.85,
    "fastener": 0.7,
    "foundation": 1.0,
    "lighting": 0.3,
    "vegetation": 0.2,
    "other": 0.1,
}


class InspectionStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"
    partially_completed = "partially_completed"


class ProcessingStage(str, Enum):
    upload = "upload"
    validation = "validation"
    optimization = "optimization"
    metadata_extraction = "metadata_extraction"
    preprocessing = "preprocessing"
    inference = "inference"
    postprocessing = "postprocessing"
    confidence_filtering = "confidence_filtering"
    result_generation = "result_generation"
    annotation = "annotation"
    storage = "storage"


class QueueStatus(str, Enum):
    queued = "queued"
    processing = "processing"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class RepairPriority(str, Enum):
    immediate = "immediate"
    urgent = "urgent"
    scheduled = "scheduled"
    monitor = "monitor"


PRIORITY_FROM_SEVERITY: dict[str, str] = {
    "critical": "immediate",
    "high": "urgent",
    "medium": "scheduled",
    "low": "monitor",
    "normal": "monitor",
}
