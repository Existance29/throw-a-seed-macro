import sys
import os
if sys.platform == "win32":
    import pydirectinput as pag
    pag.PAUSE = 0.1
else:
    import pyautogui as pag
import time


def pagPress(k):
    '''
    Call the press function of the pag library
    '''
    pag.press(k)

def keyDown(k, pause = True):
    #for some reason, the function key is sometimes held down, causing it to open the dock or enable dictation
    if sys.platform == "darwin":
        keyboard.keyUp('fn', False)
    pag.keyDown(k, _pause = pause)

def keyUp(k, pause = True):
    pag.keyUp(k, _pause = pause)

def press(self,key, delay = 0.02):
    keyDown(key, False)
    time.sleep(delay)
    keyUp(key, False)

def write(text, interval = 0.1):
    '''
    Type the provided string
    '''
    pag.typewrite(text, interval)

def slowPress(k):
    pag.keyDown(k)
    time.sleep(0.08)
    pag.keyUp(k)

def releaseMovement():
    '''
    release all movement keys (wasd, space)
    '''
    keys = ["w","a","s","d","space"]
    for k in keys:
        keyUp(k, False)