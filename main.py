import sys, os, threading, subprocess, shutil
from pathlib import Path
from PySide6.QtCore import Qt, QObject, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QComboBox, QFileDialog, QProgressBar,
    QTextEdit, QMessageBox, QFrame
)
import yt_dlp

APP_NAME = "YtDown"

class Worker(QObject):
    progress = Signal(float, str, str)
    done = Signal(str)
    failed = Signal(str)

    def __init__(self, url, folder, quality):
        super().__init__()
        self.url, self.folder, self.quality = url, folder, quality
        self.cancelled = False

    def hook(self, data):
        if self.cancelled:
            raise Exception("İndirme kullanıcı tarafından durduruldu.")
        status = data.get("status")
        if status == "downloading":
            total = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
            got = data.get("downloaded_bytes", 0)
            pct = (got / total * 100) if total else 0
            speed = data.get("speed")
            speed_text = f"{speed/1024/1024:.2f} MB/sn" if speed else "Hız hesaplanıyor…"
            self.progress.emit(pct, speed_text, "indiriliyor")
        elif status == "finished":
            self.progress.emit(100, "Birleştiriliyor…", "işleniyor")

    def run(self):
        try:
            q = self.quality
            if q == "En iyi kalite":
                fmt = "bestvideo*+bestaudio/best"
            else:
                height = int(q.replace("p", ""))
                fmt = f"bestvideo*[height<={height}]+bestaudio/best[height<={height}]/best"
            opts = {
                "format": fmt,
                "outtmpl": str(Path(self.folder) / "%(title).180B [%(id)s].%(ext)s"),
                "merge_output_format": "mp4",
                "noplaylist": True,
                "progress_hooks": [self.hook],
                "quiet": True,
                "no_warnings": True,
                "windowsfilenames": True,
                "retries": 3,
                "fragment_retries": 3,
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(self.url, download=True)
                title = info.get("title", "video")
            self.done.emit(f"tamamlandı: {title}")
        except Exception as e:
            self.failed.emit(str(e))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YtDown")
        self.setMinimumSize(720, 570)
        self.worker = None
        self.thread = None
        self.folder = str(Path.home() / "Videos" / "YtDown")
        Path(self.folder).mkdir(parents=True, exist_ok=True)
        self.build_ui()
        self.apply_style()

    def build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(30, 26, 30, 24)
        layout.setSpacing(16)

        top = QHBoxLayout()
        brand = QLabel("YtDown")
        brand.setObjectName("brand")
        top.addWidget(brand)
        top.addStretch()
        tag = QLabel("WINDOWS VIDEO DOWNLOADER")
        tag.setObjectName("tag")
        top.addWidget(tag)
        layout.addLayout(top)

        intro = QLabel("videonu bağlantıdan kaydet.")
        intro.setObjectName("subtitle")
        layout.addWidget(intro)

        card = QFrame()
        card.setObjectName("card")
        card_l = QVBoxLayout(card)
        card_l.setContentsMargins(20, 18, 20, 20)
        card_l.setSpacing(12)
        url_label = QLabel("YOUTUBE LİNKİ")
        url_label.setObjectName("fieldLabel")
        card_l.addWidget(url_label)
        self.url = QLineEdit()
        self.url.setPlaceholderText("https://www.youtube.com/watch?v=...")
        card_l.addWidget(self.url)
        layout.addWidget(card)

        row = QHBoxLayout()
        quality_box = QVBoxLayout()
        quality_box.addWidget(self.field_label("KALİTE"))
        self.quality = QComboBox()
        self.quality.addItems(["En iyi kalite", "2160p", "1440p", "1080p", "720p", "480p"])
        quality_box.addWidget(self.quality)
        row.addLayout(quality_box, 1)

        folder_box = QVBoxLayout()
        folder_box.addWidget(self.field_label("KAYIT KLASÖRÜ"))
        folder_row = QHBoxLayout()
        self.folder_text = QLineEdit(self.folder)
        self.folder_text.setReadOnly(True)
        browse = QPushButton("Gözat")
        browse.clicked.connect(self.choose_folder)
        folder_row.addWidget(self.folder_text, 1)
        folder_row.addWidget(browse)
        folder_box.addLayout(folder_row)
        row.addLayout(folder_box, 2)
        layout.addLayout(row)

        self.download_btn = QPushButton("MP4 İNDİR")
        self.download_btn.setObjectName("primary")
        self.download_btn.setMinimumHeight(48)
        self.download_btn.clicked.connect(self.start_download)
        layout.addWidget(self.download_btn)

        status_row = QHBoxLayout()
        self.status = QLabel("hazır")
        self.status.setObjectName("status")
        self.speed = QLabel("")
        self.speed.setObjectName("speed")
        status_row.addWidget(self.status)
        status_row.addStretch()
        status_row.addWidget(self.speed)
        layout.addLayout(status_row)

        self.bar = QProgressBar()
        self.bar.setValue(0)
        self.bar.setTextVisible(True)
        layout.addWidget(self.bar)

        log_title = QLabel("İŞLEM GÜNLÜĞÜ")
        log_title.setObjectName("fieldLabel")
        layout.addWidget(log_title)
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setPlaceholderText("İndirme durumu burada görünecek.")
        self.log.setMaximumHeight(125)
        layout.addWidget(self.log)

        foot = QLabel("Yalnızca indirme izniniz olan veya size ait içerikleri kaydedin.")
        foot.setObjectName("foot")
        layout.addWidget(foot)

    def field_label(self, text):
        l = QLabel(text)
        l.setObjectName("fieldLabel")
        return l

    def choose_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Kayıt klasörünü seç", self.folder)
        if folder:
            self.folder = folder
            self.folder_text.setText(folder)

    def start_download(self):
        url = self.url.text().strip()
        if not url.startswith(("https://", "http://")):
            QMessageBox.warning(self, "Bağlantı gerekli", "Geçerli bir video bağlantısı yapıştır.")
            return
        Path(self.folder).mkdir(parents=True, exist_ok=True)
        self.download_btn.setEnabled(False)
        self.bar.setValue(0)
        self.status.setText("başlatılıyor…")
        self.speed.setText("")
        self.log.append(f"Başlatıldı: {url}")
        self.thread = threading.Thread(target=self.run_worker, daemon=True)
        self.thread.start()

    def run_worker(self):
        self.worker = Worker(self.url.text().strip(), self.folder, self.quality.currentText())
        self.worker.progress.connect(self.on_progress, Qt.QueuedConnection)
        self.worker.done.connect(self.on_done, Qt.QueuedConnection)
        self.worker.failed.connect(self.on_failed, Qt.QueuedConnection)
        self.worker.run()

    def on_progress(self, pct, speed, state):
        self.bar.setValue(int(pct))
        self.status.setText(state)
        self.speed.setText(speed)

    def on_done(self, message):
        self.download_btn.setEnabled(True)
        self.status.setText("tamamlandı")
        self.speed.setText("")
        self.bar.setValue(100)
        self.log.append(message)
        self.log.append(f"Kayıt konumu: {self.folder}")
        QMessageBox.information(self, "İndirme tamamlandı", message)

    def on_failed(self, error):
        self.download_btn.setEnabled(True)
        self.status.setText("hata")
        self.log.append("Hata: " + error)
        QMessageBox.critical(self, "İndirme başarısız", error[:1800] +
            "\n\nBazı yüksek kaliteli videoların birleştirilmesi için FFmpeg gerekir.")

    def apply_style(self):
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #101114; color: #f2f2f3; font-family: 'Segoe UI'; font-size: 10pt; }
            QLabel#brand { font-size: 29pt; font-weight: 800; color: #ff4545; }
            QLabel#tag { color: #777b85; font-size: 8pt; letter-spacing: 1px; }
            QLabel#subtitle { color: #c4c6cc; font-size: 15pt; margin-bottom: 4px; }
            QFrame#card { background: #191b20; border: 1px solid #292c34; border-radius: 13px; }
            QLabel#fieldLabel { color: #9297a3; font-size: 8pt; font-weight: 700; }
            QLineEdit, QComboBox { background: #22252c; border: 1px solid #343843; border-radius: 8px; padding: 12px; color: #f5f5f6; }
            QLineEdit:focus, QComboBox:focus { border: 1px solid #ff4545; }
            QPushButton { background: #292d35; border: 1px solid #3a3f49; border-radius: 8px; padding: 10px 16px; color: #f2f2f3; font-weight: 600; }
            QPushButton:hover { background: #363b46; }
            QPushButton#primary { background: #ed3f43; border: none; color: white; font-size: 11pt; font-weight: 800; }
            QPushButton#primary:hover { background: #ff5559; }
            QPushButton:disabled { background: #45464b; color: #999; }
            QProgressBar { background: #22252c; border: none; border-radius: 6px; height: 13px; text-align: center; color: #eee; }
            QProgressBar::chunk { background: #ed3f43; border-radius: 6px; }
            QTextEdit { background: #191b20; border: 1px solid #292c34; border-radius: 9px; padding: 8px; color: #bfc3cb; }
            QLabel#status { color: #ff6266; font-weight: 700; }
            QLabel#speed, QLabel#foot { color: #858a95; font-size: 8pt; }
        """)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 10))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
