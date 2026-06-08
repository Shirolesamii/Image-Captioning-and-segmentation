from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

import numpy as np
import torch
from PIL import Image
from torchvision import models, transforms


@dataclass
class SegmentationResult:
    mask: np.ndarray
    class_id: int
    class_name: str


VOC_CLASSES: List[str] = [
    "background",
    "aeroplane",
    "bicycle",
    "bird",
    "boat",
    "bottle",
    "bus",
    "car",
    "cat",
    "chair",
    "cow",
    "diningtable",
    "dog",
    "horse",
    "motorbike",
    "person",
    "potted plant",
    "sheep",
    "sofa",
    "train",
    "tv/monitor",
]


class Segmenter:
    """Semantic segmenter using pretrained DeepLabV3."""

    def __init__(self) -> None:
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = models.segmentation.deeplabv3_resnet50(
            weights=models.segmentation.DeepLabV3_ResNet50_Weights.DEFAULT
        )
        self.model.eval().to(self.device)

        self.transform = transforms.Compose(
            [
                transforms.Resize((520, 520)),
                transforms.ToTensor(),
                transforms.Normalize(
                    mean=[0.485, 0.456, 0.406],
                    std=[0.229, 0.224, 0.225],
                ),
            ]
        )

    def predict(self, image: Image.Image) -> SegmentationResult:
        x = self.transform(image).unsqueeze(0).to(self.device)

        with torch.no_grad():
            logits = self.model(x)["out"][0]

        pred = logits.argmax(0).cpu().numpy().astype(np.uint8)

        classes, counts = np.unique(pred, return_counts=True)
        valid = [(c, n) for c, n in zip(classes, counts) if c != 0]

        if valid:
            class_id = int(max(valid, key=lambda item: item[1])[0])
        else:
            class_id = 0

        class_name = VOC_CLASSES[class_id] if class_id < len(VOC_CLASSES) else f"class_{class_id}"
        mask = (pred == class_id).astype(np.uint8)

        return SegmentationResult(mask=mask, class_id=class_id, class_name=class_name)

    @staticmethod
    def mask_to_overlay(
        image: Image.Image,
        mask: np.ndarray,
        color: Tuple[int, int, int] = (0, 255, 0),
        alpha: float = 0.5,
    ) -> Image.Image:
        base = np.array(image.convert("RGB"), dtype=np.uint8)
        h, w = base.shape[:2]

        if mask.ndim == 3:
            mask = mask[..., 0]

        if mask.shape != (h, w):
            mask_img = Image.fromarray((mask > 0).astype(np.uint8) * 255)
            mask_img = mask_img.resize((w, h), resample=Image.Resampling.NEAREST)
            mask = np.array(mask_img, dtype=np.uint8)

        overlay = base.copy()
        overlay[mask > 0] = color

        blended = (base * (1 - alpha) + overlay * alpha).astype(np.uint8)
        return Image.fromarray(blended)
