import mss
import mss.tools
import numpy as np
from PIL import Image
import cv2
import os
from typing import Optional, Tuple, Union
import mss.screenshot

def screenshot(
    bounding_box: Optional[Tuple[int, int, int, int]] = None,
    output_format: str = 'mss'
) -> Union[mss.screenshot.ScreenShot, Image.Image, np.ndarray]:
    """
    Take a screenshot of the current screen and return it in the specified format.

    Args:
        bounding_box (tuple[int, int, int, int], optional): 
            Coordinates (x1, y1, x2, y2) defining the area to capture. 
            Defaults to None, which captures the full primary monitor.
        output_format (str): 
            Format of the returned image. Must be one of "mss", "pil", "cv2_alpha", or "cv2_noalpha". Defaults to "mss".

    Returns:
        mss.screenshot.ScreenShot | PIL.Image.Image | np.ndarray
            Screenshot in the requested format.
    """
    with mss.mss() as sct:
        if bounding_box:
            x1, y1, x2, y2 = bounding_box
            monitor = {"left": x1, "top": y1, "width": x2 - x1, "height": y2 - y1}
        else:
            monitor = sct.monitors[1]  # full primary monitor
        sct_img = sct.grab(monitor)

        fmt = output_format.lower()
        if fmt == "mss":
            return sct_img
        elif fmt == "pil":
            return Image.frombytes("RGBA", sct_img.size, sct_img.bgra, "raw", "BGRA")
        elif fmt == "cv2_alpha":
            return np.array(sct_img) #in BGRA
        elif fmt == "cv2_noalpha":
            return np.array(sct_img)[:, :, :3] #in BGR
        else:
            raise ValueError(
                'output_format must be "mss", "pil", "cv2_alpha", or "cv2_noalpha"'
            )


def save_image(
    img: Union[mss.screenshot.ScreenShot, Image.Image, np.ndarray],
    img_format: str,
    output_path: str
) -> None:
    """
    Save an image returned by screenshot() to disk.

    Args:
        img (mss.screenshot.ScreenShot | PIL.Image.Image | np.ndarray): 
            Image to save.
        img_format (str): 
            Format of the image. Must be one of "mss", "pil", "cv2_alpha", or "cv2_noalpha".
        output_path (str): 
            Full path (including filename and extension) to save the image.

    Returns:
        None
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    fmt = img_format.lower()
    if fmt == "mss":
        mss.tools.to_png(img.rgb, img.size, output=output_path)
    elif fmt == "pil":
        img.save(output_path)
    elif fmt in ("cv2_alpha", "cv2_noalpha"):
        cv2.imwrite(output_path, img)
    else:
        raise ValueError(
            'img_format must be "mss", "pil", "cv2_alpha", or "cv2_noalpha"'
        )