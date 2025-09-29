import sys
import os
import threading
import time
import datetime
import pyautogui
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QFileDialog, QMessageBox,
    QSlider, QLabel, QProgressBar, QHBoxLayout, QLineEdit, QComboBox
)
from PyQt5.QtCore import Qt, pyqtSignal
from macro_recorder import MacroRecorder
from macro_player import MacroPlayer
from PyQt5.QtWidgets import QDialog, QTextEdit, QPushButton, QVBoxLayout
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QFileDialog, QMessageBox,
    QSlider, QLabel, QProgressBar, QHBoxLayout, QLineEdit, QComboBox, QListWidget
)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer

class MacroTool(QWidget):
    update_progress_signal = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.recorder = MacroRecorder()
        self.player = MacroPlayer()
        self.clicking = False
        self.click_thread = None
        self.playing = False
        self.play_thread = None
        self.init_ui()

        self.update_progress_signal.connect(self.progress_bar_set_value)

        # == 在 __init__ 裡加排程列表變數
        self.schedules = []
        self.schedule_timer = QTimer()
        self.schedule_timer.timeout.connect(self.check_schedules)
        self.schedule_timer.start(10000)  # 每 10 秒檢查排程

    def init_ui(self):
        self.setWindowTitle("滑鼠/鍵盤 工具 V4版")
        main_layout = QVBoxLayout()


        # 錄巨集區塊
        self.btn_start_record = QPushButton("開始錄製 (F9)")
        self.btn_stop_record = QPushButton("停止錄製 (F10)")
        self.btn_play_macro = QPushButton("播放錄製檔案 (F11)")
        self.btn_stop_macro = QPushButton("停止播放 (F12)")
        self.btn_save_macro = QPushButton("儲存錄製檔案")
        self.btn_load_macro = QPushButton("讀取錄製檔案")

        self.btn_start_record.clicked.connect(self.start_recording)
        self.btn_stop_record.clicked.connect(self.stop_recording)
        self.btn_play_macro.clicked.connect(self.play_macro)
        self.btn_stop_macro.clicked.connect(self.stop_macro)
        self.btn_save_macro.clicked.connect(self.save_macro)
        self.btn_load_macro.clicked.connect(self.load_macro)

        main_layout.addWidget(QLabel("📜 錄巨集功能"))

        # 檔案名稱狀態列
        self.file_label = QLabel("錄製檔案：未載入")
        self.file_label.setAlignment(Qt.AlignLeft)
        # self.file_label.setStyleSheet("padding-left: 8px;")  # 加左邊 8px padding
        main_layout.addWidget(self.file_label)

        main_layout.addWidget(self.btn_start_record)
        main_layout.addWidget(self.btn_stop_record)
        main_layout.addWidget(self.btn_play_macro)
        main_layout.addWidget(self.btn_stop_macro)
        main_layout.addWidget(self.btn_save_macro)
        main_layout.addWidget(self.btn_load_macro)

        self.btn_edit_macro = QPushButton("編輯巨集檔案")
        self.btn_edit_macro.clicked.connect(self.edit_macro)
        main_layout.addWidget(self.btn_edit_macro)

        

        # 播放速度控制
        speed_layout = QHBoxLayout()
        speed_label = QLabel("播放速度:")
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setMinimum(50)
        self.speed_slider.setMaximum(500)
        self.speed_slider.setValue(100)
        self.speed_slider.setTickInterval(10)
        self.speed_slider.valueChanged.connect(self.speed_changed)
        self.speed_value_label = QLabel("3.00x")

        speed_layout.addWidget(speed_label)
        speed_layout.addWidget(self.speed_slider)
        speed_layout.addWidget(self.speed_value_label)
        main_layout.addLayout(speed_layout)

        # 播放進度條
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        main_layout.addWidget(self.progress_bar)

        # == 在 init_ui() 最下方 加排程 UI 區塊
        main_layout.addWidget(QLabel("⏰ 排程播放"))

        schedule_input_layout = QHBoxLayout()
        schedule_input_layout.addWidget(QLabel("時間 (HH:MM)："))
        self.schedule_time_input = QLineEdit("12:00")
        schedule_input_layout.addWidget(self.schedule_time_input)

        self.schedule_add_btn = QPushButton("新增排程")
        self.schedule_add_btn.clicked.connect(self.add_schedule)
        schedule_input_layout.addWidget(self.schedule_add_btn)
        main_layout.addLayout(schedule_input_layout)

        # 顯示排程列表
        self.schedule_list = QListWidget()
        main_layout.addWidget(self.schedule_list)

        self.schedule_remove_btn = QPushButton("移除選取排程")
        self.schedule_remove_btn.clicked.connect(self.remove_schedule)
        main_layout.addWidget(self.schedule_remove_btn)

        # === 連點器區塊 ===
        main_layout.addWidget(QLabel("🖱️ 滑鼠連點器(別設定太快，電腦硬體太差可能會當機)"))

        click_ctrl_layout = QHBoxLayout()
        click_ctrl_layout.addWidget(QLabel("按鍵："))

        self.click_button_select = QComboBox()
        self.click_button_select.addItems(["左鍵", "右鍵"])
        click_ctrl_layout.addWidget(self.click_button_select)

        click_ctrl_layout.addWidget(QLabel("每秒次數 (1~50)："))
        self.click_rate_input = QLineEdit("1")
        click_ctrl_layout.addWidget(self.click_rate_input)

        main_layout.addLayout(click_ctrl_layout)

        # 連點開始 / 停止 按鈕
        self.btn_start_click = QPushButton("開始連點(F6)")
        self.btn_stop_click = QPushButton("停止連點(F7)")
        self.btn_start_click.clicked.connect(self.start_clicking)
        self.btn_stop_click.clicked.connect(self.stop_clicking)
        main_layout.addWidget(self.btn_start_click)
        main_layout.addWidget(self.btn_stop_click)

        # 狀態列
        self.status_label = QLabel("狀態：待機")
        self.status_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.status_label)

        self.setLayout(main_layout)
        self.resize(400, 550)
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)  # 總是顯示最上層

        

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_F9:
            self.start_recording()
        elif event.key() == Qt.Key_F10:
            self.stop_recording()
        elif event.key() == Qt.Key_F11:
            self.play_macro()
        elif event.key() == Qt.Key_F12:
            self.stop_macro()
        elif event.key() == Qt.Key_F6:
            self.start_clicking()
        elif event.key() == Qt.Key_F7:
            self.stop_clicking()

    def start_recording(self):
        self.recorder.start()
        self.status_label.setText("狀態：錄製中 (F10 停止)")

    def stop_recording(self):
        self.recorder.stop()
        self.status_label.setText("狀態：錄製完成")

    def play_macro(self):
        if self.playing:
            self.status_label.setText("狀態：已在播放中")
            return

        def run_play():
            def update_progress(p):
                self.update_progress_signal.emit(int(p * 100))

            self.update_progress_signal.emit(0)
            self.player.set_speed(self.speed_slider.value() / 100)
            self.playing = True
            self.status_label.setText("狀態：播放中 (F12 停止)")
            self.player.play(progress_callback=update_progress, stop_flag=lambda: not self.playing)
            self.playing = False
            self.update_progress_signal.emit(100)
            self.status_label.setText("狀態：播放完成")

        self.play_thread = threading.Thread(target=run_play)
        self.play_thread.start()

    def stop_macro(self):
        if self.playing:
            self.playing = False
            if self.play_thread:
                self.play_thread.join()
            self.status_label.setText("狀態：播放已停止")
        else:
            self.status_label.setText("狀態：沒有播放中")

    def save_macro(self):
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        default_name = f"macro_{timestamp}.json"
        save_path, _ = QFileDialog.getSaveFileName(self, "儲存巨集", os.path.join("巨集", default_name), "JSON Files (*.json)")
        if save_path:
            self.recorder.save(save_path)
            filename = os.path.basename(save_path)
            self.file_label.setText(f"檔案：{filename}")
            self.status_label.setText(f"狀態：巨集已儲存")

    def load_macro(self):
        load_path, _ = QFileDialog.getOpenFileName(self, "讀取巨集", "巨集", "JSON Files (*.json)")
        if load_path:
            self.player.load(load_path)
            filename = os.path.basename(load_path)
            self.file_label.setText(f"檔案：{filename}")
            self.status_label.setText(f"狀態：讀取完成")

    def speed_changed(self):
        val = self.speed_slider.value() / 100
        self.speed_value_label.setText(f"{val:.2f}x")

    def edit_macro(self):
        load_path, _ = QFileDialog.getOpenFileName(self, "選擇要編輯的巨集", "巨集", "JSON Files (*.json)")
        if load_path:
            editor = MacroEditorDialog(load_path)
            editor.exec_()

    # === 連點器功能 ===
    def click_loop(self, button_name, cps):
        delay = 1.0 / cps
        while self.clicking:
            pyautogui.click(button=button_name)
            time.sleep(delay)

    def start_clicking(self):
        try:
            cps = float(self.click_rate_input.text())
            if cps < 1: cps = 1
            if cps > 50: cps = 50
        except ValueError:
            self.status_label.setText("狀態：請輸入有效的數字！")
            return

        button_map = {
            "左鍵": "left",
            "右鍵": "right"
        }
        button_name = button_map[self.click_button_select.currentText()]

        self.clicking = True
        self.click_thread = threading.Thread(target=self.click_loop, args=(button_name, cps))
        self.click_thread.start()
        self.status_label.setText(f"狀態：連點中 ({self.click_button_select.currentText()} 每秒 {cps} 次) (F7 停止)")

    def stop_clicking(self):
        if self.clicking:
            self.clicking = False
            if self.click_thread:
                self.click_thread.join()
            self.status_label.setText("狀態：連點已停止")
        else:
            self.status_label.setText("狀態：目前沒有連點中")

    def progress_bar_set_value(self, val):
        self.progress_bar.setValue(val)

    # == 加入函式
    def add_schedule(self):
        time_str = self.schedule_time_input.text().strip()
        macro_path, _ = QFileDialog.getOpenFileName(self, "選取巨集檔", "巨集", "JSON Files (*.json)")
        if macro_path:
            self.schedules.append({"time": time_str, "macro": macro_path})
            self.schedule_list.addItem(f"{time_str} → {os.path.basename(macro_path)}")
            self.status_label.setText(f"狀態：已新增排程 {time_str}")

    def remove_schedule(self):
        selected_row = self.schedule_list.currentRow()
        if selected_row >= 0:
            self.schedules.pop(selected_row)
            self.schedule_list.takeItem(selected_row)
            self.status_label.setText("狀態：已移除排程")

    def check_schedules(self):
        now = datetime.datetime.now().strftime("%H:%M")
        for schedule in self.schedules:
            if schedule["time"] == now:
                if not self.playing:  # 避免重複播放
                    self.player.load(schedule["macro"])
                    self.status_label.setText(f"狀態：排程播放 {schedule['macro']}")
                    self.play_macro()

class MacroEditorDialog(QDialog):
    def __init__(self, file_path):
        super().__init__()
        self.file_path = file_path
        self.setWindowTitle(f"編輯巨集 - {os.path.basename(file_path)}")
        self.resize(600, 500)

        layout = QVBoxLayout()

        self.text_edit = QTextEdit()
        with open(file_path, 'r', encoding='utf-8') as f:
            self.text_edit.setPlainText(f.read())
        layout.addWidget(self.text_edit)

        self.btn_save = QPushButton("儲存修改")
        self.btn_save.clicked.connect(self.save_file)
        layout.addWidget(self.btn_save)

        self.setLayout(layout)

    def save_file(self):
        with open(self.file_path, 'w', encoding='utf-8') as f:
            f.write(self.text_edit.toPlainText())
        QMessageBox.information(self, "完成", "已儲存檔案")
        self.close()



if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MacroTool()
    window.show()
    sys.exit(app.exec_())
