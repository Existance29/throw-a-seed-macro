"""
OCR Package

Provides a cross-platform OCR interface using macOS and Windows built-in OCR engines.

Requirements:
    MacOS 10.15+ or Windows 10+
    Pillow

Limitations:
    - Currently, language is defaulted to English.
    - Specifying language is not supported in the functions, since Windows and macOS use different conventions.
"""

import sys
from PIL import ImageDraw, ImageFont

try:
    from .easyocr_wrapper import read_image
except ModuleNotFoundError:
    if sys.platform == "darwin":
        from .mac import read_image  
    elif sys.platform == "win32":
        from .win import read_image


def annotate_image(img, ocr_result):
    """
    Annotates an image by drawing bounding boxes around detected text and labeling them.

    Args:
        img (PIL.Image.Image): Image to annotate.
        ocr_result (list[tuple[tuple[int,int,int,int], str]]): OCR output from read_image.

    Returns:
        PIL.Image.Image: Annotated image.
    """
    annotated_img = img.copy()
    draw = ImageDraw.Draw(annotated_img)
    font = ImageFont.load_default()

    for box, text in ocr_result:
        draw.rectangle(box, outline="red", width=2)
        draw.text((box[0], box[1] - 18), text, fill="red", font=font)
    return annotated_img


def get_text(ocr_result):
    """
    Extracts text strings from OCR results.

    Args:
        ocr_result (list[tuple[tuple[int,int,int,int], str]]): OCR output from read_image.

    Returns:
        list[str]: List of detected text strings.
    """
    return [x[1] for x in ocr_result]