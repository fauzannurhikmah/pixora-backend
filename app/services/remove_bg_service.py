def remove_background(img_bytes: bytes) -> bytes:
    from rembg import remove  # lazy import – slow startup
    return remove(img_bytes)
