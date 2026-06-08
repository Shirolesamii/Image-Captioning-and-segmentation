from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

import torch
from PIL import Image, ImageDraw
from torchvision import models


@dataclass
class Detection:
    label: str
    score: float
    box: List[float]


@dataclass
class SceneAnalysis:
    detections: List[Detection]
    object_counts: Dict[str, int]
    people_count: int
    glasses_count: int
    bottles_count: int
    estimated_background: str


class SceneAnalyzer:
    """Detect scene objects and infer simple event/background context."""

    def __init__(self, score_threshold: float = 0.55) -> None:
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.score_threshold = score_threshold

        weights = models.detection.FasterRCNN_ResNet50_FPN_Weights.DEFAULT
        self.categories = weights.meta["categories"]
        self.preprocess = weights.transforms()

        self.model = models.detection.fasterrcnn_resnet50_fpn(weights=weights)
        self.model.eval().to(self.device)

    def analyze(self, image: Image.Image, caption: Optional[str] = None) -> SceneAnalysis:
        tensor = self.preprocess(image).unsqueeze(0).to(self.device)

        with torch.no_grad():
            output = self.model(tensor)[0]

        detections: List[Detection] = []
        counts: Dict[str, int] = {}

        boxes = output["boxes"].cpu().tolist()
        labels = output["labels"].cpu().tolist()
        scores = output["scores"].cpu().tolist()

        for box, label_idx, score in zip(boxes, labels, scores):
            if score < self.score_threshold:
                continue

            label = (
                self.categories[label_idx]
                if 0 <= label_idx < len(self.categories)
                else f"class_{label_idx}"
            )

            detections.append(Detection(label=label, score=float(score), box=box))
            counts[label] = counts.get(label, 0) + 1

        people_count = counts.get("person", 0)
        glasses_count = counts.get("cup", 0) + counts.get("wine glass", 0)
        bottles_count = counts.get("bottle", 0)

        estimated_background = self._infer_background(counts, caption)

        return SceneAnalysis(
            detections=detections,
            object_counts=counts,
            people_count=people_count,
            glasses_count=glasses_count,
            bottles_count=bottles_count,
            estimated_background=estimated_background,
        )

    def draw_detections(self, image: Image.Image, analysis: SceneAnalysis) -> Image.Image:
        out = image.convert("RGB").copy()
        draw = ImageDraw.Draw(out)

        for det in analysis.detections:
            x1, y1, x2, y2 = det.box
            draw.rectangle([x1, y1, x2, y2], outline=(255, 200, 0), width=3)
            label = f"{det.label} {det.score:.2f}"
            draw.text((x1 + 4, y1 + 4), label, fill=(255, 220, 80))

        return out

    @staticmethod
    def _infer_background(counts: Dict[str, int], caption: Optional[str]) -> str:
        text = (caption or "").lower()

        indoor_hints = {
            "cup",
            "wine glass",
            "bottle",
            "chair",
            "couch",
            "dining table",
            "tv",
            "cell phone",
        }
        outdoor_hints = {
            "car",
            "bus",
            "truck",
            "motorcycle",
            "bicycle",
            "bench",
            "traffic light",
        }

        indoor_score = sum(counts.get(k, 0) for k in indoor_hints)
        outdoor_score = sum(counts.get(k, 0) for k in outdoor_hints)

        if any(k in text for k in ["party", "club", "hall", "indoor", "restaurant", "room"]):
            indoor_score += 2
        if any(k in text for k in ["street", "road", "outdoor", "park", "beach"]):
            outdoor_score += 2

        if indoor_score > outdoor_score:
            if counts.get("person", 0) >= 3 and (
                counts.get("cup", 0) + counts.get("wine glass", 0)
            ) >= 2:
                return "Likely indoor party or social gathering"
            return "Likely indoor environment"

        if outdoor_score > indoor_score:
            return "Likely outdoor environment"

        if counts.get("person", 0) >= 3 and (
            counts.get("cup", 0) + counts.get("wine glass", 0)
        ) >= 1:
            return "Likely social gathering"

        return "Background unclear (need more context)"
