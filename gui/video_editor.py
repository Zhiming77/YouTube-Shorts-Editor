from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QPushButton, QHBoxLayout, QSlider, QFileDialog, QMessageBox, QSpinBox, QLineEdit)
from PySide6.QtCore import Qt
from moviepy.editor import VideoFileClip
import os

class VideoEditorWidget(QWidget):
    def __init__(self, video_path, parent=None):
        super().__init__(parent)
        self.video_path = video_path
        self.video_clip = None
        self.trim_start = 0
        self.trim_end = 0
        self.load_video()
        self.init_ui()

    def load_video(self):
        try:
            self.video_clip = VideoFileClip(self.video_path)
            self.trim_end = int(self.video_clip.duration)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load video: {e}")

    def init_ui(self):
        layout = QVBoxLayout()
        layout.addWidget(QLabel(f"Editing: {os.path.basename(self.video_path)}"))
        
        # Trim controls
        trim_layout = QHBoxLayout()
        # Start slider and label
        start_col = QVBoxLayout()
        start_label = QLabel("Start:")
        self.start_time_label = QLabel(self.seconds_to_timestamp(0))
        start_col.addWidget(start_label)
        start_col.addWidget(self.start_time_label)
        # Start time input
        self.start_time_edit = QLineEdit(self.seconds_to_timestamp(0))
        self.start_time_edit.setMaximumWidth(60)
        self.start_time_edit.editingFinished.connect(self.handle_start_time_edit)
        start_col.addWidget(self.start_time_edit)
        self.start_slider = QSlider(Qt.Horizontal)
        self.start_slider.setMinimum(0)
        self.start_slider.setMaximum(self.trim_end)
        self.start_slider.setValue(0)
        self.start_slider.valueChanged.connect(self.update_trim_start)
        start_col.addWidget(self.start_slider)
        trim_layout.addLayout(start_col)

        # End slider and label
        end_col = QVBoxLayout()
        end_label = QLabel("End:")
        self.end_time_label = QLabel(self.seconds_to_timestamp(self.trim_end))
        end_col.addWidget(end_label)
        end_col.addWidget(self.end_time_label)
        # End time input
        self.end_time_edit = QLineEdit(self.seconds_to_timestamp(self.trim_end))
        self.end_time_edit.setMaximumWidth(60)
        self.end_time_edit.editingFinished.connect(self.handle_end_time_edit)
        end_col.addWidget(self.end_time_edit)
        self.end_slider = QSlider(Qt.Horizontal)
        self.end_slider.setMinimum(0)
        self.end_slider.setMaximum(self.trim_end)
        self.end_slider.setValue(self.trim_end)
        self.end_slider.valueChanged.connect(self.update_trim_end)
        end_col.addWidget(self.end_slider)
        trim_layout.addLayout(end_col)

        # Crop length control
        trim_layout.addWidget(QLabel("Crop Length (s):"))
        self.length_spin = QSpinBox()
        self.length_spin.setMinimum(1)
        self.length_spin.setMaximum(self.trim_end)
        self.length_spin.setValue(self.trim_end)
        self.length_spin.valueChanged.connect(self.set_crop_length)
        trim_layout.addWidget(self.length_spin)

        layout.addLayout(trim_layout)

        # Trimmed duration label
        self.length_label = QLabel()
        layout.addWidget(self.length_label)
        self.update_length_label()

        # Crop button (basic vertical crop)
        self.crop_button = QPushButton("Crop to Vertical (9:16)")
        self.crop_button.clicked.connect(self.crop_vertical)
        layout.addWidget(self.crop_button)

        # Export button
        self.export_button = QPushButton("Export Edited Video")
        self.export_button.clicked.connect(self.export_video)
        layout.addWidget(self.export_button)

        self.setLayout(layout)

    def update_trim_start(self, value):
        self.trim_start = value
        if self.trim_start > self.trim_end:
            self.end_slider.setValue(self.trim_start)
        self.update_length_label()
        # Update crop length spinbox
        self.length_spin.setValue(self.trim_end - self.trim_start)
        # Update timestamp label
        self.start_time_label.setText(self.seconds_to_timestamp(self.trim_start))
        self.start_time_edit.setText(self.seconds_to_timestamp(self.trim_start))

    def update_trim_end(self, value):
        self.trim_end = value
        if self.trim_end < self.trim_start:
            self.start_slider.setValue(self.trim_end)
        self.update_length_label()
        self.length_spin.setValue(self.trim_end - self.trim_start)
        # Update timestamp label
        self.end_time_label.setText(self.seconds_to_timestamp(self.trim_end))
        self.end_time_edit.setText(self.seconds_to_timestamp(self.trim_end))

    def handle_start_time_edit(self):
        seconds = self.timestamp_to_seconds(self.start_time_edit.text())
        seconds = max(0, min(seconds, self.trim_end))
        self.start_slider.setValue(seconds)
        self.trim_start = seconds
        self.update_trim_start(seconds)

    def handle_end_time_edit(self):
        seconds = self.timestamp_to_seconds(self.end_time_edit.text())
        seconds = max(self.trim_start, min(seconds, int(self.video_clip.duration)))
        self.end_slider.setValue(seconds)
        self.trim_end = seconds
        self.update_trim_end(seconds)

    def crop_vertical(self):
        # Basic crop to center vertical (9:16)
        if not self.video_clip:
            return
        w, h = self.video_clip.size
        target_w = min(w, int(h * 9 / 16))
        x1 = (w - target_w) // 2
        x2 = x1 + target_w
        self.video_clip = self.video_clip.crop(x1=x1, x2=x2)
        QMessageBox.information(self, "Cropped", "Video cropped to vertical (9:16)!")

    def set_crop_length(self, length):
        # Set trim_end to trim_start + length (capped)
        max_end = min(self.trim_start + length, int(self.video_clip.duration))
        self.trim_end = max_end
        self.end_slider.setValue(max_end)
        self.update_length_label()
        self.end_time_label.setText(self.seconds_to_timestamp(self.trim_end))

    def seconds_to_timestamp(self, seconds):
        m, s = divmod(int(seconds), 60)
        return f"{m:02}:{s:02}"

    def timestamp_to_seconds(self, text):
        try:
            parts = text.strip().split(":")
            if len(parts) == 2:
                m, s = int(parts[0]), int(parts[1])
                return m * 60 + s
            elif len(parts) == 1:
                return int(parts[0])
        except Exception:
            pass
        return 0

    def handle_start_time_edit(self):
        seconds = self.timestamp_to_seconds(self.start_time_edit.text())
        seconds = max(0, min(seconds, self.trim_end))
        self.start_slider.setValue(seconds)
        self.trim_start = seconds
        self.update_trim_start(seconds)

    def handle_end_time_edit(self):
        seconds = self.timestamp_to_seconds(self.end_time_edit.text())
        seconds = max(self.trim_start, min(seconds, int(self.video_clip.duration)))
        self.end_slider.setValue(seconds)
        self.trim_end = seconds
        self.update_trim_end(seconds)

    def update_length_label(self):
        duration = max(0, self.trim_end - self.trim_start)
        self.length_label.setText(f"Trimmed Length: {duration} seconds")

    def export_video(self):
        if not self.video_clip:
            return
        # Trim
        edited_clip = self.video_clip.subclip(self.trim_start, self.trim_end)
        # Export dialog
        save_path, _ = QFileDialog.getSaveFileName(self, "Save Edited Video", os.path.expanduser("~"), "MP4 Files (*.mp4)")
        if save_path:
            try:
                edited_clip.write_videofile(save_path, codec='libx264', audio_codec='aac')
                QMessageBox.information(self, "Exported", f"Video exported to {save_path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to export video: {e}")
