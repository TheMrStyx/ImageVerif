# gui/gui_main.py

import sys, os
# make sure we can import from the sibling “core/” folder
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from PyQt6.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout,
    QLabel, QTextEdit, QFileDialog, QMessageBox
)

# now that path is set, import your logic
from gui_logic import run_full_analysis

class ImageAuthApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Image Authenticity Checker")
        self.resize(800, 600)

        layout = QVBoxLayout()
        layout.addWidget(QLabel("Select a .RW2 image:"))

        self.select_img_btn = QPushButton("Select Image")
        self.select_img_btn.clicked.connect(self.select_image)
        layout.addWidget(self.select_img_btn)

        self.run_btn = QPushButton("Run Analysis")
        self.run_btn.clicked.connect(self.run_analysis)
        layout.addWidget(self.run_btn)

        self.output_box = QTextEdit()
        self.output_box.setReadOnly(True)
        layout.addWidget(self.output_box)

        self.setLayout(layout)
        self.image_path = None

    def select_image(self):
        fp, _ = QFileDialog.getOpenFileName(self, "Select RAW", "", "RAW Images (*.RW2)")
        if fp:
            self.image_path = fp
            self.log(f"Selected image: {fp}")

    def run_analysis(self):
        if not self.image_path:
            QMessageBox.warning(self, "No Image", "Please select an image first.")
            return

        # call the one function that does everything
        results = run_full_analysis(self.image_path)

        # dump all messages into the box
        self.output_box.clear()
        for line in results["exif_messages"]:
            self.log(line)
        if "pixel_info" in results:
            pi = results["pixel_info"]
            self.log(f"Pixel difference: {pi['percentage_difference']:.2f}%")
        if results.get("unique_id"):
            self.log(f"Unique ID: {results['unique_id']}")

    def log(self, msg):
        self.output_box.append(msg)
        self.output_box.verticalScrollBar().setValue(
            self.output_box.verticalScrollBar().maximum()
        )

if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = ImageAuthApp()
    w.show()
    sys.exit(app.exec())
