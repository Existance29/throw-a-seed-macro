import cv2
import numpy as np

img = cv2.imread("image.png")
hls = cv2.cvtColor(img, cv2.COLOR_BGR2HLS)

def get_hls(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        h, l, s = hls[y, x]

        print(f"Position: ({x}, {y})")
        print(f"Hue: {h}")
        print(f"Lightness: {l}")
        print(f"Saturation: {s}")

cv2.imshow("Image", img)
cv2.setMouseCallback("Image", get_hls)

cv2.waitKey(0)
cv2.destroyAllWindows()