from moviepy.editor import TextClip, CompositeVideoClip, ColorClip

# Set your ImageMagick binary path if needed:
import moviepy.config as mpy_config
mpy_config.change_settings({"IMAGEMAGICK_BINARY": r"C:\\Program Files\\ImageMagick-7.1.1-Q16-HDRI\\magick.exe"})

# Create a white background video (3s, 720x1280)
bg = ColorClip(size=(720, 1280), color=(255, 255, 255), duration=3)

# --- Render text with Pillow (PIL) for thick outline ---
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from moviepy.editor import ImageClip

# Settings
text = "Test Subtitle"
fontsize = 80
font_path = r"C:/Users/Conga/AppData/Local/Microsoft/Windows/Fonts/Roboto_SemiCondensed-ExtraBold.ttf"  # Actual filename as provided by user
img_size = (600, 200)  # width, height
outline_width = 8

# Debug: List all TTF files in the font directory
import os
font_dir = os.path.dirname(font_path)
print("Available TTF fonts in directory:", [f for f in os.listdir(font_dir) if f.lower().endswith('.ttf')])

# Create transparent image
img = Image.new("RGBA", img_size, (0, 0, 0, 0))
draw = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype(font_path, fontsize)
except OSError as e:
    print(f"Failed to load font: {font_path}")
    raise

# Center text using textbbox for compatibility with modern Pillow
bbox = draw.textbbox((0, 0), text, font=font)
w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
x = (img_size[0] - w) // 2
y = (img_size[1] - h) // 2

# Draw white outline
for dx in range(-outline_width, outline_width + 1):
    for dy in range(-outline_width, outline_width + 1):
        if dx**2 + dy**2 <= outline_width**2:
            draw.text((x + dx, y + dy), text, font=font, fill="white")
# Draw black text
draw.text((x, y), text, font=font, fill="black")

# Save PNG (optional, for debugging)
img.save("subtitle_pillow.png")

# Convert to MoviePy ImageClip
txt_clip = ImageClip(np.array(img)).set_duration(3)
txt_clip = txt_clip.set_position(("center", "center"))

# Compose and export
final = CompositeVideoClip([bg, txt_clip])
final.write_videofile("test_textclip.mp4", fps=24)
