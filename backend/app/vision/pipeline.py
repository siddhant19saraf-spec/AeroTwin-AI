"""Inspection pipeline — orchestrates the full image processing workflow.

Pipeline stages (in order):
1. Upload & validation
2. Image optimization (downscale if needed)
3. Metadata extraction
4. OpenCV preprocessing (CLAHE, denoise, sharpen)
5. YOLO inference
6. Post-processing (NMS)
7. Confidence filtering
8. AI explanation (optional)
9. Risk scoring & defect summary
10. Result generation

Design: Stage-based architecture enables easy insertion/removal of stages.
"""

import time
from collections.abc import Callable
from pathlib import Path

import numpy as np

from app.vision.config import get_vision_settings
from app.vision.engine.base import BaseDetector
from app.vision.engine.yolo_detector import YOLODetector
from app.vision.explanation.explainer import DefectExplainer
from app.vision.models.enums import InspectionStatus, ProcessingStage
from app.vision.models.schemas import (
    BatchDetectionResult,
    DetectionResult,
    InspectionReport,
    ProcessingOptions,
)
from app.vision.postprocessing.nms import nms_filter
from app.vision.postprocessing.scoring import (
    compute_defect_summary,
    compute_risk_score,
    confidence_filter,
)
from app.vision.preprocessing.opencv_pipeline import OpenCVPreprocessor
from app.vision.storage.file_handler import FileHandler, ImageValidator

PipelineStage = Callable[..., dict | None]


class InspectionPipeline:
    """Orchestrates the full image-to-results processing pipeline.

    Usage:
        pipeline = InspectionPipeline()
        report = await pipeline.process_single(image_path)
        batch_report = await pipeline.process_batch([path1, path2, ...])
    """

    def __init__(
        self,
        detector: BaseDetector | None = None,
        preprocessor: OpenCVPreprocessor | None = None,
        explainer: DefectExplainer | None = None,
        file_handler: FileHandler | None = None,
    ) -> None:
        self._settings = get_vision_settings()
        self._detector = detector or YOLODetector()
        self._preprocessor = preprocessor or OpenCVPreprocessor()
        self._explainer = explainer or DefectExplainer()
        self._file_handler = file_handler or FileHandler()
        self._validator = ImageValidator()

    async def process_single(
        self,
        image_path: str | Path,
        options: ProcessingOptions | None = None,
    ) -> InspectionReport:
        """Process a single image through the full pipeline.

        Args:
            image_path: Path to the image file.
            options: Optional processing overrides.

        Returns:
            Complete InspectionReport with detections, summary, and metadata.
        """
        report = InspectionReport()
        opts = options or ProcessingOptions()
        stages: dict[str, float] = {}

        try:
            report.current_stage = ProcessingStage.upload
            image = await self._file_handler.read_image(image_path)
            report.current_stage = ProcessingStage.validation
            report.current_stage = ProcessingStage.optimization
            image = await self._file_handler.optimize_image(image)

            t0 = time.perf_counter()
            report.image_metadata = await ImageValidator.extract_metadata(
                Path(image_path) if isinstance(image_path, str) else image_path,
            )
            stages["metadata_extraction"] = (time.perf_counter() - t0) * 1000

            t0 = time.perf_counter()
            report.current_stage = ProcessingStage.preprocessing
            processed = await self._preprocessor.process(
                image,
                enable_clahe=opts.enable_clahe,
                enable_denoising=opts.enable_denoising,
                enable_sharpening=opts.enable_sharpening,
            )
            stages["preprocessing"] = (time.perf_counter() - t0) * 1000

            t0 = time.perf_counter()
            report.current_stage = ProcessingStage.inference
            detections = await self._detector.detect(processed, opts)
            stages["inference"] = (time.perf_counter() - t0) * 1000

            t0 = time.perf_counter()
            report.current_stage = ProcessingStage.postprocessing
            iou = opts.iou_threshold or self._settings.model_iou_threshold
            detections = nms_filter(detections, iou_threshold=iou)
            stages["postprocessing"] = (time.perf_counter() - t0) * 1000

            t0 = time.perf_counter()
            report.current_stage = ProcessingStage.confidence_filtering
            reportable, _ = confidence_filter(detections)
            stages["confidence_filtering"] = (time.perf_counter() - t0) * 1000

            t0 = time.perf_counter()
            report.current_stage = ProcessingStage.result_generation
            risk_score = compute_risk_score(reportable)
            summary = compute_defect_summary(reportable, risk_score)
            report.summary = summary

            if opts.enable_explanation and self._settings.explanation_enabled:
                explanations = await self._explainer.explain_batch(
                    reportable,
                    max_explanations=self._settings.explanation_max_defects,
                )
                report.explanations = explanations

            report.detections = reportable
            stages["result_generation"] = (time.perf_counter() - t0) * 1000

            report.status = InspectionStatus.completed
            report.current_stage = ProcessingStage.storage

        except Exception as exc:
            report.status = InspectionStatus.failed
            report.error_message = str(exc)

        report.processing_stages = stages
        report.total_processing_time_ms = sum(stages.values())
        report.completed_at = report.created_at
        return report

    async def process_batch(
        self,
        image_paths: list[str | Path],
        options: ProcessingOptions | None = None,
    ) -> BatchDetectionResult:
        """Process multiple images and aggregate results.

        Args:
            image_paths: List of paths to image files.
            options: Optional processing overrides.

        Returns:
            BatchDetectionResult with aggregated detections.
        """
        if len(image_paths) > self._settings.batch_max_images:
            msg = f"Batch size {len(image_paths)} exceeds maximum {self._settings.batch_max_images}"
            raise ValueError(msg)

        import asyncio

        semaphore = asyncio.Semaphore(self._settings.batch_max_parallel)

        async def _process_one(path: str | Path) -> InspectionReport:
            async with semaphore:
                return await self.process_single(path, options)

        t0 = time.perf_counter()
        tasks = [_process_one(p) for p in image_paths]
        reports = await asyncio.gather(*tasks, return_exceptions=True)

        all_detections: list[DetectionResult] = []
        errors: list[str] = []
        images_processed = 0
        images_failed = 0

        for i, report in enumerate(reports):
            if isinstance(report, Exception):
                images_failed += 1
                errors.append(f"Image {image_paths[i]}: {report}")
            else:
                images_processed += 1
                all_detections.extend(report.detections)
                if report.error_message:
                    errors.append(f"Image {image_paths[i]}: {report.error_message}")

        risk_score = compute_risk_score(all_detections)
        summary = compute_defect_summary(all_detections, risk_score)

        status = InspectionStatus.completed
        if images_failed > 0 and images_processed == 0:
            status = InspectionStatus.failed
        elif images_failed > 0:
            status = InspectionStatus.partially_completed

        return BatchDetectionResult(
            images_processed=images_processed,
            images_failed=images_failed,
            total_defects_found=len(all_detections),
            results=all_detections,
            status=status,
            processing_time_ms=(time.perf_counter() - t0) * 1000,
            errors=errors,
        )

    async def detect(
        self,
        image: np.ndarray,
        options: ProcessingOptions | None = None,
    ) -> list[DetectionResult]:
        """Quick detection without full pipeline — for real-time use.

        Args:
            image: RGB numpy array.
            options: Optional processing overrides.

        Returns:
            List of detected defects.
        """
        opts = options or ProcessingOptions()
        processed = await self._preprocessor.process(
            image,
            enable_clahe=opts.enable_clahe,
            enable_denoising=opts.enable_denoising,
            enable_sharpening=opts.enable_sharpening,
        )
        detections = await self._detector.detect(processed, opts)
        iou = opts.iou_threshold or self._settings.model_iou_threshold
        detections = nms_filter(detections, iou_threshold=iou)
        reportable, _ = confidence_filter(detections)
        return reportable
