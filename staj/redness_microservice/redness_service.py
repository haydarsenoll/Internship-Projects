import os

import cv2
import numpy as np
from ultralytics import YOLO

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

_model = None


def get_model():
    global _model
    if _model is None:
        model_path = os.environ.get('MODEL_PATH', 'best_redness.pt')
        _model = YOLO(model_path)
    return _model


def detect_redness(img: np.ndarray):
    """
    Kızarıklık tespiti yapar.
    Tespit yoksa ValueError fırlatmaz, (original_img, "none", 100.0) döndürür.
    """
    model = get_model()

    confidence = float(os.environ.get('CONFIDENCE_THRESHOLD', 0.25))
    results = model.predict(img, conf=confidence, retina_masks=True)

    # Tespit yok → sağlıklı cilt
    if results[0].masks is None or results[0].boxes.data.shape[0] == 0:
        return img, "none", 100.0

    masks = results[0].masks.data.cpu().numpy()
    final_mask = np.any(masks > 0.5, axis=0).astype(np.uint8)

    processed_image = results[0].orig_img.copy()
    h, w = processed_image.shape[:2]

    total_red_area  = int(np.sum(final_mask))
    image_area      = h * w
    redness_ratio   = total_red_area / image_area
    health_percentage = max(0.0, (1.0 - redness_ratio)) * 100.0

    # Classify
    if redness_ratio < 0.02:
        redness_level = "mild"
    elif redness_ratio < 0.05:
        redness_level = "moderate"
    else:
        redness_level = "severe"

    # Build overlay
    mask_visual  = (final_mask * 255).astype(np.uint8)
    mask_visual  = cv2.GaussianBlur(mask_visual, (15, 15), 0)
    colored_mask = np.zeros_like(processed_image)
    colored_mask[:, :] = [0, 0, 150]
    mask_3ch     = cv2.merge([mask_visual, mask_visual, mask_visual])
    mask_applied = cv2.bitwise_and(colored_mask, mask_3ch)
    final_image  = cv2.addWeighted(processed_image, 0.75, mask_applied, 0.30, 0)

    return final_image, redness_level, round(health_percentage, 2)