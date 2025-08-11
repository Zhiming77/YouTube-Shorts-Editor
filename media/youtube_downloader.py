import os
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QFileDialog, QMessageBox, QProgressBar, QCheckBox
from PySide6.QtCore import Qt, QThread, Signal

# We'll use yt-dlp for downloading YouTube videos
from yt_dlp import YoutubeDL

class DownloadThread(QThread):
    progress = Signal(int)
    finished = Signal(str)
    error = Signal(str)

    def __init__(self, url, save_path, with_audio=True, force_overwrite=False, debug_mode=False):
        super().__init__()
        self.url = url
        self.save_path = save_path
        self.with_audio = with_audio
        self.force_overwrite = force_overwrite
        self.debug_mode = debug_mode

    def run(self):
        import glob
        try:
            # List .mp4 files before download
            before_files = set(glob.glob(os.path.join(self.save_path, '*.mp4')))
            import sys
            import io
            outtmpl = os.path.join(self.save_path, '%(title)s.%(ext)s')
            # Remove old file if force overwrite is enabled
            if self.force_overwrite:
                import glob
                for f in glob.glob(outtmpl.replace('%(title)s.%(ext)s', '*.mp4')):
                    try:
                        os.remove(f)
                    except Exception:
                        pass
            ydl_opts = {
                'format': 'bestvideo[height<=1080]+bestaudio/best[height<=1080]/best',
                'outtmpl': outtmpl,
                'noplaylist': True,
                'progress_hooks': [self.yt_hook],
                'merge_output_format': 'mp4',
                'verbose': True,
                'quiet': False,
                'overwrites': 'force' if self.force_overwrite else None,
                'ignoreerrors': False,
                'nooverwrites': False,
                'restrictfilenames': False,
                'forcefilename': False,
                'writethumbnail': False,
                'writedescription': False,
                'writeinfojson': False,
                'simulate': False,
                'postprocessors': [],
            }
            self._progress = 0
            if self.debug_mode:
                old_stdout = sys.stdout
                old_stderr = sys.stderr
                sys.stdout = mystdout = io.StringIO()
                sys.stderr = mystderr = io.StringIO()
            info_dict = None
            try:
                with YoutubeDL(ydl_opts) as ydl:
                    ydl.download([self.url])
                    # Now get info dict for filename resolution
                    info_dict = ydl.extract_info(self.url, download=False)
            finally:
                if self.debug_mode:
                    sys.stdout = old_stdout
                    sys.stderr = old_stderr
                yt_dlp_output = ''
                if self.debug_mode:
                    yt_dlp_output = mystdout.getvalue() + '\n' + mystderr.getvalue()
            # Determine the output file path using info_dict
            output_file = None
            if info_dict:
                # If playlist, get first entry
                if 'entries' in info_dict and info_dict['entries']:
                    info_dict = info_dict['entries'][0]
                # Use yt-dlp's prepare_filename logic
                from yt_dlp.utils import sanitize_filename
                title = info_dict.get('title', 'video')
                ext = info_dict.get('ext', 'mp4')
                # Recreate the outtmpl logic
                output_file = outtmpl.replace('%(title)s', sanitize_filename(title)).replace('%(ext)s', ext)
                output_file = os.path.abspath(output_file)
            if not output_file or not os.path.exists(output_file):
                msg = f"Download failed or no video file was saved. Please check the URL and try again.\n\n--- yt-dlp output ---\n" + yt_dlp_output
                self.error.emit(msg)
                return
            # Remove audio if needed
            if not self.with_audio:
                import traceback
                print("[Downloader] Stripping audio from downloaded file...", flush=True)
                print(f"[Downloader] Attempting to remove audio from: {output_file}", flush=True)
                temp_path = output_file + ".noaudio.mp4"
                try:
                    from moviepy.editor import VideoFileClip
                    clip = VideoFileClip(output_file)
                    clip_wo_audio = clip.without_audio()
                    clip_wo_audio.write_videofile(temp_path, codec='libx264', audio=False)
                    clip.close()
                    # Check that temp_path exists and is a valid video
                    if not os.path.exists(temp_path) or os.path.getsize(temp_path) < 1024:
                        print(f"[Downloader] Audio removal failed: output video not created or too small: {temp_path}", flush=True)
                        self.error.emit("Audio removal failed: output video not created or too small.")
                        return
                    os.replace(temp_path, output_file)
                    print(f"[Downloader] Audio stripped successfully. Saved to {output_file}", flush=True)
                    self.progress.emit(100)
                    self.finished.emit(f"{output_file} (no audio)")
                    return
                except Exception as e:
                    tb = traceback.format_exc()
                    print(f"[Downloader] MoviePy audio removal failed: {e}\n{tb}", flush=True)
                    # Try ffmpeg as fallback
                    try:
                        ffmpeg_cmd = [
                            "ffmpeg", "-y", "-i", output_file, "-c:v", "copy", "-an", temp_path
                        ]
                        import subprocess
                        print(f"[Downloader] Trying ffmpeg fallback: {' '.join(ffmpeg_cmd)}", flush=True)
                        result = subprocess.run(ffmpeg_cmd, capture_output=True, text=True)
                        print(f"[Downloader] ffmpeg stdout:\n{result.stdout}", flush=True)
                        print(f"[Downloader] ffmpeg stderr:\n{result.stderr}", flush=True)
                        if result.returncode != 0:
                            print(f"[Downloader] ffmpeg failed with code {result.returncode}", flush=True)
                            self.error.emit(f"ffmpeg audio removal failed: {result.stderr}")
                            return
                        if not os.path.exists(temp_path) or os.path.getsize(temp_path) < 1024:
                            print(f"[Downloader] ffmpeg output missing or too small: {temp_path}", flush=True)
                            self.error.emit("ffmpeg audio removal failed: output video not created or too small.")
                            return
                        os.replace(temp_path, output_file)
                        print(f"[Downloader] Audio stripped with ffmpeg. Saved to {output_file}", flush=True)
                        self.progress.emit(100)
                        self.finished.emit(f"{output_file} (no audio, ffmpeg fallback)")
                        return
                    except Exception as ffmpeg_e:
                        ffmpeg_tb = traceback.format_exc()
                        print(f"[Downloader] ffmpeg fallback also failed: {ffmpeg_e}\n{ffmpeg_tb}", flush=True)
                        self.error.emit(f"Video downloaded but failed to remove audio (MoviePy and ffmpeg failed): {e}\nMoviePy Traceback:\n{tb}\nffmpeg Traceback:\n{ffmpeg_tb}")
                        return
                from moviepy.editor import VideoFileClip
                import subprocess
                temp_path = output_file + ".noaudio.mp4"
                try:
                    clip = VideoFileClip(output_file)
                    clip_wo_audio = clip.without_audio()
                    clip_wo_audio.write_videofile(temp_path, codec='libx264', audio=False)
                    clip.close()
                    clip_wo_audio.close()
                    # Check that temp_path exists and is a valid video
                    if not os.path.exists(temp_path) or os.path.getsize(temp_path) < 1024:
                        self.error.emit("Audio removal failed: output video not created or too small.")
                        return
                    os.replace(temp_path, output_file)
                    self.progress.emit(100)
                    self.finished.emit(f"{output_file} (no audio)")
                    return
                except Exception as e:
                    tb = traceback.format_exc()
                    # Try ffmpeg as fallback
                    try:
                        ffmpeg_cmd = [
                            "ffmpeg", "-y", "-i", output_file, "-c:v", "copy", "-an", temp_path
                        ]
                        subprocess.run(ffmpeg_cmd, check=True)
                        if not os.path.exists(temp_path) or os.path.getsize(temp_path) < 1024:
                            self.error.emit(f"MoviePy and ffmpeg audio removal failed: output video not created or too small.\n{tb}")
                            return
                        os.replace(temp_path, output_file)
                        self.progress.emit(100)
                        self.finished.emit(f"{output_file} (no audio, ffmpeg fallback)")
                        return
                    except Exception as ffmpeg_e:
                        ffmpeg_tb = traceback.format_exc()
                        self.error.emit(f"Video downloaded but failed to remove audio (MoviePy and ffmpeg failed): {e}\nMoviePy Traceback:\n{tb}\nffmpeg Traceback:\n{ffmpeg_tb}")
                        return
                import traceback
                try:
                    clip = VideoFileClip(output_file)
                    clip_wo_audio = clip.without_audio()
                    temp_path = output_file + '.noaudio.mp4'
                    clip_wo_audio.write_videofile(temp_path, codec='libx264', audio=False)
                    clip.close()
                    # Check that temp_path exists and is a valid video
                    if not os.path.exists(temp_path) or os.path.getsize(temp_path) < 1024:
                        self.error.emit("Audio removal failed: output video not created or too small.")
                        return
                    os.replace(temp_path, output_file)
                    self.progress.emit(100)
                    self.finished.emit(f"{output_file} (no audio)")
                    return
                except Exception as e:
                    tb = traceback.format_exc()
                    self.error.emit(f"Video downloaded but failed to remove audio: {e}\n{tb}")
                    return
            self.progress.emit(100)
            self.finished.emit(output_file)
        except Exception as e:
            self.error.emit(str(e))

    def yt_hook(self, d):
        if d['status'] == 'downloading':
            total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate')
            downloaded = d.get('downloaded_bytes', 0)
            if total_bytes:
                percent = int(downloaded / total_bytes * 100)
                if percent != self._progress:
                    self._progress = percent
                    self.progress.emit(percent)
                    # Print a single updating progress bar in the Python console
                    print(f"\rDownload progress: {percent}%", end='', flush=True)
        if d['status'] == 'finished':
            print("\rDownload progress: 100%\n", flush=True)

class YouTubeDownloaderWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout()
        layout.addWidget(QLabel("Enter YouTube Video URL:"))
        self.url_input = QLineEdit()
        layout.addWidget(self.url_input)
        self.select_btn = QPushButton("Select Download Location")
        self.select_btn.clicked.connect(self.select_location)
        layout.addWidget(self.select_btn)
        self.with_audio_checkbox = QCheckBox("Download with audio")
        self.with_audio_checkbox.setChecked(True)
        layout.addWidget(self.with_audio_checkbox)
        self.force_checkbox = QCheckBox("Force re-download (overwrite if file exists)")
        self.force_checkbox.setChecked(False)
        layout.addWidget(self.force_checkbox)
        self.download_btn = QPushButton("Download Video")
        self.download_btn.clicked.connect(self.download_video)
        layout.addWidget(self.download_btn)
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        self.save_path = None
        self.setLayout(layout)

    def select_location(self):
        save_path = QFileDialog.getExistingDirectory(self, "Select Download Directory", os.path.expanduser("~"))
        if save_path:
            self.save_path = save_path

    def download_video(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "Input Error", "Please enter a YouTube URL.")
            return
        if not self.save_path:
            QMessageBox.warning(self, "Location Error", "Please select a download location.")
            return
        with_audio = self.with_audio_checkbox.isChecked()
        force_overwrite = self.force_checkbox.isChecked()
        self.download_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        self.thread = DownloadThread(url, self.save_path, with_audio, force_overwrite)
        self.thread.progress.connect(self.progress_bar.setValue)
        self.thread.finished.connect(self.on_finished)
        self.thread.error.connect(self.on_error)
        self.thread.start()

    def on_finished(self, path):
        self.download_btn.setEnabled(True)
        QMessageBox.information(self, "Download Complete", f"Video downloaded to: {path}")

    def on_error(self, msg):
        self.download_btn.setEnabled(True)
        box = QMessageBox(self)
        box.setWindowTitle("Download Error")
        box.setIcon(QMessageBox.Critical)
        box.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        box.setText(msg)
        box.exec()
