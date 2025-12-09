import sys
import requests
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLineEdit, QPushButton, QLabel, QMessageBox)
from PyQt6.QtGui import QPixmap
from PyQt6.QtCore import Qt, QThread, pyqtSignal
import yt_dlp

# --- 다운로드 스레드 (Full HD 지원 수정됨) ---
class DownloadThread(QThread):
    progress_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        # Full HD (1080p) 설정을 위한 옵션
        # 주의: 실행 파일(py)과 같은 폴더에 ffmpeg.exe가 있어야 완벽하게 동작합니다.
        ydl_opts = {
            # 1순위: 1080p 이하 비디오 + 최고 음질 오디오
            # 2순위: 1080p 이하 단일 파일
            # 3순위: 그 외 최고 화질
            'format': 'bestvideo[height<=1080]+bestaudio/best[height<=1080]/best',
            'outtmpl': '%(title)s.%(ext)s',
            'merge_output_format': 'mp4', # 최종 결과를 mp4로 변환
        }
        
        try:
            self.progress_signal.emit("다운로드 및 변환 중... (시간이 걸릴 수 있습니다)")
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([self.url])
            self.progress_signal.emit("다운로드 완료!")
            self.finished_signal.emit()
        except Exception as e:
            self.progress_signal.emit(f"에러 발생: {str(e)}")

# --- 메인 윈도우 클래스 (UI는 기존과 동일) ---
class YoutubeApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Youtube Downloader (Full HD Support)")
        self.setGeometry(100, 100, 500, 600)
        self.initUI()
        self.video_info = None

    def initUI(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout()

        # 링크 입력
        input_layout = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("유튜브 링크 입력 (예: https://youtu.be/...)")
        self.search_btn = QPushButton("조회")
        self.search_btn.clicked.connect(self.search_video)
        input_layout.addWidget(self.url_input)
        input_layout.addWidget(self.search_btn)
        layout.addLayout(input_layout)

        # 정보 표시
        self.thumbnail_label = QLabel("썸네일 영역")
        self.thumbnail_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumbnail_label.setMinimumHeight(250)
        self.thumbnail_label.setStyleSheet("border: 1px solid #ccc; background-color: #f0f0f0;")
        layout.addWidget(self.thumbnail_label)

        self.title_label = QLabel("제목: -")
        self.title_label.setWordWrap(True)
        self.title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(self.title_label)

        info_layout = QHBoxLayout()
        self.view_count_label = QLabel("조회수: -")
        self.like_count_label = QLabel("좋아요: -")
        info_layout.addWidget(self.view_count_label)
        info_layout.addWidget(self.like_count_label)
        layout.addLayout(info_layout)

        layout.addStretch()
        self.status_label = QLabel("대기 중 (ffmpeg.exe 확인 필요)")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)

        self.download_btn = QPushButton("Full HD 다운로드")
        self.download_btn.setStyleSheet("background-color: #ff0000; color: white; font-weight: bold; padding: 10px;")
        self.download_btn.setEnabled(False)
        self.download_btn.clicked.connect(self.start_download)
        layout.addWidget(self.download_btn)

        central_widget.setLayout(layout)

    def search_video(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "경고", "링크를 입력해주세요.")
            return

        self.status_label.setText("정보 조회 중...")
        self.search_btn.setEnabled(False)
        QApplication.processEvents()

        try:
            ydl_opts = {'quiet': True}
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
            
            self.video_info = info
            self.update_ui_with_info(info)
            self.status_label.setText("조회 성공")
            self.download_btn.setEnabled(True)

        except Exception as e:
            QMessageBox.critical(self, "에러", f"정보 조회 실패: {str(e)}")
            self.status_label.setText("에러 발생")
        
        self.search_btn.setEnabled(True)

    def update_ui_with_info(self, info):
        title = info.get('title', '제목 없음')
        views = info.get('view_count', 0)
        likes = info.get('like_count', 0)
        likes_text = f"{likes:,}개" if likes else "비공개"

        self.title_label.setText(f"제목: {title}")
        self.view_count_label.setText(f"조회수: {views:,}회")
        self.like_count_label.setText(f"좋아요: {likes_text}")

        thumbnail_url = info.get('thumbnail')
        if thumbnail_url:
            try:
                image_data = requests.get(thumbnail_url).content
                pixmap = QPixmap()
                pixmap.loadFromData(image_data)
                self.thumbnail_label.setPixmap(pixmap.scaled(self.thumbnail_label.width(), self.thumbnail_label.height(), Qt.AspectRatioMode.KeepAspectRatio))
            except:
                self.thumbnail_label.setText("이미지 로드 실패")

    def start_download(self):
        if not self.video_info: return
        url = self.url_input.text().strip()
        self.download_btn.setEnabled(False)
        self.url_input.setEnabled(False)
        
        self.worker = DownloadThread(url)
        self.worker.progress_signal.connect(self.update_status)
        self.worker.finished_signal.connect(self.download_finished)
        self.worker.start()

    def update_status(self, msg):
        self.status_label.setText(msg)

    def download_finished(self):
        QMessageBox.information(self, "완료", "영상 다운로드 및 병합 완료!")
        self.download_btn.setEnabled(True)
        self.url_input.setEnabled(True)
        self.status_label.setText("대기 중")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = YoutubeApp()
    ex.show()
    sys.exit(app.exec())