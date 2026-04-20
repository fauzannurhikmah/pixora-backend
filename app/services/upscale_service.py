from PIL import Image


def upscale_image(img: Image.Image, scale: str) -> Image.Image:
    factor = 4 if scale == "4x" else 2
    new_w = img.width * factor
    new_h = img.height * factor
    return img.resize((new_w, new_h), Image.Resampling.LANCZOS)
