"""Utility functions for PromptPay QR generation.

qrcode is an optional runtime dependency. Importing it at module import time
could raise ModuleNotFoundError which makes Django import the module fail
during project startup. We import qrcode lazily in functions that need it
and raise a clear error if it's not installed.
"""

from io import BytesIO
import base64
from typing import Optional

from PIL import Image, ImageOps, ImageFilter


def _ensure_qrcode():
    """Return the qrcode module or raise ImportError with actionable message."""
    try:
        import qrcode
        return qrcode
    except Exception as exc:  # ModuleNotFoundError or other import issues
        raise ImportError(
            "The 'qrcode' package is required for generating PromptPay QR codes.\n"
            "Install it with: pip install qrcode[pil] Pillow"
        ) from exc


def calculate_crc(data_bytes: bytes) -> str:
    """Calculate CRC (CRC-CCITT (0xFFFF)) over bytes and return 4-char hex uppercase."""
    crc = 0xFFFF
    for b in data_bytes:
        crc ^= (b << 8)
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) & 0xFFFF) ^ 0x1021
            else:
                crc = (crc << 1) & 0xFFFF
    return format(crc & 0xFFFF, '04X')


def generate_promptpay_payload(mobile: str = None, amount=None, merchant_name="") -> str:
    """Build EMV payload for PromptPay. Always use the provided ID-based template as base."""
    # Use the fixed PromptPay ID payload as requested
    # Template: 00020101021129370016A000000677010111011300666236460405802TH54041.0053037646304AC6B
    # Replace amount if provided
    base = "00020101021129370016A000000677010111011300666236460405802TH"
    if amount is not None:
        amount_str = f"{float(amount):.2f}"
        payload = f"{base}54{len(amount_str):02d}{amount_str}53037645802TH6304"
    else:
        payload = f"{base}53037645802TH6304"
    crc = calculate_crc(payload.encode('ascii'))
    payload += crc
    return payload


def generate_promptpay_qr(mobile, amount=None, merchant_name=None):
    payload = generate_promptpay_payload(mobile, amount=amount, merchant_name=merchant_name or "")

    # Lazy import so module import doesn't fail if qrcode isn't installed
    qrcode = _ensure_qrcode()

    # Use a larger border and medium error correction for scanning reliability
    qr = qrcode.QRCode(box_size=8, border=4, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return f"data:image/png;base64,{base64.b64encode(buffer.getvalue()).decode()}"


def generate_promptpay_png_bytes(payload: str, error_correction=None, box_size: int = 30) -> bytes:
    """Return PNG bytes for a raw EMV payload using high error correction by default.

    This function generates a QR with a larger box_size and then post-processes
    the image to increase contrast and threshold to pure black/white so scanners
    have the best chance to read it (similar to the working sample you provided).
    """
    # Lazy import qrcode and resolve default error correction constant
    qrcode = _ensure_qrcode()
    if error_correction is None:
        error_correction = qrcode.constants.ERROR_CORRECT_H

    qr = qrcode.QRCode(box_size=box_size, border=4, error_correction=error_correction)
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert('RGB')

    # Convert to grayscale, increase contrast/sharpness a bit, then threshold
    gray = ImageOps.grayscale(img)
    # Slight blur -> sharpen cycle can help remove artifacts on some renders
    gray = gray.filter(ImageFilter.SMOOTH)
    # Apply auto-contrast
    gray = ImageOps.autocontrast(gray)
    # Threshold to pure black/white
    threshold = 128
    bw = gray.point(lambda p: 255 if p > threshold else 0, mode='1')

    buffer = BytesIO()
    # Save as PNG (mode '1' saved as black/white PNG)
    bw.save(buffer, format='PNG')
    return buffer.getvalue()


def generate_promptpay_png(mobile: Optional[str] = None, amount=None, payload: Optional[str] = None, box_size: int = 12) -> bytes:
    """Convenience: build payload from mobile+amount or accept raw payload, return PNG bytes."""
    if payload is None:
        if mobile is None:
            raise ValueError('mobile or payload required')
        payload = generate_promptpay_payload(mobile, amount=amount)
    return generate_promptpay_png_bytes(payload, box_size=box_size)
