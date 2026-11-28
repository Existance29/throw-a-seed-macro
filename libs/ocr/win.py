'''
An OCR engine using windows's built-in ocr
Requirements:
Windows 10+
'''

import winocr
import math
from PIL import Image

def read_image(img: Image.Image):
    '''
    Reads the text in the image
    Accepts pillow image
    Returns a list of texts and their bounding box, eg [([x1,y1,x2,y2], text)]
    '''
    result = winocr.recognize_pil_sync(img, 'en')["lines"]
    out = []
    for res in result:
        #since the bounding box is broken down in a per-word-basis, merge the bounding boxes of each word together
        #merging algorithm:
        #get minimum x1 and y1 (starting points)
        #get maximum x2 and y2
        x = math.inf
        y = math.inf
        x2 = 0
        y2 = 0
        for word in res["words"]:
            bbox = word["bounding_rect"]
            if x > bbox["x"]:
                x = bbox["x"]
            if y > bbox["y"]:
                y = bbox["y"]
            
            bbox_x2 = bbox["x"] + bbox["width"]
            if x2 < bbox_x2:
                x2 = bbox_x2
            bbox_y2 = bbox["y"] + bbox["height"]
            if y2 < bbox_y2:
                y2 = bbox_y2
            
        out.append(([x,y,x2,y2], res["text"]))
    return out