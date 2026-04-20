from PIL import Image


def resize_crop_image(
    img: Image.Image,
    width: int,
    height: int,
    maintain_aspect: bool = False,
) -> Image.Image:
    if maintain_aspect:
        img.thumbnail((width, height), Image.Resampling.LANCZOS)
        return img

    # Resize then center-crop to exact dimensions
    img_ratio = img.width / img.height
    target_ratio = width / height
    if img_ratio > target_ratio:
        new_h = height
        new_w = int(img.width * height / img.height)
    else:
        new_w = width
        new_h = int(img.height * width / img.width)
    img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    left = (new_w - width) // 2
    top = (new_h - height) // 2
    return img.crop((left, top, left + width, top + height))
