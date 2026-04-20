import cv2
import numpy as np
from PIL import Image

STRENGTH_MAP: dict[str, tuple[int, int, int, int]] = {
    "light": (3, 3, 7, 21),
    "medium": (7, 7, 7, 21),
    "strong": (10, 10, 7, 21),
}


def denoise_image(img: Image.Image, strength: str = "medium") -> Image.Image:
    img_rgb = img.convert("RGB")
    cv_img = cv2.cvtColor(np.array(img_rgb), cv2.COLOR_RGB2BGR)
    h, hColor, templateWindowSize, searchWindowSize = STRENGTH_MAP.get(
        strength, STRENGTH_MAP["medium"]
    )
    denoised = cv2.fastNlMeansDenoisingColored(
        cv_img, None, h, hColor, templateWindowSize, searchWindowSize
    )
    result_rgb = cv2.cvtColor(denoised, cv2.COLOR_BGR2RGB)
    return Image.fromarray(result_rgb)
