from PySide6.QtWidgets import QDialog, QVBoxLayout, QListWidget, QPushButton, QHBoxLayout, QFileDialog, QMessageBox
from PySide6.QtCore import Qt
from moviepy.editor import VideoFileClip, concatenate_videoclips
import os

class SpliceDialog(QDialog):
    def __init__(self, video_files, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Splice Videos")
        self.setMinimumWidth(400)
        self.video_files = video_files[:]
        self.selected_files = []
        layout = QVBoxLayout()
        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QListWidget.MultiSelection)
        for f in self.video_files:
            self.list_widget.addItem(os.path.basename(f))
        layout.addWidget(self.list_widget)
        btn_layout = QHBoxLayout()
        self.splice_btn = QPushButton("Splice Selected")
        self.splice_btn.clicked.connect(self.splice_selected)
        btn_layout.addWidget(self.splice_btn)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def splice_selected(self):
        selected_indexes = self.list_widget.selectedIndexes()
        if len(selected_indexes) < 2:
            QMessageBox.warning(self, "Select at least 2", "Select at least two videos to splice.")
            return
        files = [self.video_files[idx.row()] for idx in selected_indexes]
        clips = []
        try:
            for f in files:
                clips.append(VideoFileClip(f))
            final = concatenate_videoclips(clips, method="compose")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to concatenate videos: {e}")
            return
        save_path, _ = QFileDialog.getSaveFileName(self, "Save Spliced Video", os.path.expanduser("~"), "MP4 Files (*.mp4)")
        if save_path:
            try:
                final.write_videofile(save_path, codec='libx264', audio_codec='aac')
                QMessageBox.information(self, "Spliced", f"Video saved to {save_path}")
                self.accept()
                self.spliced_path = save_path
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save spliced video: {e}")
        for c in clips:
            c.close()
        if 'final' in locals():
            final.close()
