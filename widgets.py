from datetime import date
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QHBoxLayout, QPushButton, QFrame, QLineEdit, QSizePolicy)
from PyQt6.QtCore import Qt, QRectF, pyqtSignal, QPropertyAnimation, pyqtProperty, QPoint
from PyQt6.QtGui import QPainter, QColor, QPen, QFont, QPainterPath, QLinearGradient

# --- LCD Number Input (Editable) - Supports Compact, Normal, and Large modes ---
class LCDNumberInput(QWidget):
    valueChanged = pyqtSignal(int)

    def __init__(self, value=0, min_val=0, max_val=999, compact=False, large=False, parent=None):
        super().__init__(parent)
        self.value = value
        self.min_val = min_val
        self.max_val = max_val
        self.is_float = False 
        self.compact = compact 
        self.large = large
        
        self.setup_ui()

    def setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        spacing = 2 if self.compact else (12 if self.large else 8)
        layout.setSpacing(spacing)
        
        # Determine Size
        if self.compact:
            btn_size = 20
            font_size = "14px"
            lcd_font_size = "18px"
            lcd_width = 60
        elif self.large:
            btn_size = 50
            font_size = "28px"
            lcd_font_size = "80px"
            lcd_width = 220
        else: # Normal (Dialog)
            btn_size = 28
            font_size = "18px"
            lcd_font_size = "32px"
            lcd_width = 100
        
        btn_style = f"""
            QPushButton {{
                background-color: transparent; border: 2px solid #bdc3c7; border-radius: {btn_size//2}px;
                color: #7f8c8d; font-weight: bold; font-size: {font_size};
                font-family: 'Comic Sans MS';
            }}
            QPushButton:hover {{ border-color: #34495e; color: #2c3e50; }}
            QPushButton:pressed {{ background-color: #ecf0f1; }}
        """
        
        self.btn_minus = QPushButton("-")
        self.btn_minus.setFixedSize(btn_size, btn_size)
        self.btn_minus.setStyleSheet(btn_style)
        self.btn_minus.clicked.connect(self.decrement)
        
        # Editable Display (QLineEdit)
        self.lcd_display = QLineEdit()
        self.lcd_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.lcd_display.setStyleSheet(f"""
            QLineEdit {{
                background-color: #e0eacc; 
                border: 2px inset #bdc3c7; 
                border-radius: 4px;
                color: #2c3e50;
                font-family: 'Comic Sans MS', 'Consolas';
                font-weight: bold;
                font-size: {lcd_font_size}; 
                padding: 1px;
            }}
            QLineEdit:focus {{
                background-color: #ffffff;
                border: 2px solid #3498db;
            }}
        """)
        self.lcd_display.setFixedWidth(lcd_width)
        self.lcd_display.returnPressed.connect(self.on_editing_finished)
        self.lcd_display.editingFinished.connect(self.on_editing_finished)
        
        self.update_display()
        
        self.btn_plus = QPushButton("+")
        self.btn_plus.setFixedSize(btn_size, btn_size)
        self.btn_plus.setStyleSheet(btn_style)
        self.btn_plus.clicked.connect(self.increment)
        
        layout.addWidget(self.btn_minus)
        layout.addWidget(self.lcd_display)
        layout.addWidget(self.btn_plus)

    def set_float_mode(self, enabled=True):
        self.is_float = enabled
        if self.is_float:
            # Float mode usually for duration setting (compact), so we keep it small
            style = self.lcd_display.styleSheet()
            if "45px" in style: style = style.replace("45px", "18px") # Should not happen but safety
            if "32px" in style: style = style.replace("32px", "18px")
            self.lcd_display.setStyleSheet(style)
            self.lcd_display.setFixedWidth(60)
        self.update_display()

    def update_display(self):
        if self.is_float:
             self.lcd_display.setText(f"{self.value/10.0:03.1f}")
        else:
             if self.max_val > 999: # 4 digits for Year
                self.lcd_display.setText(f"{self.value:04d}")
             else:
                # If large mode (Month), maybe 2 digits is enough? But keeping 3 for consistency or 008 style
                self.lcd_display.setText(f"{self.value:03d}")

    def on_editing_finished(self):
        text = self.lcd_display.text()
        try:
            val = float(text) if self.is_float else int(text)
            if self.is_float: val = int(val * 10)
            val = max(self.min_val, min(val, self.max_val))
            if self.value != val:
                self.value = val
                self.valueChanged.emit(self.value)
        except ValueError:
            pass
        self.update_display()
        self.lcd_display.clearFocus()

    def increment(self):
        if self.value < self.max_val:
            self.value += 1
            self.update_display()
            self.valueChanged.emit(self.value)

    def decrement(self):
        if self.value > self.min_val:
            self.value -= 1
            self.update_display()
            self.valueChanged.emit(self.value)

    def set_value(self, val):
        self.value = max(self.min_val, min(val, self.max_val))
        self.update_display()

    def get_value(self):
        return self.value


class DurationSettingWidget(QWidget):
    valueChanged = pyqtSignal(float)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        self.lcd = LCDNumberInput(value=3, min_val=0, max_val=99, compact=True)
        self.lcd.set_float_mode(True)
        
        lbl_unit = QLabel("秒")
        lbl_unit.setStyleSheet("font-weight: bold; color: #555; font-family: 'Comic Sans MS';")
        
        # Auto-trigger valueChanged when LCD changes
        self.lcd.valueChanged.connect(self.on_value_changed)
        
        layout.addWidget(self.lcd)
        layout.addWidget(lbl_unit)
        
    def set_duration(self, seconds):
        val = int(seconds * 10)
        self.lcd.set_value(val)
        
    def on_value_changed(self, value):
        seconds = value / 10.0
        self.valueChanged.emit(seconds)


class ToggleButton(QWidget):
    toggled = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(50, 26)
        self._checked = False
        self._thumb_pos = 3.0
        self.color_on = QColor("#CCC000") 
        self.color_off = QColor("#9E9E9E") 
        self.color_thumb = QColor("#FFFFFF")
        
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.anim = QPropertyAnimation(self, b"thumbPos")
        self.anim.setDuration(200)

    def isChecked(self):
        return self._checked

    def setChecked(self, checked):
        if self._checked != checked:
            self._checked = checked
            self.start_animation()
            self.toggled.emit(checked)
            self.update()
            
    def setCheckedNoSignal(self, checked):
        if self._checked != checked:
            self._checked = checked
            self._thumb_pos = self.width() - 23.0 if checked else 3.0
            self.update()

    def start_animation(self):
        end_val = self.width() - 23.0 if self._checked else 3.0
        self.anim.setStartValue(self._thumb_pos)
        self.anim.setEndValue(end_val)
        self.anim.start()

    def get_thumbPos(self):
        return self._thumb_pos

    def set_thumbPos(self, pos):
        self._thumb_pos = pos
        self.update()

    thumbPos = pyqtProperty(float, get_thumbPos, set_thumbPos)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        track_color = self.color_on if self._checked else self.color_off
        painter.setBrush(track_color)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(rect, 13, 13)
        thumb_radius = 10
        painter.setBrush(self.color_thumb)
        y = (self.height() - thumb_radius * 2) / 2
        painter.drawEllipse(QPoint(int(self._thumb_pos + thumb_radius), int(y + thumb_radius)), thumb_radius, thumb_radius)

    def mouseReleaseEvent(self, event):
        self.setChecked(not self._checked)


class CalendarCell(QWidget):
    clicked = pyqtSignal(date)

    def __init__(self, day: date, parent=None):
        super().__init__(parent)
        self.day = day
        self.score = None
        self.lunar_text = ""
        self.holiday_text = None 
        self.is_weekly_champion = False
        self.is_monthly_champion = False
        self.is_pressed = False 
        
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumSize(80, 80)

    def set_data(self, score, lunar, holiday, is_weekly_cham, is_monthly_cham):
        self.score = score
        self.lunar_text = lunar
        self.holiday_text = holiday
        self.is_weekly_champion = is_weekly_cham
        self.is_monthly_champion = is_monthly_cham
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_pressed = True
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_pressed = False
            self.update()
            if self.rect().contains(event.pos()):
                self.clicked.emit(self.day)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        card_rect = QRectF(rect).adjusted(2, 2, -6, -6)
        if self.is_pressed:
            card_rect.translate(2, 2)

        if self.score is not None:
             # Use Pale Green for normal scored days, Gold/Yellow for champions
             bg_color = QColor("#E0EACC") if not (self.is_monthly_champion or self.is_weekly_champion) else QColor("#FFECB3") 
             if self.is_monthly_champion: bg_color = QColor("#FFD54F") 
             text_primary = QColor("#333333")
             text_lunar = QColor("#888888")
        else:
             bg_color = QColor("#F5F5F5") 
             text_primary = QColor("#AAAAAA")
             text_lunar = QColor("#CCCCCC")

        if not self.is_pressed:
            shadow_rect = card_rect.translated(4, 4)
            path_shadow = QPainterPath()
            path_shadow.addRoundedRect(shadow_rect, 12, 12)
            painter.fillPath(path_shadow, QColor(0, 0, 0, 30))

        path = QPainterPath()
        path.addRoundedRect(card_rect, 12, 12)
        painter.fillPath(path, bg_color)
        
        border_color = QColor("#E0E0E0")
        if self.is_monthly_champion: border_color = QColor("#FFCA28")
        painter.setPen(QPen(border_color, 1))
        painter.drawPath(path)

        painter.setPen(text_primary)
        painter.setFont(QFont("Comic Sans MS", 10, QFont.Weight.Bold)) 
        painter.drawText(card_rect.adjusted(10, 8, -8, 0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, str(self.day.day))
        
        if self.holiday_text:
            painter.setFont(QFont("Microsoft YaHei", 9, QFont.Weight.Bold)) 
            if self.holiday_text == '休':
                painter.setPen(QColor("#FF7043")) 
            elif self.holiday_text == '班':
                painter.setPen(QColor("#D32F2F")) 
            else:
                painter.setPen(QColor("#9E9E9E")) 
            painter.drawText(card_rect.adjusted(0, 8, -10, 0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop, self.holiday_text)

        if self.score is not None:
            painter.setPen(QColor("#2c3e50")) 
            painter.setFont(QFont("Comic Sans MS", 22, QFont.Weight.ExtraBold))
            painter.drawText(card_rect, Qt.AlignmentFlag.AlignCenter, str(self.score))

        if self.lunar_text:
             painter.setPen(text_lunar)
             painter.setFont(QFont("Microsoft YaHei", 9))
             painter.drawText(card_rect.adjusted(0, 0, 0, -8), Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter, self.lunar_text)


class SidebarSection(QWidget):
    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 10, 0, 20)
        self.layout.setSpacing(10)
        self.lbl_title = QLabel(title)
        self.lbl_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #333333; font-family: 'Microsoft YaHei';")
        self.layout.addWidget(self.lbl_title)
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(8)
        self.layout.addWidget(self.content_widget)
    def add_widget(self, widget):
        self.content_layout.addWidget(widget)

class DetailedStatRow(QWidget):
    def __init__(self, label_text, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5) 
        layout.setSpacing(4)
        
        lbl = QLabel(label_text + "：")
        lbl.setStyleSheet("color: #555555; font-size: 13px; font-family: 'Microsoft YaHei'; font-weight: bold;")
        layout.addWidget(lbl)
        
        layout.addStretch()
        
        # Font for values
        val_font = "font-family: 'Comic Sans MS'; font-size: 13px; font-weight: bold;"
        
        self.lbl_gain = QLabel("0")
        self.lbl_gain.setStyleSheet(f"color: #27ae60; {val_font}") # Green
        layout.addWidget(self.lbl_gain)
        
        lbl_minus = QLabel("-")
        lbl_minus.setStyleSheet(f"color: #333333; {val_font}")
        layout.addWidget(lbl_minus)
        
        self.lbl_loss = QLabel("0")
        self.lbl_loss.setStyleSheet(f"color: #c0392b; {val_font}") # Red
        layout.addWidget(self.lbl_loss)
        
        lbl_eq = QLabel("=")
        lbl_eq.setStyleSheet(f"color: #333333; {val_font}")
        layout.addWidget(lbl_eq)
        
        self.lbl_net = QLabel("0")
        self.lbl_net.setStyleSheet(f"color: #2c3e50; {val_font}") # Black
        layout.addWidget(self.lbl_net)
        
        self.setStyleSheet("background-color: transparent; border-radius: 8px;")

    def set_values(self, gain, loss, net):
        self.lbl_gain.setText(str(gain))
        self.lbl_loss.setText(str(loss)) 
        self.lbl_net.setText(str(net))

class StatRow(QWidget):
    def __init__(self, label_text, value_text="--", parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        lbl = QLabel(label_text)
        lbl.setStyleSheet("color: #555555; font-size: 14px; font-family: 'Microsoft YaHei'; font-weight: bold;")
        self.val = QLabel(value_text)
        self.val.setStyleSheet("color: #2c3e50; font-size: 14px; font-weight: bold; font-family: 'Comic Sans MS';")
        layout.addWidget(lbl)
        layout.addStretch()
        layout.addWidget(self.val)
        self.setStyleSheet("background-color: transparent; border-radius: 8px;")
    def set_value(self, val):
        self.val.setText(str(val))

class SettingRow(QWidget):
    def __init__(self, label_text, custom_widget=None, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        lbl = QLabel(label_text)
        lbl.setStyleSheet("color: #333333; font-size: 14px; font-weight: bold; font-family: 'Microsoft YaHei';")
        layout.addWidget(lbl)
        layout.addStretch()
        if custom_widget:
            self.control = custom_widget
            layout.addWidget(custom_widget)
        else:
            self.toggle = ToggleButton()
            self.control = self.toggle
            layout.addWidget(self.toggle)
        self.setStyleSheet("background-color: transparent; border-radius: 8px;")

class Sidebar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(280)
        self.setStyleSheet("background-color: transparent;") 
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 30, 20, 30)
        main_layout.setSpacing(20)
        lbl_logo = QLabel("Jasper's\nScore Board")
        lbl_logo.setStyleSheet("font-family: 'Comic Sans MS'; font-size: 28px; font-weight: bold; color: #e67e22;")
        lbl_logo.setAlignment(Qt.AlignmentFlag.AlignLeft)
        main_layout.addWidget(lbl_logo)
        lbl_ver = QLabel("v2.1")
        lbl_ver.setStyleSheet("font-family: 'Comic Sans MS'; font-size: 14px; color: #95a5a6; margin-bottom: 20px;")
        main_layout.addWidget(lbl_ver)
        
        self.settings_section = SidebarSection("设置") 
        
        # Helper to wrap controls for strict alignment (Right Side)
        # LCD Input Width (Compact) = ~104px (20+2+60+2+20) + Unit Label (~20px) = ~124px
        # Container Width = 140px
        # To Align Right:
        # LCD: [Stretch][Widget][Unit]
        # Toggle (50px): [Stretch][Widget][Spacing]
        # To align Toggle Center with LCD Center:
        # LCD Center is approx 104/2 = 52px from left of widget.
        # If Widget is at right edge, Center is 52px from right edge? (Assuming unit is outside?)
        # Let's align visually to the right side first.
        
        def _wrap(widget, is_toggle=False, unit_text=None):
            container = QWidget()
            container.setFixedWidth(160) # Increased slightly to fit unit
            l = QHBoxLayout(container)
            l.setContentsMargins(0, 0, 0, 0)
            l.setSpacing(5)
            
            l.addStretch() # Push everything to RIGHT
            
            l.addWidget(widget)
            
            if is_toggle:
                # Toggle Width = 50. LCD Width ~104. 
                # LCD Center = 52. Toggle Center = 25.
                # Difference = 27.
                # If we align right, LCD is at Right=0 (or Right=UnitWidth).
                # Toggle needs Right Padding to match.
                # Using spacing roughly 27px + Unit offset
                # If unit is present for others, we need to account for it.
                # Let's assume standard LCD alignment has "unit" or "no unit".
                # Duration has unit "秒". Base Score has "分". 
                # Toggle has NO unit.
                # Unit width is approx 16-20px. Spacing 5px. Total ~25px.
                # So Toggle needs ~27 + 25 = 52px right padding?
                l.addSpacing(40) # Approximate to align with center of inputs with units
            
            if unit_text:
                lbl = QLabel(unit_text)
                lbl.setStyleSheet("font-weight: bold; color: #555; font-family: 'Comic Sans MS';")
                l.addWidget(lbl)
            
            return container

        # 1. Topmost
        self.sw_topmost_widget = ToggleButton()
        self.sw_topmost = SettingRow("窗口置顶", custom_widget=_wrap(self.sw_topmost_widget, True))
        self.sw_topmost.toggle = self.sw_topmost_widget 

        # 2. Autorun
        self.sw_autorun_widget = ToggleButton()
        self.sw_autorun = SettingRow("开机自启", custom_widget=_wrap(self.sw_autorun_widget, True))
        self.sw_autorun.toggle = self.sw_autorun_widget

        # 3. Animation Toggle
        self.sw_anim_widget = ToggleButton()
        self.sw_anim = SettingRow("窗口动画", custom_widget=_wrap(self.sw_anim_widget, True))
        self.sw_anim.toggle = self.sw_anim_widget 

        # 4. Duration
        # DurationWidget already has "秒" inside it. We should extract the LCD or use wrapping differently?
        # DurationSettingWidget has [LCD][Label]. 
        # So we just wrap the whole widget? 
        # Yes, DurationSettingWidget handles its own internal layout.
        # But we need it to Align Right in the 160px container.
        self.dur_input = DurationSettingWidget()
        # _wrap adds stretch at start, so it pushes DurationWidget to right.
        self.sw_dur = SettingRow("动画时长", custom_widget=_wrap(self.dur_input, False))

        # 5. Base Score (Last) -> Add "分"
        self.base_score_input = LCDNumberInput(value=30, min_val=0, max_val=999, compact=True)
        self.sw_base_score = SettingRow("基础分", custom_widget=_wrap(self.base_score_input, False, "分"))
        
        # Add to section in order
        self.settings_section.add_widget(self.sw_topmost)
        self.settings_section.add_widget(self.sw_autorun)
        self.settings_section.add_widget(self.sw_anim)
        self.settings_section.add_widget(self.sw_dur)
        self.settings_section.add_widget(self.sw_base_score)
        
        main_layout.addWidget(self.settings_section)
        
        self.stats_section = SidebarSection("统计信息") 
        self.stat_week = DetailedStatRow("本周得分")
        self.stat_week.setVisible(False)
        self.stat_month = DetailedStatRow("本月得分")
        self.stat_year = DetailedStatRow("本年得分")
        
        self.stats_section.add_widget(self.stat_week)
        self.stats_section.add_widget(self.stat_month)
        self.stats_section.add_widget(self.stat_year)
        main_layout.addWidget(self.stats_section)
        main_layout.addStretch()
        
        # Developer Signature
        lbl_dev = QLabel("Gary.\n2026年1月3日")
        lbl_dev.setStyleSheet("font-family: 'Comic Sans MS', 'Microsoft YaHei'; font-size: 12px; color: #bdc3c7;")
        lbl_dev.setAlignment(Qt.AlignmentFlag.AlignLeft)
        main_layout.addWidget(lbl_dev)
