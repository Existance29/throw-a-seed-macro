import sys
import os
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(PROJECT_ROOT)
from libs import image_search, mouse, screenshot, window
import time
from PIL import Image
import cv2

pixel_density = 2

# roblox_window_pid = window.get_pid_by_app_name("Roblox")
# roblox_window = window.WindowManager(roblox_window_pid)
# roblox_window.bring_to_front()
# try:
#     roblox_window.fullscreen()
# except: pass
# time.sleep(1)

def train():
    screen = screenshot.screenshot(output_format="cv2_noalpha")
    #screen = cv2.cvtColor(screen, cv2.COLOR_RGB2BGR)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT,(12,12))
    res = image_search.find_color_object_HSL(screen, [(266, 63, 60), (270, 89, 72)], kernel, draw=False)
    if res:
        mouse.moveTo(*[x/pixel_density for x in res])
        time.sleep(0.2)
        mouse.click()
        time.sleep(0.6)

def throw():
    screen = screenshot.screenshot(output_format="pil")
    image = Image.open("./images/again_btn.png").convert("RGBA")
    res = image_search.find_bitmap(screen, image, variance=100)
    if res:
        mouse.moveTo(*[x/pixel_density for x in res])
        time.sleep(0.1)
        mouse.click()
        #throw
        time.sleep(0.65)
        mouse.click()

while True:
    train()
    throw()