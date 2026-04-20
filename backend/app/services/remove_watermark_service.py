import cv2
import numpy as np
from PIL import Image


def remove_watermark(img: Image.Image) -> Image.Image:
    img_rgb = img.convert("RGB")
    cv_img = cv2.cvtColor(np.array(img_rgb), cv2.COLOR_RGB2BGR)

    gray = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
    # Simple threshold-based mask for bright watermarks
    _, mask = cv2.threshold(gray, 245, 255, cv2.THRESH_BINARY)
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.dilate(mask, kernel, iterations=2)

    result = cv2.inpaint(cv_img, mask, 3, cv2.INPAINT_TELEA)
    result_rgb = cv2.cvtColor(result, cv2.COLOR_BGR2RGB)
    return Image.fromarray(result_rgb)
