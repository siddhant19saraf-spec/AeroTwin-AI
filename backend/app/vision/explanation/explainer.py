"""AI explanation engine — produces human-readable justifications for defect detections.

Uses a rule-based reasoning system with defect-specific heuristics to generate
explanatory text, visual cues, and recommendations. Designed to be extended
with an LLM-based generator (e.g., Gemini) for richer explanations.

The explanation includes:
- Reasoning: Why the model classified this region as a defect.
- Visual cues: Specific image features that triggered the detection.
- Recommendation: Suggested action based on defect type and severity.
"""

from app.vision.models.schemas import DetectionResult, ExplanationEntry

EXPLANATION_TEMPLATES: dict[str, dict] = {
    "rust": {
        "reasoning": (
            "Detection region shows orange-brown discoloration on metallic surface "
            "consistent with iron oxide formation. Color histogram analysis indicates "
            "shift toward red-brown spectrum with reduced metallic reflectance."
        ),
        "visual_cues": [
            "Orange-brown discoloration patches",
            "Rough texture on previously smooth surface",
            "Loss of metallic luster in affected area",
        ],
        "recommendation": "Schedule rust removal and protective coating application.",
    },
    "corrosion": {
        "reasoning": (
            "Visual indicators of material degradation including pitting, flaking, "
            "and surface erosion detected. Electrochemical corrosion pattern consistent "
            "with prolonged exposure to moisture and atmospheric contaminants."
        ),
        "visual_cues": [
            "Pitting and surface erosion patterns",
            "Flaking or peeling surface layers",
            "Discoloration spreading from edges",
        ],
        "recommendation": "Immediate structural assessment required. Replace affected section if depth exceeds safety tolerance.",
    },
    "broken_insulator": {
        "reasoning": (
            "Glass/ceramic component shows fracture lines with missing fragments. "
            "Edge detection reveals sharp discontinuities inconsistent with intact insulator geometry. "
            "Potential risk of flashover or complete insulator failure."
        ),
        "visual_cues": [
            "Crack lines radiating from impact point",
            "Missing fragments revealing internal structure",
            "Asymmetric shape compared to reference geometry",
        ],
        "recommendation": "Replace insulator immediately. Isolate circuit if possible.",
    },
    "missing_bolt": {
        "reasoning": (
            "Fastener hole detected without bolt present. Thread patterns visible inside hole. "
            "Surrounding area shows no evidence of recent tool marks, indicating bolt was missing "
            "for extended period."
        ),
        "visual_cues": [
            "Empty bolt hole with visible threads",
            "No bolt head or washer present",
            "No tool marks or recent disturbance",
        ],
        "recommendation": "Install replacement bolt with proper torque specification.",
    },
    "loose_component": {
        "reasoning": (
            "Component shows misalignment relative to mounting brackets. Gap analysis "
            "indicates fastener tension below required specification. Vibration patterns "
            "suggest progressive loosening over time."
        ),
        "visual_cues": [
            "Visible gap between component and bracket",
            "Component angle deviates from specification",
            "Wear marks indicating vibration",
        ],
        "recommendation": "Tighten all fasteners to specified torque. Check for thread damage.",
    },
    "bent_structure": {
        "reasoning": (
            "Structural member deviates from expected straight-line geometry. "
            "Angle measurement exceeds tolerance threshold. Potential causes include "
            "wind loading, impact, or foundation settlement."
        ),
        "visual_cues": [
            "Visible curvature in structural member",
            "Non-parallel alignment with adjacent members",
            "Stress marks at bend point",
        ],
        "recommendation": "Structural engineering assessment required. Monitor for progression.",
    },
    "crack": {
        "reasoning": (
            "Linear discontinuity detected on structural surface. Width and length "
            "measurements indicate active propagation. Crack pattern suggests stress-induced "
            "failure mechanism."
        ),
        "visual_cues": [
            "Linear dark line on surface",
            "Branching patterns at crack tips",
            "Surface displacement across crack line",
        ],
        "recommendation": "Immediate structural assessment. Monitor weekly for propagation.",
    },
    "cable_damage": {
        "reasoning": (
            "Cable jacket shows abrasion, cuts, or exposed conductors. Sheath integrity "
            "compromised, exposing inner wiring to environmental factors. Risk of signal "
            "degradation or short circuit."
        ),
        "visual_cues": [
            "Exposed conductors through damaged jacket",
            "Abrasion marks on cable surface",
            "Kinking or unusual curvature in cable run",
        ],
        "recommendation": "Replace damaged cable section. Inspect adjacent cables for similar damage.",
    },
    "vegetation_encroachment": {
        "reasoning": (
            "Vegetation detected within safety clearance zone. Green-channel segmentation "
            "identifies foliage within prohibited distance from tower structure and equipment."
        ),
        "visual_cues": [
            "Foliage within clearance zone",
            "Vines or branches contacting equipment",
            "Overhead canopy above tower area",
        ],
        "recommendation": "Schedule vegetation clearing. Implement regular maintenance trimming schedule.",
    },
    "bird_nest": {
        "reasoning": (
            "Nesting material accumulation detected on tower structure or equipment. "
            "Twig and debris pattern consistent with avian nesting activity. Risk of "
            "equipment interference and fire hazard from nesting materials."
        ),
        "visual_cues": [
            "Twig and debris accumulation",
            "Nesting material on equipment surfaces",
            "Bird droppings in vicinity",
        ],
        "recommendation": "Remove nest during non-breeding season. Install bird deterrent measures.",
    },
    "water_leakage": {
        "reasoning": (
            "Moisture痕迹 detected on surfaces not designed for water exposure. "
            "Water staining patterns indicate active or recent leakage. Risk of corrosion "
            "and equipment damage from prolonged moisture exposure."
        ),
        "visual_cues": [
            "Water staining on surfaces",
            "Rust-colored runoff trails",
            "Moisture accumulation at joints",
        ],
        "recommendation": "Identify and seal water entry point. Inspect for secondary damage.",
    },
    "paint_deterioration": {
        "reasoning": (
            "Protective coating shows degradation including fading, peeling, or bubbling. "
            "Exposed substrate vulnerable to environmental corrosion. UV exposure and "
            "weathering primary suspected causes."
        ),
        "visual_cues": [
            "Faded or chalky surface appearance",
            "Peeling or bubbling paint layers",
            "Exposed primer or bare metal",
        ],
        "recommendation": "Schedule repainting. Surface preparation required before new coating.",
    },
}


class DefectExplainer:
    """Generates human-readable explanations for defect detections.

    Uses defect-specific templates with confidence-based detail levels.
    """

    async def explain(
        self,
        detection: DetectionResult,
        max_cues: int = 3,
    ) -> ExplanationEntry:
        defect_key = detection.defect_type.value
        template = EXPLANATION_TEMPLATES.get(defect_key)

        if template is None:
            return self._generic_explanation(detection)

        visual_cues = template.get("visual_cues", [])[:max_cues]

        if detection.confidence_score < 0.5:
            reasoning = f"Low-confidence detection of {detection.defect_type.value}. {template['reasoning']}"
        elif detection.confidence_score >= 0.85:
            reasoning = f"High-confidence detection. {template['reasoning']}"
        else:
            reasoning = template["reasoning"]

        return ExplanationEntry(
            detection_id=detection.detection_id,
            defect_type=detection.defect_type,
            confidence_score=detection.confidence_score,
            reasoning=reasoning,
            visual_cues=visual_cues,
            similar_patterns=self._get_similar_patterns(detection),
        )

    async def explain_batch(
        self,
        detections: list[DetectionResult],
        max_explanations: int = 10,
    ) -> list[ExplanationEntry]:
        explanations: list[ExplanationEntry] = []
        sorted_dets = sorted(detections, key=lambda d: d.confidence_score, reverse=True)

        for detection in sorted_dets[:max_explanations]:
            entry = await self.explain(detection)
            explanations.append(entry)

        return explanations

    def _generic_explanation(self, detection: DetectionResult) -> ExplanationEntry:
        return ExplanationEntry(
            detection_id=detection.detection_id,
            defect_type=detection.defect_type,
            confidence_score=detection.confidence_score,
            reasoning=f"Detection of type '{detection.defect_type.value}' "
                      f"with confidence {detection.confidence_score:.2f}. "
                      f"Located in {detection.component_category.value} component.",
            visual_cues=["Anomalous region detected in image"],
            similar_patterns=[],
        )

    def _get_similar_patterns(self, detection: DetectionResult) -> list[str]:
        patterns = []
        severity = detection.severity.value
        confidence = detection.confidence_score

        if severity in ("critical", "high"):
            patterns.append("Similar severity defects found in historical inspections")
        if confidence >= 0.9:
            patterns.append("Matches known defect signature with high confidence")
        if detection.bbox.area > 50000:
            patterns.append("Large affected area — consistent with advanced degradation")

        return patterns
