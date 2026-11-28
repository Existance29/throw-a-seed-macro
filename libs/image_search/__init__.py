import imagehash
from PIL import Image
from typing import Optional, Tuple, List, Union
import cv2
from importlib import import_module
import numpy as np
import numpy
import time

bitmap_matcher = import_module(".bitmap_matcher_loader", package=__name__)

class TemplateTooLargeError(Exception):
    def __init__(self, template_size, image_size):
        self.template_size = template_size
        self.image_size = image_size
        super().__init__(f"Template size {template_size} is larger than image size {image_size}")

def similar_hash(hash1: imagehash.ImageHash, hash2: imagehash.ImageHash, threshold: int) -> bool:
    """
    Compare two image hashes and determine if they are similar.

    Args:
        hash1 (imagehash.ImageHash): First image hash.
        hash2 (imagehash.ImageHash): Second image hash.
        threshold (int): Maximum allowed Hamming distance for similarity.

    Returns:
        bool: True if the hash difference is less than the threshold, otherwise False.
    """
    return hash1 - hash2 < threshold


def pil_to_avghash(img: Image.Image) -> imagehash.ImageHash:
    """
    Convert a PIL Image to an average hash (aHash).

    Args:
        img (PIL.Image.Image): Input image.

    Returns:
        imagehash.ImageHash: The computed average hash.
    """
    return imagehash.average_hash(img)

def template_match(smallImg, bigImg):
    """
    Find the best match location of a template image within a larger image.

    Args:
        smallImg (np.ndarray): Template image to search for (OpenCV/numpy array).
        bigImg (np.ndarray): Image to search within (OpenCV/numpy array).

    Returns:
        tuple: A tuple of (min_val, max_val, min_loc, max_loc) where:
            - min_val (float): Minimum correlation value.
            - max_val (float): Maximum correlation value (1.0 = perfect match).
            - min_loc (tuple[int, int]): (x, y) location of the minimum value.
            - max_loc (tuple[int, int]): (x, y) location of the best match.

    Raises:
        TemplateTooLargeError: If the template is larger than the image in either dimension.
    """
    if smallImg.shape[0] > bigImg.shape[0] or smallImg.shape[1] > bigImg.shape[1]:
        raise TemplateTooLargeError(
            template_size=(smallImg.shape[1], smallImg.shape[0]),
            image_size=(bigImg.shape[1], bigImg.shape[0])
        )
    res = cv2.matchTemplate(bigImg, smallImg, cv2.TM_CCOEFF_NORMED)
    return cv2.minMaxLoc(res)

# =========================
# Bitmap matcher helpers
# =========================


def find_bitmap(
    main_img: Image.Image,
    sub_img: Image.Image,
    x: int = 0,
    y: int = 0,
    w: Optional[int] = None,
    h: Optional[int] = None,
    variance: int = 0,
) -> Optional[Tuple[int, int]]:
    """
    Find the first occurrence of a sub-image within a main image using Cython.

    Args:
        main_img (PIL.Image.Image): Image to search within.
        sub_img (PIL.Image.Image): Image to search for.
        x (int, optional): X coordinate of the search area. Defaults to 0.
        y (int, optional): Y coordinate of the search area. Defaults to 0.
        w (int, optional): Width of the search area. Defaults to None (full width).
        h (int, optional): Height of the search area. Defaults to None (full height).
        variance (int, optional): Allowed per-channel color variance (0–255). Defaults to 0.

    Returns:
        tuple[int, int] | None: Coordinates (x, y) of the match, or None if not found.
        
    """
    return bitmap_matcher.find_bitmap_cython(
        main_img,
        sub_img,
        x=x,
        y=y,
        w=w,
        h=h,
        variance=variance,
    )


def find_all_bitmaps(
    main_img: Image.Image,
    sub_img: Image.Image,
    x: int = 0,
    y: int = 0,
    w: Optional[int] = None,
    h: Optional[int] = None,
    variance: int = 0,
    max_matches: int = -1,
) -> List[Tuple[int, int]]:
    """
    Find all occurrences of a sub-image within a main image.

    Args:
        main_img (PIL.Image.Image): Image to search within.
        sub_img (PIL.Image.Image): Image to search for.
        x (int, optional): X coordinate of the search area. Defaults to 0.
        y (int, optional): Y coordinate of the search area. Defaults to 0.
        w (int, optional): Width of the search area. Defaults to None (full width).
        h (int, optional): Height of the search area. Defaults to None (full height).
        variance (int, optional): Allowed per-channel color variance (0–255). Defaults to 0.
        max_matches (int, optional): Maximum number of matches to return (-1 for unlimited). Defaults to -1.

    Returns:
        list[tuple[int, int]]: List of (x, y) coordinates where matches were found.
    """
    return bitmap_matcher.find_all_bitmap_cython(
        main_img,
        sub_img,
        x=x,
        y=y,
        w=w,
        h=h,
        variance=variance,
        max_matches=max_matches,
    )


def base64_to_bitmap(base64_str: str) -> Optional[Image.Image]:
    """
    Convert a base64-encoded string into an RGBA bitmap image.

    Args:
        base64_str (str): Base64-encoded image data.

    Returns:
        PIL.Image.Image | None: RGBA image if successful, otherwise None.
    """
    return bitmap_matcher.create_bitmap_from_base64(base64_str)


def find_color_object_HSL(img: numpy.ndarray, 
                          hslRange: Optional[List[Tuple[int, int, int]]], 
                          kernel: numpy.ndarray = None, 
                          mode: str = "point", 
                          best: int = 1, 
                          draw: bool = False) -> Optional[Tuple]:
    """
    Find objects of a specific color in the HSL range.

    Args:
        img (numpy.ndarray): Input image in BGR format.
        hslRange (list): HSL range [(H_min, S_min, L_min), (H_max, S_max, L_max)].
        kernel (numpy.ndarray): Kernel for erosion (optional).
        mode (str): "point" to return center of bounding box, "box" to return bounding boxes.
        best (int): Number of top contours to return (default 1).
        draw (bool): Whether to draw bounding boxes on the image and save it.

    Returns:
        tuple or list: Coordinates of the center or bounding boxes.
    """
    hLow, sLow, lLow = hslRange[0][0] / 2, hslRange[0][1] / 100 * 255, hslRange[0][2] / 100 * 255
    hHigh, sHigh, lHigh = hslRange[1][0] / 2, hslRange[1][1] / 100 * 255, hslRange[1][2] / 100 * 255

    binary_mask = cv2.inRange(
        cv2.cvtColor(img, cv2.COLOR_BGR2HLS),
        np.array([hLow, lLow, sLow], dtype=np.uint8),
        np.array([hHigh, lHigh, sHigh], dtype=np.uint8)
    )

    if kernel is not None:
        binary_mask = cv2.erode(binary_mask, kernel, iterations=1)

    contours, _ = cv2.findContours(binary_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if not contours:
        return None
    
    if best > 1:
        contours = sorted(contours, key=cv2.contourArea, reverse=True)[:best]

    results = []
    for contour in (contours if best > 1 else [max(contours, key=cv2.contourArea)]):
        x, y, w, h = cv2.boundingRect(contour)
        results.append((x + w // 2, y + h // 2) if mode == "point" else (x, y, w, h))
        if draw:
            cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)

    if draw:
        cv2.imwrite(f"{time.time()}.png", img)
        cv2.imshow("Result", img)
        cv2.waitKey(0)

    return results if best > 1 else results[0]