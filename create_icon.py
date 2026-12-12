"""Make icon.ico from a PNG image.

Usage:
    python create_icon.py input.png [output.ico]
"""

import sys

from PIL import Image

input_path = sys.argv[1] if len(sys.argv) > 1 else "icon.png"
output_path = sys.argv[2] if len(sys.argv) > 2 else "icon.ico"

img = Image.open(input_path).convert("RGBA")
print(f"Source image: {img.size}")

img = img.resize((256, 256), Image.LANCZOS)
img.save(output_path, format="ICO",
         sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])

print(f"Saved: {output_path}")
print(f"Size: {img.size}")
