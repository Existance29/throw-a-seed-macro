import imagehash
from PIL import Image
from . import bitmap_matcher_module_loader as bitmap_matcher
from typing import Optional, Tuple, List, Union
import cv2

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