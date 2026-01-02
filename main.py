import sys
import os
import logging

# Setup logging
if getattr(sys, 'frozen', False):
    application_path = os.path.dirname(sys.executable)
else:
    application_path = os.path.dirname(os.path.abspath(__file__))

log_file = os.path.join(application_path, 'jasper_debug.log')
logging.basicConfig(filename=log_file, level=logging.DEBUG, 
                    format='%(asctime)s - %(levelname)s - %(message)s')

def exception_hook(exctype, value, tb):
    logging.error("Uncaught exception:", exc_info=(exctype, value, tb))
    sys.__excepthook__(exctype, value, tb)

sys.excepthook = exception_hook

import calendar
from datetime import date
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QGridLayout, 
                             QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFrame)
from PyQt6.QtCore import Qt, QSettings, QPoint, QRect, QSize
from PyQt6.QtGui import QIcon, QFont

import winreg as reg

try:
    from database import ScoreManager
    from utils import CalendarHelper
    from widgets import CalendarCell, Sidebar, LCDNumberInput
    from dialogs import ScoreDialog
except ImportError as e:
    logging.critical(f"Import Error: {e}")
    raise e

APP_NAME = "JasperScoreBoard"

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.abspath(__file__))

    return os.path.join(base_path, relative_path)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Jasper's Score Board v2.1")
        
        icon_path = resource_path("app.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
        else:
            logging.warning(f"Icon not found at: {icon_path}")
            
        self.resize(1180, 760)
        
        # Frameless Window Logic
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        self.old_pos = None
        self.last_selected_date = None

        self.db = ScoreManager()
        self.current_date = date.today()
        self.current_year = self.current_date.year
        self.current_month = self.current_date.month
        
        self.setup_ui()
        self.load_settings()
        self.refresh_calendar()
        self.refresh_stats_all()

    def setup_ui(self):
        # Global Font & Style
        font = QFont("Comic Sans MS", 10)
        font.setStyleHint(QFont.StyleHint.SansSerif)
        QApplication.setFont(font)
        
        self.setStyleSheet("""
            QMainWindow {
                background-color: transparent; 
            }
            QWidget {
                font-family: "Comic Sans MS", "Microsoft YaHei", "Segoe UI";
            }
            QToolTip { 
                font-family: "Microsoft YaHei"; 
            }
        """)

        central_widget = QWidget()
        central_widget.setObjectName("CentralWidget")
        central_widget.setStyleSheet("""
            #CentralWidget {
                background-color: #f0f2f5;
                border-radius: 20px;
                border: 2px solid #dcdcdc;
            }
        """)
        self.setCentralWidget(central_widget)
        
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 1. Sidebar
        self.sidebar = Sidebar()
        main_layout.addWidget(self.sidebar)
        
        # Connect Settings Signals
        self.sidebar.sw_topmost.toggle.toggled.connect(self.on_topmost_toggled)
        self.sidebar.sw_autorun.toggle.toggled.connect(self.on_autorun_toggled)
        self.sidebar.sw_anim.toggle.toggled.connect(self.on_anim_toggled)
        self.sidebar.dur_input.valueChanged.connect(self.on_dur_changed)
        self.sidebar.base_score_input.valueChanged.connect(self.on_base_score_changed) 
        
        # 2. Board Area (Right Side)
        board_area = QWidget()
        board_area.setStyleSheet("background-color: transparent;") 
        board_area_layout = QVBoxLayout(board_area)
        board_area_layout.setContentsMargins(10, 10, 20, 20)
        
        # The Card Container
        self.board_container = QWidget()
        self.board_container.setObjectName("BoardContainer")
        self.board_container.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.board_container.setStyleSheet("""
            #BoardContainer {
                background-color: #FFFFFF;
                border-radius: 24px;
                border: 1px solid #E0E0E0;
            }
        """)
        
        board_layout = QVBoxLayout(self.board_container)
        board_layout.setContentsMargins(30, 20, 30, 30)
        
        # --- HEADER (v2.1.1) ---
        # Increased height and top margin to move everything down
        header_wrapper = QWidget()
        header_wrapper.setFixedHeight(150)  # Increased to 150px for 80px font
        header_layout = QHBoxLayout(header_wrapper)
        header_layout.setContentsMargins(0, 0, 0, 0) # Removed top margin to keep controls at top
        
        # Right Controls Calculation
        controls_width = 80 
        
        # 1. Left Spacer (matches controls width)
        left_spacer = QFrame()
        left_spacer.setFixedWidth(controls_width)
        left_spacer.setStyleSheet("background: transparent;")
        header_layout.addWidget(left_spacer)
        
        header_layout.addStretch()
        
        # 2. Centered Inputs - Large Mode
        self.input_year = LCDNumberInput(value=self.current_year, min_val=1900, max_val=2100, large=True)
        self.input_year.valueChanged.connect(self.on_year_changed)
        
        self.input_month = LCDNumberInput(value=self.current_month, min_val=1, max_val=12, large=True)
        self.input_month.valueChanged.connect(self.on_month_changed)
        
        # Explicitly Center Inputs Vertically and Horizontally in the Header
        header_layout.addWidget(self.input_year, alignment=Qt.AlignmentFlag.AlignCenter)
        header_layout.addSpacing(40)  # More spacing for larger inputs
        header_layout.addWidget(self.input_month, alignment=Qt.AlignmentFlag.AlignCenter)
        
        header_layout.addStretch()
        
        # 3. Right Controls
        controls_container = QWidget()
        controls_container.setFixedWidth(controls_width)
        controls_layout = QHBoxLayout(controls_container)
        controls_layout.setContentsMargins(0, 10, 10, 0) # Small margin for top-right aesthetic
        controls_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight) # Top Right
        
        btn_min = QPushButton("-")
        btn_min.setFixedSize(30, 30)
        btn_min.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_min.clicked.connect(self.showMinimized)
        btn_min.setStyleSheet("""
            QPushButton {
                background-color: #f1c40f; border-radius: 15px; border: 2px solid #f39c12;
                color: white; font-weight: bold; font-size: 16px; padding-bottom: 3px;
                font-family: "Comic Sans MS";
            }
            QPushButton:hover { background-color: #f39c12; }
        """)
        
        btn_close = QPushButton("×")
        btn_close.setFixedSize(30, 30)
        btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_close.clicked.connect(self.close)
        btn_close.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c; border-radius: 15px; border: 2px solid #c0392b;
                color: white; font-weight: bold; font-size: 18px; padding-bottom: 3px;
                font-family: "Comic Sans MS";
            }
            QPushButton:hover { background-color: #c0392b; }
        """)
        
        controls_layout.addWidget(btn_min)
        controls_layout.addSpacing(10)
        controls_layout.addWidget(btn_close)
        
        header_layout.addWidget(controls_container)
        
        board_layout.addWidget(header_wrapper) 
        # board_layout.addSpacing(20) # Removed to reduce gap per user feedback (Header has 150px height)
        
        # Weekday Headers - Localized
        week_layout = QHBoxLayout()
        weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        
        for i, wd in enumerate(weekdays):
            lbl = QLabel(wd)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setFont(QFont("Microsoft YaHei", 10, QFont.Weight.Bold)) 
            if i >= 5: 
                lbl.setStyleSheet("color: #e67e22") 
            else:
                lbl.setStyleSheet("color: #95a5a6")
            week_layout.addWidget(lbl)
        
        board_layout.addLayout(week_layout)
        board_layout.addSpacing(10)
        
        # Calendar Grid
        self.grid_layout = QGridLayout()
        board_layout.addLayout(self.grid_layout)
        # board_layout.setStretch(3, 1) # Removed to prevent grid from stretching and pushing header up
        board_layout.addStretch() # Add stretch at the end to push content to top and empty space to bottom
        
        board_area_layout.addWidget(self.board_container)
        main_layout.addWidget(board_area)
        

    # --- Settings & Logic (Same as before) ---
    def load_settings(self):
        settings = QSettings("GaryTTL", "JasperScoreBoard")
        try:
            # Topmost
            topmost = settings.value("topmost", False, type=bool)
            self.sidebar.sw_topmost.toggle.setCheckedNoSignal(topmost)
            self.set_topmost(topmost)
            
            # Autorun
            autorun = self.check_autorun()
            self.sidebar.sw_autorun.toggle.setCheckedNoSignal(autorun)
            
            # Animation
            anim = settings.value("animation_enabled", True, type=bool)
            self.sidebar.sw_anim.toggle.setCheckedNoSignal(anim)
            
            # Duration
            dur = settings.value("animation_duration", 0.3, type=float)
            self.sidebar.dur_input.set_duration(dur)
            
            # Base Score
            base = settings.value("base_score", 30, type=int)
            self.sidebar.base_score_input.set_value(base)
            
        except Exception as e:
            logging.error(f"Error loading settings: {e}")

    def on_topmost_toggled(self, checked):
        self.set_topmost(checked)
        settings = QSettings("GaryTTL", "JasperScoreBoard")
        settings.setValue("topmost", checked)
        
    def on_anim_toggled(self, checked):
        settings = QSettings("GaryTTL", "JasperScoreBoard")
        settings.setValue("animation_enabled", checked)
        
    def on_dur_changed(self, val):
        settings = QSettings("GaryTTL", "JasperScoreBoard")
        settings.setValue("animation_duration", val)
        
    def on_base_score_changed(self, val):
        settings = QSettings("GaryTTL", "JasperScoreBoard")
        settings.setValue("base_score", val)

    def set_topmost(self, checked):
        if checked:
            self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        else:
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowStaysOnTopHint)
        self.show() 

    def on_autorun_toggled(self, checked):
        self.set_autorun(checked)

    def check_autorun(self):
        try:
            key = reg.OpenKey(reg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, reg.KEY_READ)
            value, _ = reg.QueryValueEx(key, APP_NAME)
            reg.CloseKey(key)
            return True
        except WindowsError:
            return False

    def set_autorun(self, enable):
        exe_path = sys.executable
        if not getattr(sys, 'frozen', False):
            # logging.info("AutoRun logic requested in dev mode. Skipping registry write.")
            return

        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        try:
            key = reg.OpenKey(reg.HKEY_CURRENT_USER, key_path, 0, reg.KEY_WRITE)
            if enable:
                reg.SetValueEx(key, APP_NAME, 0, reg.REG_SZ, f'"{exe_path}"')
            else:
                try:
                    reg.DeleteValue(key, APP_NAME)
                except WindowsError:
                    pass
            reg.CloseKey(key)
        except Exception as e:
            logging.error(f"Failed to set registry: {e}")

    def _calculate_stats(self, data_map):
        total_net = 0
        total_loss = 0
        
        for date_str, info in data_map.items():
            score = info['score']
            details = info['details']
            
            total_net += score
            
            # Calculate Loss from details (Sum of negative items)
            day_loss = 0
            if isinstance(details, list):
                for item in details:
                    val = item.get('value', 0)
                    if val < 0:
                        day_loss += val
            elif isinstance(details, dict):
                # Legacy support
                d1 = details.get('game_minutes', 0)
                d2 = details.get('other_sub', 0)
                # Assuming these were stored as raw values, check if negative
                if d1 < 0: day_loss += d1
                if d2 < 0: day_loss += d2
            
            total_loss += abs(day_loss)
            
        total_gain = total_net + total_loss
        return total_gain, total_loss, total_net

    def refresh_stats_all(self):
        # Month Stats
        month_data = self.db.get_month_details(self.current_year, self.current_month)
        m_gain, m_loss, m_net = self._calculate_stats(month_data)
        self.sidebar.stat_month.set_values(m_gain, m_loss, m_net)
        
        # Year Stats
        start_of_year = date(self.current_year, 1, 1)
        end_of_year = date(self.current_year, 12, 31)
        year_data = self.db.get_range_details(start_of_year, end_of_year)
        y_gain, y_loss, y_net = self._calculate_stats(year_data)
        self.sidebar.stat_year.set_values(y_gain, y_loss, y_net)
        
        # Ensure Week Stats is also updated if we have a selected date
        if self.last_selected_date:
            self.update_week_stat(self.last_selected_date)

    def update_week_stat(self, selected_date):
        start_date, end_date = CalendarHelper.get_week_range(selected_date)
        week_data = self.db.get_range_details(start_date, end_date)
        
        # If no data for this week, hide the week stat
        if not week_data:
            self.sidebar.stat_week.setVisible(False)
        else:
            w_gain, w_loss, w_net = self._calculate_stats(week_data)
            self.sidebar.stat_week.set_values(w_gain, w_loss, w_net)
            self.sidebar.stat_week.setVisible(True)

    def on_year_changed(self, val):
        self.current_year = val
        self.refresh_calendar()
        self.refresh_stats_all()

    def on_month_changed(self, val):
        self.current_month = val
        self.refresh_calendar()
        self.refresh_stats_all()

    def refresh_calendar(self):
        if self.input_year.get_value() != self.current_year:
             self.input_year.set_value(self.current_year)
        if self.input_month.get_value() != self.current_month:
             self.input_month.set_value(self.current_month)

        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        QApplication.processEvents()

        scores_data = self.db.get_month_scores(self.current_year, self.current_month)
        monthly_max = max(scores_data.values()) if scores_data else -9999
        
        cal = calendar.Calendar(firstweekday=0) 
        try:
            weeks = cal.monthdatescalendar(self.current_year, self.current_month)
        except Exception as e:
            logging.error(f"Calendar Generation Error: {e}")
            return 
        
        weekly_champions = set()
        for week in weeks:
            week_scores = {}
            for day in week:
                 s_data = self.db.get_score(day)
                 if s_data: week_scores[day] = s_data['score']
            if week_scores:
                w_max = max(week_scores.values())
                for d, s in week_scores.items():
                    if s == w_max: weekly_champions.add(d)

        row = 0
        for week in weeks:
            col = 0
            for day in week:
                is_current_month = (day.month == self.current_month)
                
                score_info = self.db.get_score(day)
                score = score_info['score'] if score_info else None
                
                lunar = CalendarHelper.get_lunar_date_string(day)
                holiday = CalendarHelper.get_holiday_status(day)
                
                is_w_cham = (day in weekly_champions)
                is_m_cham = (is_current_month and score == monthly_max and monthly_max > -9999)
                
                cell = CalendarCell(day)
                cell.set_data(score, lunar, holiday, is_w_cham, is_m_cham)
                cell.clicked.connect(self.on_cell_clicked)
                
                if not is_current_month:
                    cell.setDisabled(False) 
                
                self.grid_layout.addWidget(cell, row, col)
                col += 1
            row += 1

    def on_cell_clicked(self, date_obj):
        sender = self.sender()
        
        self.last_selected_date = date_obj
        self.update_week_stat(date_obj)
        
        current_data = self.db.get_score(date_obj)
        dialog = ScoreDialog(date_obj, current_data, self, target_widget=sender) 
        
        self.update_week_stat(date_obj)
        
        if dialog.exec():
            score, details = dialog.get_result()
            self.db.add_or_update_score(date_obj, score, details)
            self.refresh_calendar()
            self.refresh_stats_all() 

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.old_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if self.old_pos:
            delta = event.globalPosition().toPoint() - self.old_pos
            self.move(self.pos() + delta)
            self.old_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        self.old_pos = None 

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
