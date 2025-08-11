from PySide6.QtWidgets import QDialog, QVBoxLayout, QSlider, QLabel, QPushButton, QHBoxLayout
from PySide6.QtCore import Qt

class SubtitleSpeedDialog(QDialog):
    def __init__(self, parent=None, initial_value=100):
        super().__init__(parent)
        self.setWindowTitle("Adjust Subtitle Speed")
        self.setMinimumWidth(300)
        layout = QVBoxLayout()
        self.label = QLabel(f"Subtitle speed: {initial_value/100:.2f}x")
        layout.addWidget(self.label)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setMinimum(50)
        self.slider.setMaximum(200)
        self.slider.setValue(initial_value)
        self.slider.valueChanged.connect(self.update_label)
        layout.addWidget(self.slider)
        btn_layout = QHBoxLayout()
        self.ok_btn = QPushButton("OK")
        self.ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(self.ok_btn)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.cancel_btn)
        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def update_label(self, value):
        self.label.setText(f"Subtitle speed: {value/100:.2f}x")

    def get_speed(self):
        return self.slider.value()/100.0
