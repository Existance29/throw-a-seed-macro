"""
Window Package

Provides a cross-platform interface for managing app windows for macOS and Windows

Requirements:
    MacOS 10.15+ or Windows 10+
    Pillow
"""

import sys
from PIL import ImageDraw, ImageFont

if sys.platform == "darwin":
    from .mac import *
elif sys.platform == "win32":
    from .win import *