# Vision Engine

## Overview

The Vision Engine provides **automated defect detection and classification** from drone-captured tower inspection imagery. It runs **YOLOv8** models optimized with ONNX Runtime for low-latency inference.

## Pipeline

```mermaid
graph LR
    A[Drone Image] --> B[Preprocessor]
    B --> C[YOLOv8 Detector]
    C --> D[Non-Max Suppression]
    D --> E[Classifier]
    E --> F[Confidence Filter]
    F --> G[Result Merger]
    G --> H[Defect Records]

    B --> B1[Resize 640x640]
    B --> B2[Normalize]
    B --> B3[Color Space]
    C --> C1[ONNX Runtime]
    C --> C2[GPU/CUDA]
```

## Defect Classes

| Class | Description | Severity | Typical Size |
|-------|-------------|----------|-------------|
| `crack` | Linear fracture on structural | High | 5-50 cm |
| `erosion` | Leading edge coating loss | Medium | 10-100 cm |
| `delamination` | Layer separation in composite | Critical | 10-200 cm |
| `lightning_strike` | Burn mark from electrical discharge | High | 20-100 cm |
| `cavitation` | Surface pitting from water impact | Low | 1-10 cm |
| `corrosion` | Metal component oxidation | Medium | 5-50 cm |
| `foreign_object` | Impact debris embedded in surface | Variable | 1-20 cm |

## Model Performance

| Metric | Value |
|--------|-------|
| mAP@0.5 | 95.4% |
| mAP@0.5:0.95 | 78.2% |
| Inference time (GPU) | ~120ms |
| Inference time (CPU) | ~450ms |
| Model size | 14.5 MB (ONNX) |
| Training data | 12,400 annotated images |

## Inference API

```python
@app.post("/api/v1/vision/analyze")
async def analyze_inspection_image(
    image: UploadFile,
    confidence_threshold: float = Query(0.5, ge=0, le=1),
):
    """Run defect detection on an inspection image."""
    contents = await image.read()
    detections = await vision_engine.detect(
        contents,
        confidence_threshold=confidence_threshold,
    )
    return {
        "defects": [d.to_dict() for d in detections],
        "processing_time_ms": detections.processing_time,
        "image_dimensions": detections.image_dims,
    }
```

## Response Format

```json
{
  "defects": [
    {
      "class": "crack",
      "confidence": 0.94,
      "bbox": [120, 340, 180, 420],
      "centroid": [150, 380],
      "area_px": 4800,
      "severity": "high",
      "recommendation": "Schedule repair within 30 days"
    }
  ],
  "processing_time_ms": 127,
  "image_dimensions": {"width": 1920, "height": 1080}
}
```

## Integration with ADK

The Vision Agent wraps the engine as an ADK tool:

```python
class VisionAgent(Agent):
    """Specialist agent for structural defect analysis."""

    @tool
    async def analyze_inspection_image(
        self,
        image_url: str,
        tower_id: str,
        confidence_threshold: float = 0.5,
    ) -> AnalysisResult:
        """Download image from URL, run detection, return defects."""
        image = await download_from_gcs(image_url)
        detections = await vision_engine.detect(image, confidence_threshold)
        await self.store_results(tower_id, detections)
        return AnalysisResult(defects=detections, tower_id=tower_id)
```
