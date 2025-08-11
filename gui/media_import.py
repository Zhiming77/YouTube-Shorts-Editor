from PySide6.QtWidgets import (QWidget, QVBoxLayout, QPushButton, QListWidget, QFileDialog, QLabel, QListWidgetItem, QHBoxLayout)
from PySide6.QtGui import QPixmap, QIcon
from PySide6.QtCore import QSize, Qt
import os

IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.bmp', '.gif'}
VIDEO_EXTENSIONS = {'.mp4', '.mov', '.avi', '.mkv', '.webm'}

class MediaImportWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_files = []
        self.selected_video_path = None  # Track the selected video for export

        layout = QVBoxLayout()
        self.import_button = QPushButton("Import Images/Videos")
        self.import_button.clicked.connect(self.open_file_dialog)
        layout.addWidget(self.import_button)

        self.media_list = QListWidget()
        layout.addWidget(self.media_list)

        # Edit Video Button
        self.edit_video_button = QPushButton("Edit Selected Video")
        self.edit_video_button.setEnabled(False)
        self.edit_video_button.clicked.connect(self.open_video_editor)
        layout.addWidget(self.edit_video_button)

        self.media_list.currentItemChanged.connect(self.on_media_selection_changed)
        # Add Splice Videos button
        self.splice_button = QPushButton("Splice Videos")
        self.splice_button.clicked.connect(self.open_splice_dialog)
        layout.addWidget(self.splice_button)
        self.setLayout(layout)

    def open_splice_dialog(self):
        from gui.splice_dialog import SpliceDialog
        video_files = [f for f in self.selected_files if os.path.splitext(f)[1].lower() in VIDEO_EXTENSIONS]
        if len(video_files) < 2:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Need 2+ Videos", "Import at least two videos to splice.")
            return
        dlg = SpliceDialog(video_files, self)
        from PySide6.QtWidgets import QDialog
        if dlg.exec() == QDialog.Accepted and hasattr(dlg, 'spliced_path'):
            # Add the new spliced video to the media list
            self.add_files([dlg.spliced_path])

    def on_media_selection_changed(self, current, previous):
        if current:
            idx = self.media_list.currentRow()
            if idx >= 0 and idx < len(self.selected_files):
                file_path = self.selected_files[idx]
                ext = os.path.splitext(file_path)[1].lower()
                if ext in VIDEO_EXTENSIONS:
                    self.selected_video_path = file_path  # Update selected video when user selects in list
                # Enable for both images and videos
                self.edit_video_button.setEnabled(ext in IMAGE_EXTENSIONS or ext in VIDEO_EXTENSIONS)
            else:
                self.edit_video_button.setEnabled(False)
        else:
            self.edit_video_button.setEnabled(False)

    def open_video_editor(self):
        idx = self.media_list.currentRow()
        if idx >= 0 and idx < len(self.selected_files):
            file_path = self.selected_files[idx]
            ext = os.path.splitext(file_path)[1].lower()
            if ext in VIDEO_EXTENSIONS:
                from gui.video_editor import VideoEditorWidget
                self.video_editor_window = VideoEditorWidget(file_path)
                self.video_editor_window.setWindowTitle(f"Edit Video - {os.path.basename(file_path)}")
                self.video_editor_window.resize(600, 300)
                self.video_editor_window.show()
            elif ext in IMAGE_EXTENSIONS:
                from gui.image_editor import ImageEditorWidget
                self.image_editor_window = ImageEditorWidget(file_path)
                self.image_editor_window.setWindowTitle(f"Edit Image - {os.path.basename(file_path)}")
                self.image_editor_window.resize(400, 600)
                self.image_editor_window.show()

    def open_file_dialog(self):
        file_dialog = QFileDialog(self)
        file_dialog.setFileMode(QFileDialog.ExistingFiles)
        file_dialog.setNameFilters([
            "Images and Videos (*.jpg *.jpeg *.png *.bmp *.gif *.mp4 *.mov *.avi *.mkv *.webm)",
            "Images (*.jpg *.jpeg *.png *.bmp *.gif)",
            "Videos (*.mp4 *.mov *.avi *.mkv *.webm)"
        ])
        if file_dialog.exec():
            files = file_dialog.selectedFiles()
            self.add_files(files)

    def add_files(self, files):
        for file_path in files:
            ext = os.path.splitext(file_path)[1].lower()
            if ext in VIDEO_EXTENSIONS:
                # Only set selected_video_path if this is the first video or user adds a new one
                self.selected_video_path = file_path
            if ext in IMAGE_EXTENSIONS or ext in VIDEO_EXTENSIONS:
                if file_path not in self.selected_files:
                    self.selected_files.append(file_path)
                    self.add_to_list(file_path, ext)

    def add_to_list(self, file_path, ext):
        item = QListWidgetItem(os.path.basename(file_path))
        if ext in IMAGE_EXTENSIONS:
            try:
                pixmap = QPixmap(file_path)
                if not pixmap.isNull():
                    icon = QIcon(pixmap.scaled(48, 48, Qt.KeepAspectRatio))
                    item.setIcon(icon)
                else:
                    # fallback icon for invalid image
                    item.setIcon(QIcon())
            except Exception as e:
                print(f"Failed to load image thumbnail: {e}")
                item.setIcon(QIcon())
        elif ext in VIDEO_EXTENSIONS:
            # Set a basic video icon (could be improved with a resource)
            item.setIcon(QIcon())
        self.media_list.addItem(item)
