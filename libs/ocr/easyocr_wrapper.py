'''
An OCR engine using easyocr
Requirements:

'''

import easyocr
import numpy as np
from PIL import Image
reader = easyocr.Reader(['en'], gpu=False) 

def read_image(img: Image.Image):
    '''
    Reads the text in the image
    Accepts pillow image
    Returns a list of texts and their bounding box, eg [([x1,y1,x2,y2], text)]
    '''
    img = np.asarray(img)
    result = reader.readtext(img)
    out = [(box, text) for box, text, conf in result]
    return out
