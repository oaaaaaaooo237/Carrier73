from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QWidget, QScrollArea, QFrame)
from PyQt6.QtCore import Qt, QTimer, pyqtProperty, QPropertyAnimation, QRect, QPoint, QSize, QEasingCurve
from PyQt6.QtGui import QFont, QColor
from widgets import LCDNumberInput

class ScoreDialog(QDialog):
    def __init__(self, date_obj, current_data, main_window=None, start_rect=None, target_widget=None):
        super().__init__(main_window)
        self.date_obj = date_obj
        self.main_window = main_window
        # Fallback to start_rect if target_widget not provided (backward compatibility)
        self.start_rect = start_rect 
        self.target_widget = target_widget
        
        # Calculate initial start_rect if widget provided
        if self.target_widget:
             try:
                 gp = self.target_widget.mapToGlobal(QPoint(0,0))
                 self.start_rect = QRect(gp, self.target_widget.size())
             except:
                 pass

        self.base_score = 0
        if self.main_window:
             try:
                 self.base_score = self.main_window.sidebar.base_score_input.get_value()
             except:
                 self.base_score = 30
        
        self.transactions = [] 
        if current_data:
            self.load_data(current_data)
        
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        self.layout_target_size = QSize(900, 600)
        self.target_width = 900
        self.target_height = 600
        self.resize(self.target_width, self.target_height)
        
        self.setup_ui()
        self.update_total_display()
        
        self.anim = QPropertyAnimation(self, b"geometry")
        self.is_closing = False

    def get_current_target_rect(self):
        """Dynamically get the global rect of the target widget (CalendarCell)"""
        if self.target_widget:
            try:
                # If widget is still valid
                if self.target_widget.isVisible():
                    gp = self.target_widget.mapToGlobal(QPoint(0,0))
                    return QRect(gp, self.target_widget.size())
            except Exception:
                pass
        return self.start_rect

    def showEvent(self, event):
        use_anim = False
        duration = 0.3
        if self.main_window and hasattr(self.main_window, 'sidebar'):
            try:
                use_anim = self.main_window.sidebar.sw_anim.toggle.isChecked()
                duration = self.main_window.sidebar.dur_input.lcd.get_value() / 10.0
            except:
                pass
            
        start_geo = self.get_current_target_rect()
        
        if use_anim and start_geo:
            screen_geo = self.parent().geometry()
            if self.parent().window():
                screen_geo = self.parent().window().geometry()
                
            target_x = screen_geo.x() + (screen_geo.width() - self.target_width) // 2
            target_y = screen_geo.y() + (screen_geo.height() - self.target_height) // 2
            target_geo = QRect(target_x, target_y, self.target_width, self.target_height)
            
            self.anim.setDuration(int(duration * 1000))
            self.anim.setStartValue(start_geo)
            self.anim.setEndValue(target_geo)
            self.anim.setEasingCurve(QEasingCurve.Type.OutBack) 
            
            self.setGeometry(start_geo)
            self.anim.start()
        else:
             if self.parent():
                 screen_geo = self.parent().geometry()
                 if self.parent().window(): screen_geo = self.parent().window().geometry()
                 target_x = screen_geo.x() + (screen_geo.width() - self.target_width) // 2
                 target_y = screen_geo.y() + (screen_geo.height() - self.target_height) // 2
                 self.move(target_x, target_y)
             
        super().showEvent(event)

    def close_animated(self, result_code):
        use_anim = False
        duration = 0.3
        try:
            use_anim = self.main_window.sidebar.sw_anim.toggle.isChecked()
            duration = self.main_window.sidebar.dur_input.lcd.get_value() / 10.0
        except:
            pass
            
        final_rect = self.get_current_target_rect()

        if use_anim and final_rect and not self.is_closing:
            self.is_closing = True
            
            self.anim.setDuration(int(duration * 1000))
            self.anim.setStartValue(self.geometry())
            self.anim.setEndValue(final_rect)
            # Use InBack for closing effect
            self.anim.setEasingCurve(QEasingCurve.Type.InBack)
            self.anim.finished.connect(lambda: self.finish_close(result_code))
            self.anim.start()
        else:
            self.finish_close(result_code)
            
    def finish_close(self, result_code):
        self.done(result_code)

    def accept(self):
        self.close_animated(QDialog.DialogCode.Accepted)
        
    def reject(self):
        self.close_animated(QDialog.DialogCode.Rejected)

    def setup_ui(self):
        self.main_frame = QFrame(self)
        self.main_frame.setObjectName("DialogFrame")
        self.main_frame.setStyleSheet("""
            #DialogFrame {
                background-color: #f7f9f9;
                border: 2px solid #bdc3c7;
                border-radius: 24px;
            }
        """)
        
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(self.main_frame)
        
        content_layout = QHBoxLayout(self.main_frame)
        content_layout.setContentsMargins(30, 30, 30, 30)
        content_layout.setSpacing(30)
        
        # --- LEFT PANEL ---
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)
        
        date_lbl = QLabel(f"{self.date_obj.year}年{self.date_obj.month}月{self.date_obj.day}日")
        date_lbl.setFont(QFont("Microsoft YaHei", 20, QFont.Weight.Bold))
        date_lbl.setStyleSheet("color: #2c3e50;")
        left_layout.addWidget(date_lbl, alignment=Qt.AlignmentFlag.AlignCenter)
        
        self.lbl_base = QLabel(f"基础分: {self.base_score}")
        self.lbl_base.setFont(QFont("Microsoft YaHei", 12)) 
        self.lbl_base.setStyleSheet("color: #7f8c8d;")
        left_layout.addWidget(self.lbl_base)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background-color: transparent; border: none;")
        self.history_container = QWidget()
        self.history_layout = QVBoxLayout(self.history_container)
        self.history_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.history_layout.setSpacing(8)
        scroll.setWidget(self.history_container)
        
        left_layout.addWidget(scroll)
        
        self.lbl_total = QLabel("总分: 30")
        self.lbl_total.setFont(QFont("Comic Sans MS", 36, QFont.Weight.Bold))
        self.lbl_total.setStyleSheet("color: #e67e22;")
        left_layout.addWidget(self.lbl_total, alignment=Qt.AlignmentFlag.AlignRight)
        
        content_layout.addWidget(left_panel, stretch=2)
        
        line = QFrame()
        line.setFrameShape(QFrame.Shape.VLine)
        line.setStyleSheet("color: #ecf0f1;")
        content_layout.addWidget(line)
        
        # --- RIGHT PANEL ---
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setSpacing(20)
        
        self.add_action_btn("出色的表现 (+5)", "出色的表现", 5, right_layout, "#2ecc71")
        self.add_action_btn("卓越的成就 (+10)", "卓越的成就", 10, right_layout, "#27ae60")
        
        grp_custom = QVBoxLayout()
        grp_custom.setSpacing(5)
        lbl_c = QLabel("单独奖励")
        lbl_c.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold)) 
        self.lcd_bonus = LCDNumberInput(value=0, max_val=999)
        btn_add_bonus = QPushButton("添加奖励")
        btn_add_bonus.clicked.connect(lambda: self.add_custom_transaction("单独奖励", self.lcd_bonus.get_value(), 1))
        self.style_action_btn(btn_add_bonus, "#f1c40f")
        
        row_c = QHBoxLayout()
        row_c.addWidget(self.lcd_bonus)
        row_c.addWidget(btn_add_bonus)
        grp_custom.addWidget(lbl_c)
        grp_custom.addLayout(row_c)
        right_layout.addLayout(grp_custom)
        
        right_layout.addSpacing(10)
        
        grp_deduct = QVBoxLayout()
        grp_deduct.setSpacing(5)
        lbl_d = QLabel("游戏时间 (-1分/分钟)")
        lbl_d.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold)) 
        self.lcd_game = LCDNumberInput(value=0, max_val=999)
        btn_add_game = QPushButton("扣除")
        btn_add_game.clicked.connect(lambda: self.add_custom_transaction("游戏时间", self.lcd_game.get_value(), -1))
        self.style_action_btn(btn_add_game, "#e74c3c")
        
        row_d = QHBoxLayout()
        row_d.addWidget(self.lcd_game)
        row_d.addWidget(btn_add_game)
        grp_deduct.addWidget(lbl_d)
        grp_deduct.addLayout(row_d)
        right_layout.addLayout(grp_deduct)
        
        grp_other = QVBoxLayout()
        grp_other.setSpacing(5)
        lbl_o = QLabel("其他减分")
        lbl_o.setFont(QFont("Microsoft YaHei", 12, QFont.Weight.Bold)) 
        self.lcd_other = LCDNumberInput(value=0, max_val=999)
        btn_add_other = QPushButton("扣除")
        btn_add_other.clicked.connect(lambda: self.add_custom_transaction("其他减分", self.lcd_other.get_value(), -1))
        self.style_action_btn(btn_add_other, "#c0392b")
        
        row_o = QHBoxLayout()
        row_o.addWidget(self.lcd_other)
        row_o.addWidget(btn_add_other)
        grp_other.addWidget(lbl_o)
        grp_other.addLayout(row_o)
        right_layout.addLayout(grp_other)
        
        right_layout.addStretch()
        
        hbox_btns = QHBoxLayout()
        btn_cancel = QPushButton("取消")
        btn_cancel.setFixedSize(100, 40)
        btn_cancel.clicked.connect(self.reject)
        btn_cancel.setStyleSheet("""
             QPushButton { background: white; border: 2px solid #bdc3c7; border-radius: 20px; color: #7f8c8d; font-weight: bold; font-family: 'Microsoft YaHei'; }
             QPushButton:hover { background: #ecf0f1; }
        """)
        
        btn_ok = QPushButton("确定")
        btn_ok.setFixedSize(120, 40)
        btn_ok.clicked.connect(self.accept)
        btn_ok.setStyleSheet("""
             QPushButton { background: #34495e; border: none; border-radius: 20px; color: white; font-weight: bold; font-family: 'Microsoft YaHei'; }
             QPushButton:hover { background: #2c3e50; }
        """)
        
        hbox_btns.addWidget(btn_cancel)
        hbox_btns.addSpacing(10)
        hbox_btns.addWidget(btn_ok)
        right_layout.addLayout(hbox_btns)
        
        content_layout.addWidget(right_panel, stretch=3)

    def style_action_btn(self, btn, color):
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {color}; border-radius: 8px; border-bottom: 3px solid rgba(0,0,0,0.2);
                color: white; font-weight: bold; padding: 6px; font-family: 'Microsoft YaHei';
            }}
            QPushButton:hover {{ margin-top: 1px; border-bottom-width: 2px; }}
            QPushButton:pressed {{ margin-top: 3px; border-bottom-width: 0px; }}
        """)
        
    def add_action_btn(self, text, label, value, layout, color):
        btn = QPushButton(text)
        self.style_action_btn(btn, color)
        btn.clicked.connect(lambda: self.add_transaction(label, value))
        layout.addWidget(btn)

    def add_transaction(self, label, value):
        self.transactions.append({'label': label, 'value': value})
        self.refresh_history_ui()
        self.update_total_display()
        
    def add_custom_transaction(self, label_prefix, amount, multiplier):
        if amount <= 0: return
        final_val = amount * multiplier
        label = f"{label_prefix} ({amount})"
        self.add_transaction(label, final_val)
        
    def remove_transaction(self, index):
        if 0 <= index < len(self.transactions):
            self.transactions.pop(index)
            self.refresh_history_ui()
            self.update_total_display()
            
    def refresh_history_ui(self):
        while self.history_layout.count():
            item = self.history_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
                
        for i, trans in enumerate(self.transactions):
            row = QWidget()
            hbox = QHBoxLayout(row)
            hbox.setContentsMargins(10, 5, 10, 5)
            
            lbl = QLabel(f"{trans['label']}")
            lbl.setFont(QFont("Microsoft YaHei", 10)) 
            
            val_str = f"+{trans['value']}" if trans['value'] > 0 else str(trans['value'])
            val_lbl = QLabel(val_str)
            val_lbl.setFont(QFont("Comic Sans MS", 12, QFont.Weight.Bold))
            val_lbl.setStyleSheet("color: #27ae60;" if trans['value'] > 0 else "color: #c0392b;")
            
            btn_del = QPushButton("×")
            btn_del.setFixedSize(20, 20)
            btn_del.setStyleSheet("background: transparent; color: #95a5a6; font-weight: bold; border: none;")
            btn_del.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_del.clicked.connect(lambda _, idx=i: self.remove_transaction(idx))
            
            hbox.addWidget(lbl)
            hbox.addStretch()
            hbox.addWidget(val_lbl)
            hbox.addWidget(btn_del)
            
            row.setStyleSheet("background-color: white; border-radius: 6px;")
            self.history_layout.addWidget(row)
            
    def update_total_display(self):
        total = self.base_score + sum(t['value'] for t in self.transactions)
        self.lbl_total.setText(f"总分: {total}")
        
    def load_data(self, data):
        details = data.get('details', [])
        if isinstance(details, list):
            self.transactions = details
        self.refresh_history_ui()
        self.update_total_display()
        
    def get_result(self):
        total = self.base_score + sum(t['value'] for t in self.transactions)
        return total, self.transactions
