import sys
from PySide6.QtWidgets import QApplication, QMainWindow, QLabel, QVBoxLayout, QWidget, QPushButton, QFileDialog, QFontComboBox, QSpinBox, QColorDialog, QMessageBox, QSlider, QHBoxLayout, QInputDialog
from PySide6.QtGui import QIcon, QColor
from PySide6.QtCore import Qt

class MainWindow(QMainWindow):
    def __init__(self):
        self.important_words = set()

        super().__init__()
        self.setWindowTitle("YouTube Shorts Creator")
        self.setMinimumSize(900, 600)
        self.setWindowIcon(QIcon())  # Optionally set your app icon here

        # Media Import UI
        from gui.media_import import MediaImportWidget
        from media.youtube_downloader import YouTubeDownloaderWidget
        layout = QVBoxLayout()
        self.media_import_widget = MediaImportWidget(self)
        layout.addWidget(self.media_import_widget)

        # Add button to import voiceover
        self.voiceover_btn = QPushButton("Import Voiceover Audio")
        self.voiceover_btn.clicked.connect(self.import_voiceover)
        layout.addWidget(self.voiceover_btn)

        # Add button to open YouTube downloader
        self.yt_downloader_btn = QPushButton("Download YouTube Video")
        self.yt_downloader_btn.clicked.connect(self.open_youtube_downloader)
        layout.addWidget(self.yt_downloader_btn)

        # Subtitle style controls (always visible)
        from gui.subtitle_speed_dialog import SubtitleSpeedDialog
        style_layout = QHBoxLayout()
        self.font_box = QFontComboBox()
        style_layout.addWidget(QLabel("Font:"))
        style_layout.addWidget(self.font_box)
        self.size_box = QSpinBox()
        self.size_box.setRange(10, 72)
        self.size_box.setValue(32)
        style_layout.addWidget(QLabel("Size:"))
        style_layout.addWidget(self.size_box)
        self.color_btn = QPushButton("Choose Color")
        self.color_btn.clicked.connect(self.choose_subtitle_color)
        style_layout.addWidget(self.color_btn)
        self.subtitle_speed_btn = QPushButton("Adjust Subtitle Speed")
        def adjust_subtitle_speed():
            initial = int(getattr(self, 'subtitle_speed', 1.0) * 100)
            dlg = SubtitleSpeedDialog(self, initial_value=initial)
            if dlg.exec():
                self.subtitle_speed = dlg.get_speed()
                QMessageBox.information(self, "Subtitle Speed Set", f"Subtitle speed set to {self.subtitle_speed:.2f}x. This will affect all future exports.")
        self.subtitle_speed_btn.clicked.connect(adjust_subtitle_speed)
        style_layout.addWidget(self.subtitle_speed_btn)
        self.important_words_btn = QPushButton("Select Important Words")
        def select_important_words():
            # Always clear previous important words before new selection
            self.important_words = set()
            import os
            temp_txt = os.path.splitext(getattr(self, 'voiceover_path', '') or 'voiceover')[0] + "_whisper_raw.txt"
            words = set()
            if os.path.exists(temp_txt):
                with open(temp_txt, 'r', encoding='utf-8') as f:
                    for line in f:
                        for w in line.strip().split():
                            words.add(w.strip('.,!?').lower())
            words = sorted(words)
            text, ok = QInputDialog.getMultiLineText(self, "Select Important Words", "Enter or select important words (one per line):", '\n'.join(words))
            if ok:
                self.important_words = set(w.strip().lower() for w in text.split('\n') if w.strip())
        self.important_words_btn.clicked.connect(select_important_words)
        style_layout.addWidget(self.important_words_btn)
        layout.addLayout(style_layout)
        self.gtts_speed_slider = QSlider(Qt.Horizontal)
        self.gtts_speed_slider.setMinimum(50)   # 0.5x
        self.gtts_speed_slider.setMaximum(200)  # 2.0x
        self.gtts_speed_slider.setValue(110)    # 1.10x default
        self.gtts_speed_slider.setTickInterval(1)
        self.gtts_speed_slider.setTickPosition(QSlider.TicksBelow)
        gtts_speed_layout = QHBoxLayout()
        gtts_speed_layout.addWidget(QLabel("Voiceover Speedup:"))
        gtts_speed_layout.addWidget(self.gtts_speed_slider)
        self.gtts_speed_label = QLabel("1.10x")
        gtts_speed_layout.addWidget(self.gtts_speed_label)
        layout.addLayout(gtts_speed_layout)
        self.gtts_speed_slider.valueChanged.connect(self.update_gtts_speed_label)

        # Add button to generate voiceover with gTTS
        self.gtts_btn = QPushButton("Create Voiceover from Text (gTTS)")
        self.gtts_btn.clicked.connect(self.generate_gtts_voiceover)
        layout.addWidget(self.gtts_btn)

        # Add button for Whisper ASR subtitle generation
        self.whisper_btn = QPushButton("Auto-Generate Subtitles from Voiceover (Whisper)")
        self.whisper_btn.clicked.connect(self.generate_subtitles_with_whisper)
        layout.addWidget(self.whisper_btn)

        # Add button for proofing Whisper subtitles
        self.proof_whisper_btn = QPushButton("Proof Whisper Subtitles")
        self.proof_whisper_btn.clicked.connect(self.proof_subtitles)
        layout.addWidget(self.proof_whisper_btn)

        # Add button to generate SRT from proofed text
        self.srt_from_proof_btn = QPushButton("Generate SRT from Proofed Text")
        self.srt_from_proof_btn.clicked.connect(self.generate_srt_from_proofed_text)
        layout.addWidget(self.srt_from_proof_btn)

        # Add export button to UI (initially disabled)
        self.export_btn = QPushButton("Export Final Video")
        self.export_btn.clicked.connect(self.export_video)
        self.export_btn.setEnabled(False)
        self.export_btn.setToolTip("Please generate or import both a voiceover and subtitles before exporting.")
        layout.addWidget(self.export_btn)

        # Add export duration slider (0-60s)
        slider_layout = QHBoxLayout()
        self.duration_slider = QSlider(Qt.Horizontal)
        self.duration_slider.setMinimum(0)
        self.duration_slider.setMaximum(60)
        self.duration_slider.setValue(60)
        self.duration_slider.setTickInterval(1)
        self.duration_slider.setTickPosition(QSlider.TicksBelow)
        slider_layout.addWidget(QLabel("Export Duration (seconds):"))
        slider_layout.addWidget(self.duration_slider)
        layout.addLayout(slider_layout)

        # Label to show selected duration
        self.duration_label = QLabel(f"Selected Duration: {self.duration_slider.value()}s")
        layout.addWidget(self.duration_label)
        self.duration_slider.valueChanged.connect(self.update_duration_label)

        # Add remove voiceover button
        self.remove_voiceover_btn = QPushButton("Remove Voiceover")
        self.remove_voiceover_btn.clicked.connect(self.remove_voiceover)
        layout.addWidget(self.remove_voiceover_btn)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

    def open_youtube_downloader(self):
        from media.youtube_downloader import YouTubeDownloaderWidget
        self.yt_downloader_window = YouTubeDownloaderWidget(self)
        self.yt_downloader_window.setWindowTitle("YouTube Video Downloader")
        self.yt_downloader_window.resize(500, 250)
        self.yt_downloader_window.show()

    def import_srt(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select SRT Subtitle File", "", "Subtitle Files (*.srt)")
        if file_path:
            self.srt_path = file_path
            self.check_export_ready()
            # Show subtitle style controls (font, size, color)
            self.show_subtitle_style_controls()

    def show_subtitle_style_controls(self):
        # Add button to select important words from proofed text
        from PySide6.QtWidgets import QInputDialog, QPushButton, QMessageBox
        from gui.subtitle_speed_dialog import SubtitleSpeedDialog

        def select_important_words():
            import os
            temp_txt = os.path.splitext(self.voiceover_path)[0] + "_whisper_raw.txt"
            words = set()
            if os.path.exists(temp_txt):
                with open(temp_txt, 'r', encoding='utf-8') as f:
                    for line in f:
                        for w in line.strip().split():
                            words.add(w.strip('.,!?').lower())
            words = sorted(words)
            text, ok = QInputDialog.getMultiLineText(self, "Select Important Words", "Enter or select important words (one per line):", '\n'.join(words))
            if ok:
                self.important_words = set(w.strip().lower() for w in text.split('\n') if w.strip())

        def adjust_subtitle_speed():
            initial = int(getattr(self, 'subtitle_speed', 1.0) * 100)
            dlg = SubtitleSpeedDialog(self, initial_value=initial)
            if dlg.exec():
                self.subtitle_speed = dlg.get_speed()
                QMessageBox.information(self, "Subtitle Speed Set", f"Subtitle speed set to {self.subtitle_speed:.2f}x. This will affect all future exports.")

        # Style controls
        style_layout = QHBoxLayout()
        self.font_box = QFontComboBox()
        style_layout.addWidget(QLabel("Font:"))
        style_layout.addWidget(self.font_box)
        self.size_box = QSpinBox()
        self.size_box.setRange(10, 72)
        self.size_box.setValue(32)
        style_layout.addWidget(QLabel("Size:"))
        style_layout.addWidget(self.size_box)
        self.color_btn = QPushButton("Choose Color")
        self.color_btn.clicked.connect(self.choose_subtitle_color)
        style_layout.addWidget(self.color_btn)
        self.subtitle_speed_btn = QPushButton("Adjust Subtitle Speed")
        self.subtitle_speed_btn.clicked.connect(adjust_subtitle_speed)
        style_layout.addWidget(self.subtitle_speed_btn)
        # Add important words button
        btn = QPushButton("Select Important Words")
        btn.clicked.connect(select_important_words)
        style_layout.addWidget(btn)
        # Add to main layout
        self.centralWidget().layout().addLayout(style_layout)

    def choose_subtitle_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.subtitle_color = color
        else:
            self.subtitle_color = None

    def import_voiceover(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Voiceover Audio", "", "Audio Files (*.mp3 *.wav *.ogg)")
        if file_path:
            self.voiceover_path = file_path
            if hasattr(self, 'gtts_btn'):
                self.gtts_btn.setEnabled(False)  # Disable create voiceover button if importing
            self.check_export_ready()

    def import_music(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Background Music", "", "Audio Files (*.mp3 *.wav *.ogg)")
        if file_path:
            self.music_path = file_path

    def launch_aegisub(self):
        # User must have imported a voiceover and a transcript file
        import subprocess, os
        if not hasattr(self, 'voiceover_path'):
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Missing Audio", "Please import a voiceover audio file first.")
            return
        transcript_path, _ = QFileDialog.getOpenFileName(self, "Select Transcript Text File", "", "Text Files (*.txt)")
        if not transcript_path:
            return
        # Optionally generate a dummy ASS file from transcript (Aegisub can open plain text, but ASS is better)
        # For now, just open Aegisub with audio and transcript
        try:
            subprocess.Popen(["aegisub", self.voiceover_path, transcript_path])
        except Exception as e:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Aegisub Launch Error", f"Could not launch Aegisub: {e}\nMake sure Aegisub is installed and in your PATH.")

    def export_video(self):
        # Explicitly set ImageMagick binary path for MoviePy
        import moviepy.config as mpy_config
        mpy_config.change_settings({"IMAGEMAGICK_BINARY": r"C:\\Program Files\\ImageMagick-7.1.1-Q16-HDRI\\magick.exe"})
        from moviepy.editor import VideoFileClip, AudioFileClip, CompositeAudioClip, TextClip, CompositeVideoClip
        import os

        # Use the video selected/imported via the MediaImportWidget
        video_path = getattr(self.media_import_widget, 'selected_video_path', None)
        if not video_path:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "No Video", "Please import a video file first.")
            return

        # Load video and remove original audio
        video = VideoFileClip(video_path).without_audio()

        # Shorten video to selected duration
        max_duration = self.duration_slider.value()
        print(f"[DEBUG] Selected export duration: {max_duration}s (slider value)")
        if max_duration <= 0:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Invalid Duration", "Export duration must be greater than 0 seconds.")
            return
        # Always trim to exactly max_duration, even if shorter
        if video.duration > max_duration:
            video = video.subclip(0, max_duration)
        elif video.duration < max_duration:
            # Optionally pad with freeze-frame or black (not implemented), or just warn
            pass
        # Explicitly set duration to avoid rounding issues
        video = video.set_duration(max_duration)

        # --- Crop to 9:16 aspect ratio (vertical) ---
        w, h = video.size
        target_ratio = 9 / 16
        target_height = h
        target_width = int(target_height * target_ratio)
        if w > target_width:
            x1 = (w - target_width) // 2
            x2 = x1 + target_width
            video = video.crop(x1=x1, y1=0, x2=x2, y2=h)
        elif w / h < target_ratio:
            # If video is too narrow, crop vertically
            target_width = w
            target_height = int(target_width / target_ratio)
            y1 = (h - target_height) // 2
            y2 = y1 + target_height
            video = video.crop(x1=0, y1=y1, x2=w, y2=y2)

        # Prepare audio tracks
        audio_clips = []
        if not hasattr(self, 'voiceover_path'):
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "No Voiceover", "Please generate or import a voiceover audio file first.")
            return
        audio_clips.append(AudioFileClip(self.voiceover_path))
        if hasattr(self, 'music_path'):
            audio_clips.append(AudioFileClip(self.music_path))

        # Compose final video
        clips = [video]
        # --- Pillow-based subtitle overlay ---
        subtitle_clips = []
        if hasattr(self, 'srt_path'):
            import numpy as np
            from PIL import Image, ImageDraw, ImageFont
            from moviepy.editor import ImageClip
            import re
            def parse_srt(srt_path):
                with open(srt_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                pattern = re.compile(r"(\d+)\n(\d{2}:\d{2}:\d{2},\d{3}) --> (\d{2}:\d{2}:\d{2},\d{3})\n(.+?)(?=\n\d+|\Z)", re.DOTALL)
                def to_seconds(ts):
                    h, m, s_ms = ts.split(":")
                    s, ms = s_ms.split(",")
                    return int(h)*3600 + int(m)*60 + int(s) + int(ms)/1000
                entries = []
                for match in pattern.finditer(content):
                    idx, start, end, text = match.groups()
                    entries.append({
                        'start': to_seconds(start),
                        'end': to_seconds(end),
                        'text': text.strip().replace('\n', ' ')
                    })
                return entries
            font_path = os.path.join(os.path.dirname(__file__), "fonts", "Roboto-Regular.ttf")
            aspect = video.h / video.w
            # Reduce font size for tall videos, and allow more lines
            base_size = 0.038 if aspect > 1.5 else 0.030
            fontsize = int(video.h * base_size)
            outline_width = max(2, fontsize // 16)
            img_width = int(video.w * 0.88)  # Slightly wider for long lines
            img_height = int(fontsize * 4.2)  # Allow for up to 3 lines plus extra padding
            opacity = 0.88

            def wrap_text(text, font, max_width, draw):
                # Wrap text to fit in max_width
                words = text.split()
                lines = []
                current = ''
                for word in words:
                    test = current + (' ' if current else '') + word
                    w = draw.textlength(test, font=font)
                    if w > max_width and current:
                        lines.append(current)
                        current = word
                    else:
                        current += (' ' if current else '') + word
                lines.append(current)
                return '\n'.join(lines)

            # make_subtitle_img function continues here
            # Font selection logic
            # Use Roboto_SemiCondensed-ExtraBold from Windows user font directory
            # --- Font selection logic (UI-aware) ---
            selected_font = self.font_box.currentText()
            fontsize = self.size_box.value() if hasattr(self, 'size_box') else 32
            font_path = None
            # Check for custom fonts
            custom_fonts = {
                'KOMIKAX': os.path.join(os.path.dirname(__file__), 'fonts', 'KOMIKAX.ttf'),
                'Roboto-Regular': os.path.join(os.path.dirname(__file__), 'fonts', 'Roboto-Regular.ttf'),
                'Roboto_SemiCondensed-ExtraBold': os.path.join(os.path.dirname(__file__), 'fonts', 'Roboto_SemiCondensed-ExtraBold.ttf'),
            }
            # Robust custom font match for KOMIKAX and similar names
            font_path = None
            selected_font_norm = selected_font.lower().replace(' ', '').replace('-', '').replace('_', '')
            komikax_aliases = ['komikax', 'komikaaxis', 'komikaaxisregular']
            is_komikax = any(alias in selected_font_norm for alias in komikax_aliases)
            if is_komikax:
                font_path = os.path.join(os.path.dirname(__file__), 'fonts', 'KOMIKAX.ttf')
                print(f"[DEBUG] Robust match: using KOMIKAX.ttf for selected font '{selected_font}'")
            else:
                # Try previous custom font logic for other fonts
                for name, path in custom_fonts.items():
                    name_key = name.lower().replace(' ', '').replace('-', '').replace('_', '')
                    base_key = os.path.basename(path).lower().replace(' ', '').replace('-', '').replace('_', '')
                    if name_key in selected_font_norm or selected_font_norm in name_key or selected_font_norm in base_key:
                        font_path = path
                        break
            # Try to load custom font if matched
            font = None
            font_source = None
            if font_path is not None:
                try:
                    font = ImageFont.truetype(font_path, fontsize)
                    print(f"[DEBUG] Using custom font: {font_path}")
                    font_source = font_path
                except Exception as e:
                    print(f"[WARNING] Could not load custom font at {font_path}: {e}")
                    font = None
            # If custom font fails or not matched, try system font
            if font is None:
                try:
                    font = ImageFont.truetype(selected_font, fontsize)
                    print(f"[DEBUG] Using system font: {selected_font}")
                    font_source = selected_font
                except Exception as e:
                    print(f"[WARNING] Could not load system font '{selected_font}': {e}")
                    # As a last resort, try to load KOMIKAX.ttf directly if KOMIKAX is selected
                    if 'komikax' in selected_font_lower:
                        fallback_komikax = os.path.join(os.path.dirname(__file__), 'fonts', 'KOMIKAX.ttf')
                        try:
                            font = ImageFont.truetype(fallback_komikax, fontsize)
                            print(f"[DEBUG] Fallback: loaded KOMIKAX.ttf directly: {fallback_komikax}")
                            font_source = fallback_komikax
                        except Exception as e2:
                            print(f"[ERROR] Could not load fallback KOMIKAX.ttf: {e2}")
                            font = ImageFont.load_default()
                            font_source = 'PIL default'
                    else:
                        font = ImageFont.load_default()
                        font_source = 'PIL default'
            # Debug: print actual font size and bbox
            print(f"[DEBUG] Requested font size: {fontsize}")
            try:
                ascent, descent = font.getmetrics()
                print(f"[DEBUG] Font metrics for '{font_source}': ascent={ascent}, descent={descent}")
            except Exception as e:
                print(f"[DEBUG] Could not get font metrics: {e}")
            try:
                bbox = font.getbbox('A')
                print(f"[DEBUG] Font bbox for 'A': {bbox}")
            except Exception as e:
                print(f"[DEBUG] Could not get bbox for 'A': {e}")
            # --- Direct test: try loading KOMIKAX.ttf regardless of UI selection ---
            try:
                komikax_path = os.path.join(os.path.dirname(__file__), 'fonts', 'KOMIKAX.ttf')
                test_font = ImageFont.truetype(komikax_path, fontsize)
                t_ascent, t_descent = test_font.getmetrics()
                t_bbox = test_font.getbbox('A')
                print(f"[DEBUG][KOMIKAX.ttf direct] Successfully loaded: {komikax_path}")
                print(f"[DEBUG][KOMIKAX.ttf direct] Font metrics: ascent={t_ascent}, descent={t_descent}")
                print(f"[DEBUG][KOMIKAX.ttf direct] Font bbox for 'A': {t_bbox}")
            except Exception as e:
                print(f"[ERROR][KOMIKAX.ttf direct] Could not load or measure KOMIKAX.ttf: {e}")
            # Dynamically adjust img_height based on lines to avoid clipping
            # (done later, after wrapping)

            # Color selection logic
            # Regular subtitle color: always white; outline: black; highlight: neon green or user-override
            normal_color = 'white'
            outline_color = 'black'
            highlight_color = (57, 255, 20)  # neon green

            MAX_LINES = 3
            # Get user subtitle position choice, default to 'Bottom (88%)' if not set
            position_choice = getattr(self, 'position_choice', 'Bottom (88%)')
            srt_entries = parse_srt(self.srt_path)
            important_words = getattr(self, 'important_words', set())
            subtitle_speed = getattr(self, 'subtitle_speed', 1.0)
            print(f"[DEBUG] Applying subtitle speed multiplier: {subtitle_speed}")
            for sub in srt_entries:
                # Apply subtitle speed multiplier to start/end times
                sub['start'] *= subtitle_speed
                sub['end'] *= subtitle_speed
                lines = sub['text'].split('\n')
                if len(lines) <= MAX_LINES:
                    # Prepare image
                    # Create a dummy image/draw context for text wrapping
                    dummy_img = Image.new('RGB', (img_width, 100))
                    dummy_draw = ImageDraw.Draw(dummy_img)
                    wrapped = wrap_text(sub['text'], font, img_width - 20, dummy_draw)
                    lines = wrapped.split('\n')
                    # Calculate total text block height
                    line_height = font.getbbox('A')[3] - font.getbbox('A')[1] + int(fontsize * 0.18)
                    img_height = line_height * (len(lines) + 1)
                    print(f"[DEBUG] lines: {lines}")
                    print(f"[DEBUG] img_height (dynamic): {img_height}")
                    img = Image.new('RGBA', (img_width, img_height), (0, 0, 0, 0))
                    draw = ImageDraw.Draw(img)
                    total_height = len(lines) * line_height
                    # Y-position based on position_choice
                    if position_choice == 'Bottom (88%)':
                        y = int(img_height * 0.88) - total_height
                    else:
                        y = int(img_height * 0.25)
                    for i, line in enumerate(lines):
                        words = line.split(' ')
                        word_widths = [draw.textlength(word + (' ' if j < len(words)-1 else ''), font=font) for j, word in enumerate(words)]
                        line_width = sum(word_widths)
                        word_x = (img_width - line_width) // 2
                        word_y = y + i * line_height
                        for j, word in enumerate(words):
                            word_clean = word.strip('.,!?').lower()
                            color = highlight_color if important_words and word_clean in important_words else normal_color
                            # Draw outline
                            for dx in range(-2, 3):
                                for dy in range(-2, 3):
                                    if dx**2 + dy**2 <= 4:
                                        draw.text((word_x + dx, word_y + dy), word, font=font, fill=outline_color)
                            # Draw word
                            draw.text((word_x, word_y), word, font=font, fill=color)
                            word_x += word_widths[j]
                    arr = np.array(img)
                    clip = ImageClip(arr, ismask=False)
                    clip = clip.set_start(sub['start']).set_end(sub['end'])
                    clip = clip.set_position(("center", int(video.h * 0.25)))
                    subtitle_clips.append(clip)
                else:
                    # Split into chunks of MAX_LINES and distribute time
                    total = len(lines)
                    n_chunks = (total + MAX_LINES - 1) // MAX_LINES
                    chunk_len = (sub['end'] - sub['start']) / n_chunks
                    for i in range(n_chunks):
                        chunk_lines = lines[i*MAX_LINES:(i+1)*MAX_LINES]
                        chunk_text = '\n'.join(chunk_lines)
                        img = Image.new('RGBA', (img_width, img_height), (0, 0, 0, 0))
                        draw = ImageDraw.Draw(img)
                        wrapped = wrap_text(chunk_text, font, img_width - 20, draw)
                        lines = wrapped.split('\n')
                        line_height = font.getbbox('A')[3] - font.getbbox('A')[1] + int(fontsize * 0.18)
                        total_height = len(lines) * line_height
                        if position_choice == 'Bottom (88%)':
                            y = int(img_height * 0.88) - total_height
                        else:
                            y = int(img_height * 0.25)
                        for j, line in enumerate(lines):
                            words = line.split(' ')
                            word_widths = [draw.textlength(word + (' ' if k < len(words)-1 else ''), font=font) for k, word in enumerate(words)]
                            line_width = sum(word_widths)
                            word_x = (img_width - line_width) // 2
                            word_y = y + j * line_height
                            for k, word in enumerate(words):
                                word_clean = word.strip('.,!?').lower()
                                color = highlight_color if important_words and word_clean in important_words else normal_color
                                for dx in range(-2, 3):
                                    for dy in range(-2, 3):
                                        if dx**2 + dy**2 <= 4:
                                            draw.text((word_x + dx, word_y + dy), word, font=font, fill=outline_color)
                                draw.text((word_x, word_y), word, font=font, fill=color)
                                word_x += word_widths[k]
                        arr = np.array(img)
                        clip = ImageClip(arr, ismask=False)
                        chunk_start = sub['start'] + i*chunk_len
                        chunk_end = min(sub['end'], chunk_start + chunk_len)
                        clip = clip.set_start(chunk_start).set_end(chunk_end)
                        clip = clip.set_position(("center", int(video.h * 0.25)))
                        subtitle_clips.append(clip)
            clips = [video]
            for sub in subtitle_clips:
                clips.append(sub)
            final = CompositeVideoClip(clips)
            if audio_clips:
                final_audio = CompositeAudioClip(audio_clips)
                final = final.set_audio(final_audio)

        # --- Enforce export duration on the final composite ---
        export_duration = self.duration_slider.value()
        if export_duration <= 0:
            QMessageBox.warning(self, "Invalid Duration", "Export duration must be greater than 0 seconds.")
            return
        if final.duration > export_duration:
            final = final.subclip(0, export_duration)
        elif final.duration < export_duration:
            # Pad with freeze-frame of last frame
            last_frame = final.to_ImageClip(final.duration - 1.0 / final.fps if hasattr(final, 'fps') and final.fps else final.duration - 0.04)
            last_frame = last_frame.set_duration(export_duration - final.duration)
            final = CompositeVideoClip([final, last_frame.set_start(final.duration)])
            if audio_clips:
                # Optionally pad audio as well (silence)
                pass  # For now, only pad video
        print(f"[DEBUG] Final export duration: {final.duration}s (after composite)")

        # Export
        export_path, _ = QFileDialog.getSaveFileName(self, "Export Video", os.path.expanduser("~"), "MP4 Files (*.mp4)")
        if not export_path:
            return
        final.write_videofile(export_path, codec="libx264", audio_codec="aac")

    def update_duration_label(self, value):
        self.duration_label.setText(f"Selected Duration: {value}s")

    def update_gtts_speed_label(self, value):
        self.gtts_speed_label.setText(f"{value/100:.2f}x")

    def generate_gtts_voiceover(self):
        from gtts import gTTS
        from pydub import AudioSegment
        import os
        # Prompt user to select .txt file
        txt_path, _ = QFileDialog.getOpenFileName(self, "Select Script Text File", "", "Text Files (*.txt)")
        if not txt_path:
            return
        with open(txt_path, 'r', encoding='utf-8') as f:
            text = f.read()
        # American accent: lang='en', tld='com'
        tts = gTTS(text=text, lang='en', tld='com', slow=False)
        # Prompt user to save mp3
        save_path, _ = QFileDialog.getSaveFileName(self, "Save Voiceover MP3", os.path.expanduser("~"), "MP3 Files (*.mp3)")
        if not save_path:
            return
        import shutil
        import subprocess
        tts.save(save_path)
        print(f"[DEBUG] gTTS MP3 saved to: {save_path}")
        speedup = self.gtts_speed_slider.value() / 100.0
        if speedup <= 0:
            QMessageBox.warning(self, "Invalid Speed", "Voiceover speed must be greater than 0.")
            return
        # Convert MP3 to WAV for more reliable processing
        wav_path = save_path.replace('.mp3', '_orig.wav')
        try:
            audio = AudioSegment.from_file(save_path)
            audio.export(wav_path, format='wav')
            print(f"[DEBUG] Converted MP3 to WAV: {wav_path}")
            if not os.path.exists(wav_path):
                QMessageBox.warning(self, "WAV Conversion Failed", f"WAV file was not created: {wav_path}")
                return
            original_duration = len(audio) / 1000.0
            print(f"[DEBUG] Original audio duration: {original_duration:.2f}s")
            if abs(speedup - 1.0) > 0.01:
                print(f"[DEBUG] Applying gTTS speedup: {speedup:.2f}x via ffmpeg")
                sped_path = save_path.replace('.mp3', f'_speed{speedup:.2f}.mp3')
                # ffmpeg atempo only supports 0.5-2.0x per filter, so chain if outside that range
                if 0.5 <= speedup <= 2.0:
                    atempo = speedup
                    cmd = [
                        'ffmpeg', '-y', '-i', wav_path,
                        '-filter:a', f'atempo={atempo}',
                        sped_path
                    ]
                else:
                    chain = []
                    remain = speedup
                    while remain > 2.0:
                        chain.append('atempo=2.0')
                        remain /= 2.0
                    while remain < 0.5:
                        chain.append('atempo=0.5')
                        remain /= 0.5
                    chain.append(f'atempo={remain}')
                    cmd = [
                        'ffmpeg', '-y', '-i', wav_path,
                        '-filter:a', ','.join(chain),
                        sped_path
                    ]
                print(f"[DEBUG] Running ffmpeg command: {' '.join(str(x) for x in cmd)}")
                result = subprocess.run(cmd, capture_output=True, text=True)
                print(f"[DEBUG] ffmpeg stdout: {result.stdout}")
                print(f"[DEBUG] ffmpeg stderr: {result.stderr}")
                if result.returncode == 0 and os.path.exists(sped_path):
                    sped_audio = AudioSegment.from_file(sped_path)
                    sped_duration = len(sped_audio) / 1000.0
                    print(f"[DEBUG] Sped-up audio duration: {sped_duration:.2f}s")
                    QMessageBox.information(self, "Voiceover Sped Up", f"Sped-up audio exported to: {sped_path}\nDuration: {sped_duration:.2f}s")
                    # Use the sped-up file as the active voiceover
                    self.voiceover_path = sped_path
                else:
                    error_msg = f"ffmpeg failed or file not created.\nCommand: {' '.join(cmd)}\nstdout: {result.stdout}\nstderr: {result.stderr}"
                    print(f"[DEBUG] {error_msg}")
                    QMessageBox.warning(self, "ffmpeg Speedup Failed", error_msg)
                    # Fallback to pydub
                    try:
                        sped_audio = audio.speedup(playback_speed=speedup)
                        sped_audio.export(sped_path, format='mp3')
                        if os.path.exists(sped_path):
                            sped_duration = len(sped_audio) / 1000.0
                            print(f"[DEBUG] Pydub fallback: sped-up audio exported to: {sped_path}, duration: {sped_duration:.2f}s")
                            QMessageBox.information(self, "Pydub Fallback", f"Pydub sped-up audio exported to: {sped_path}\nDuration: {sped_duration:.2f}s")
                            self.voiceover_path = sped_path
                        else:
                            QMessageBox.warning(self, "Pydub Fallback Failed", f"Pydub fallback failed to create file: {sped_path}")
                            self.voiceover_path = save_path
                    except Exception as e2:
                        print(f"[DEBUG] Pydub fallback exception: {e2}")
                        QMessageBox.warning(self, "Speedup Error", f"Both ffmpeg and pydub failed: {e2}")
                        self.voiceover_path = save_path
            else:
                print(f"[DEBUG] gTTS speedup is 1.0x (no change applied)")
                self.voiceover_path = save_path
        except Exception as e:
            QMessageBox.warning(self, "Speedup Error", f"Voiceover generated, but speedup failed: {e}\nThe file was saved at normal speed.")
            self.voiceover_path = save_path
        finally:
            # Clean up temp wav if it exists
            if os.path.exists(wav_path):
                try:
                    os.remove(wav_path)
                    print(f"[DEBUG] Removed temp WAV: {wav_path}")
                except Exception as e:
                    print(f"[DEBUG] Could not remove temp WAV: {e}")
            # Show info for the correct file
            if hasattr(self, 'voiceover_path'):
                QMessageBox.information(self, "Voiceover Generated", f"Voiceover saved to: {self.voiceover_path}\nSpeedup: {speedup:.2f}x")
            # Optionally auto-import as voiceover
            self.voiceover_btn.setEnabled(False)  # Disable import button if generating
            if hasattr(self, 'gtts_btn'):
                self.gtts_btn.setEnabled(False)
            self.check_export_ready()
    def generate_subtitles_with_whisper(self):
        import os
        from PySide6.QtWidgets import QMessageBox
        try:
            import whisper
        except ImportError:
            QMessageBox.critical(self, "Missing Dependency", "The 'whisper' package is not installed. Please install it with 'pip install openai-whisper'.")
            return
        if not hasattr(self, 'voiceover_path') or not self.voiceover_path:
            QMessageBox.warning(self, "No Voiceover", "Please generate or import a voiceover audio file first.")
            return
        model = whisper.load_model("base")
        result = model.transcribe(self.voiceover_path)
        segments = result['segments']
        def srt_timestamp(seconds):
            h = int(seconds // 3600)
            m = int((seconds % 3600) // 60)
            s = int(seconds % 60)
            ms = int((seconds - int(seconds)) * 1000)
            return f"{h:02}:{m:02}:{s:02},{ms:03}"
        srt_path = os.path.splitext(self.voiceover_path)[0] + "_whisper.srt"
        with open(srt_path, 'w', encoding='utf-8') as f:
            for i, seg in enumerate(segments, 1):
                f.write(f"{i}\n{srt_timestamp(seg['start'])} --> {srt_timestamp(seg['end'])}\n{seg['text'].strip()}\n\n")
        self.srt_path = srt_path
        self.check_export_ready()
        QMessageBox.information(self, "Subtitles Generated", f"Subtitles saved to: {srt_path}\nThey will be used automatically for export.")

    def proof_subtitles(self):
        # Allow user to edit the Whisper-generated subtitle text before SRT is created
        import os, subprocess
        if not hasattr(self, 'voiceover_path') or not self.voiceover_path:
            QMessageBox.warning(self, "No Voiceover", "Please import or generate a voiceover first.")
            return
        temp_txt = os.path.splitext(self.voiceover_path)[0] + "_whisper_raw.txt"
        # Use Whisper to transcribe
        try:
            import whisper
        except ImportError:
            QMessageBox.critical(self, "Missing Dependency", "The 'whisper' package is not installed. Please install it with 'pip install openai-whisper'.")
            return
        model = whisper.load_model("base")
        result = model.transcribe(self.voiceover_path)
        # Save raw transcript (just text, not SRT)
        with open(temp_txt, 'w', encoding='utf-8') as f:
            f.write(result['text'])
        # Open in Notepad for proofing
        subprocess.Popen(["notepad.exe", temp_txt])
        QMessageBox.information(self, "Proof Subtitles", f"Edit and save the transcript in Notepad, then click 'Generate Subtitles with Whisper' to create SRT.")
        # After editing, user should click the Whisper button again to generate SRT from the proofed text

    def generate_srt_from_proofed_text(self):
        import os
        from PySide6.QtWidgets import QMessageBox
        import wave
        import contextlib
        if not hasattr(self, 'voiceover_path') or not self.voiceover_path:
            QMessageBox.warning(self, "No Voiceover", "Please import or generate a voiceover first.")
            return
        temp_txt = os.path.splitext(self.voiceover_path)[0] + "_whisper_raw.txt"
        if not os.path.exists(temp_txt):
            QMessageBox.warning(self, "No Proofed Text", f"Proofed transcript file not found: {temp_txt}\nPlease proof subtitles first.")
            return
        # Try to get audio duration
        try:
            import librosa
            audio_dur = librosa.get_duration(path=self.voiceover_path)
        except Exception:
            try:
                with contextlib.closing(wave.open(self.voiceover_path, 'r')) as f:
                    frames = f.getnframes()
                    rate = f.getframerate()
                    audio_dur = frames / float(rate)
            except Exception:
                audio_dur = None
        with open(temp_txt, 'r', encoding='utf-8') as f:
            text = f.read().strip()
        if not text:
            QMessageBox.warning(self, "Empty Proofed Text", f"The proofed transcript file is empty.")
            return
        # Simple segmentation: split into N segments of ~max_words words, spread over audio duration
        words = text.split()
        max_words = 10
        segments = []
        i = 0
        idx = 1
        total_words = len(words)
        if audio_dur is None:
            # fallback: 3s per segment
            seg_dur = 3.0
            n_segments = (total_words + max_words - 1) // max_words
            audio_dur = n_segments * seg_dur
        n_segments = (total_words + max_words - 1) // max_words
        for seg_idx in range(n_segments):
            start = (seg_idx / n_segments) * audio_dur
            end = ((seg_idx + 1) / n_segments) * audio_dur
            seg_words = words[seg_idx * max_words : (seg_idx + 1) * max_words]
            if seg_words:
                segments.append({'start': start, 'end': end, 'text': ' '.join(seg_words)})
        def srt_timestamp(seconds):
            h = int(seconds // 3600)
            m = int((seconds % 3600) // 60)
            s = int(seconds % 60)
            ms = int((seconds - int(seconds)) * 1000)
            return f"{h:02}:{m:02}:{s:02},{ms:03}"
        srt_path = os.path.splitext(self.voiceover_path)[0] + "_whisper.srt"
        with open(srt_path, 'w', encoding='utf-8') as f:
            for i, seg in enumerate(segments, 1):
                f.write(f"{i}\n{srt_timestamp(seg['start'])} --> {srt_timestamp(seg['end'])}\n{seg['text'].strip()}\n\n")
        self.srt_path = srt_path
        self.check_export_ready()
        QMessageBox.information(self, "SRT Generated", f"SRT created from proofed text and saved to: {srt_path}\nYou may now export your video.")

    def check_export_ready(self):
        ready = bool(getattr(self, 'voiceover_path', None)) and bool(getattr(self, 'srt_path', None))
        self.export_btn.setEnabled(ready)
        if not ready:
            self.export_btn.setToolTip("Please generate or import both a voiceover and subtitles before exporting.")
        else:
            self.export_btn.setToolTip("Export the final video with audio and subtitles.")

    def reset_voiceover_buttons(self):
        self.voiceover_btn.setEnabled(True)
        self.gtts_btn.setEnabled(True)

    def remove_voiceover(self):
        # Remove/reset all voiceover state and re-enable import/create buttons
        self.voiceover_path = None
        self.voiceover_btn.setEnabled(True)
        self.gtts_btn.setEnabled(True)
        self.check_export_ready()

def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
