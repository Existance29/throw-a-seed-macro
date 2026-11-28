'''
An OCR engine using mac's built-in ocr
Requirements:
MacOS 10.15+
'''

import ocrmac
import math
from PIL import Image

def read_image(img: Image.Image):
    '''
    Reads the text in the image
    Accepts pillow image
    Returns a list of texts and their bounding box, eg [([x1,y1,x2,y2], text)]
    '''
    result = ocrmac.text_from_image(img,language_preference=['en-US']).recognize(px=True)
    out = [(box, text) for text, conf, box in result]
    return out
