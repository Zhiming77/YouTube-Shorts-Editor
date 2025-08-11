from moviepy.editor import TextClip
import moviepy.config as mpy_config

# Set your ImageMagick binary path if needed:
mpy_config.change_settings({"IMAGEMAGICK_BINARY": r"C:\\Program Files\\ImageMagick-7.1.1-Q16-HDRI\\magick.exe"})

# Adjust this path to where you placed Montserrat-Bold.ttf
# Use the font name as registered in ImageMagick's type.xml (e.g., 'Montserrat-Black')
# Use the font name as registered in ImageMagick's type.xml (e.g., 'Montserrat-Bold')
FONT_PATH = "Roboto SemiCondensed ExtraBold"  # Update this if you used a different name in type.xml
# FONT_PATH = r"C:/Windows/Fonts/RobotoSlab-SemiCondensedExtraBold.ttf"  # Use the file path as a fallback (rarely works on Windows)

clip = TextClip(
    "Test Roboto SemiCondensed ExtraBold",  # Test string matches font for clarity
    fontsize=80,
    color="black",
    font=FONT_PATH,  # Use the actual path
    method='caption',
    size=(900, None),
    align='center'
)
clip.save_frame("font_test.png", t=0)
print("Saved font_test.png. Please open it to verify font appearance.")
