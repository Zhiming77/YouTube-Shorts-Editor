from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QPushButton, QHBoxLayout, QSlider, QFileDialog, QMessageBox, QSpinBox)
from PySide6.QtGui import QPixmap, QImage, QIcon
from PySide6.QtCore import Qt
from moviepy.editor import ImageClip
import os

class ImageEditorWidget(QWidget):
    def __init__(self, image_path, parent=None):
        super().__init__(parent)
        self.image_path = image_path
        self.duration = 3  # default duration in seconds
        self.cropped_pixmap = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        layout.addWidget(QLabel(f"Editing Image: {os.path.basename(self.image_path)}"))

        # Image preview
        self.image_label = QLabel()
        pixmap = QPixmap(self.image_path)
        self.original_pixmap = pixmap
        self.update_image_preview(pixmap)
        layout.addWidget(self.image_label)

        # Crop to vertical button
        crop_btn = QPushButton("Crop to Vertical (9:16)")
        crop_btn.clicked.connect(self.crop_vertical)
        layout.addWidget(crop_btn)

        # Duration control
        duration_layout = QHBoxLayout()
        duration_layout.addWidget(QLabel("Duration (seconds):"))
        self.duration_spin = QSpinBox()
        self.duration_spin.setRange(1, 30)
        self.duration_spin.setValue(self.duration)
        self.duration_spin.valueChanged.connect(self.set_duration)
        duration_layout.addWidget(self.duration_spin)
        layout.addLayout(duration_layout)

        # Export as video button
        export_btn = QPushButton("Export as Video Clip")
        export_btn.clicked.connect(self.export_as_video)
        layout.addWidget(export_btn)

        self.setLayout(layout)

    def update_image_preview(self, pixmap):
        scaled = pixmap.scaled(240, 426, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.image_label.setPixmap(scaled)

    def crop_vertical(self):
        # Crop to vertical (9:16) in the center
        pixmap = self.original_pixmap
        w, h = pixmap.width(), pixmap.height()
        target_w = min(w, int(h * 9 / 16))
        x1 = (w - target_w) // 2
        rect = pixmap.copy(x1, 0, target_w, h)
        self.cropped_pixmap = rect
        self.update_image_preview(rect)
        QMessageBox.information(self, "Cropped", "Image cropped to vertical (9:16)!")

    def set_duration(self, value):
        self.duration = value

    def export_as_video(self):
        # Use cropped image if available
        pixmap = self.cropped_pixmap if self.cropped_pixmap else self.original_pixmap
        # Save temp image
        temp_path = os.path.join(os.path.dirname(self.image_path), "_temp_img_export.png")
        pixmap.save(temp_path)
        # Create video clip
        clip = ImageClip(temp_path, duration=self.duration)
        save_path, _ = QFileDialog.getSaveFileName(self, "Save Video Clip", os.path.expanduser("~"), "MP4 Files (*.mp4)")
        if save_path:
            try:
                clip.write_videofile(save_path, fps=24, codec='libx264', audio=False)
                QMessageBox.information(self, "Exported", f"Image exported as video to {save_path}")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to export video: {e}")
        # Clean up temp image
        if os.path.exists(temp_path):
            os.remove(temp_path)
