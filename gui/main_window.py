"""
JARVIS GUI - Iron Man Style Futuristic Interface
Features: Glowing cyan HUD circles, circuit board lines, dark theme.
Custom QPainter rendering for the sci-fi holographic look.
"""

import math
import random
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QTextEdit, QLabel, QFrame, QGraphicsDropShadowEffect,
                             QSizePolicy, QApplication)
from PyQt5.QtGui import (QFont, QColor, QPainter, QPen, QBrush, QRadialGradient,
                         QLinearGradient, QConicalGradient, QPainterPath, QFontDatabase,
                         QPalette)
from PyQt5.QtCore import (Qt, QTimer, pyqtSignal, QObject, QRectF, QPointF,
                          QPropertyAnimation, QEasingCurve, pyqtProperty)


class GUISignals(QObject):
    """Signals for thread-safe GUI updates."""
    update_log = pyqtSignal(str)
    update_status = pyqtSignal(str, str)
    update_listening = pyqtSignal(bool)


# ==================== HUD BACKGROUND WIDGET ====================
class HUDBackground(QWidget):
    """Custom widget that draws the Iron Man-style HUD background."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.rotation_angle = 0
        self.inner_rotation = 0
        self.pulse_value = 0
        self.pulse_direction = 1
        self.circuit_nodes = []
        self.circuit_lines = []
        self._generate_circuits()
        
        # Animation timer
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self._animate)
        self.anim_timer.start(50)  # 20 FPS
    
    def _generate_circuits(self):
        """Generate random circuit board nodes and connections."""
        self.circuit_nodes = []
        self.circuit_lines = []
        
        # Generate nodes in corners and edges (avoid center)
        regions = [
            (0.02, 0.02, 0.35, 0.35),   # Top-left
            (0.65, 0.02, 0.98, 0.35),   # Top-right
            (0.02, 0.65, 0.35, 0.98),   # Bottom-left
            (0.65, 0.65, 0.98, 0.98),   # Bottom-right
            (0.02, 0.35, 0.20, 0.65),   # Left-middle
            (0.80, 0.35, 0.98, 0.65),   # Right-middle
            (0.35, 0.02, 0.65, 0.15),   # Top-middle
            (0.35, 0.85, 0.65, 0.98),   # Bottom-middle
        ]
        
        for region in regions:
            num_nodes = random.randint(3, 6)
            for _ in range(num_nodes):
                x = random.uniform(region[0], region[2])
                y = random.uniform(region[1], region[3])
                self.circuit_nodes.append((x, y))
        
        # Generate connections between nearby nodes
        for i, node1 in enumerate(self.circuit_nodes):
            for j, node2 in enumerate(self.circuit_nodes):
                if i < j:
                    dist = math.sqrt((node1[0]-node2[0])**2 + (node1[1]-node2[1])**2)
                    if dist < 0.25 and random.random() < 0.4:
                        self.circuit_lines.append((i, j))
    
    def _animate(self):
        """Update animation values."""
        self.rotation_angle = (self.rotation_angle + 0.3) % 360
        self.inner_rotation = (self.inner_rotation - 0.5) % 360
        self.pulse_value += 0.03 * self.pulse_direction
        if self.pulse_value > 1.0 or self.pulse_value < 0.0:
            self.pulse_direction *= -1
        self.update()
    
    def paintEvent(self, event):
        """Draw the entire HUD background."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        w = self.width()
        h = self.height()
        cx, cy = w / 2, h / 2
        
        # 1. Dark background
        painter.fillRect(0, 0, w, h, QColor(8, 12, 18))
        
        # 2. Subtle radial glow in center
        gradient = QRadialGradient(cx, cy, min(w, h) * 0.5)
        gradient.setColorAt(0, QColor(0, 40, 60, 40))
        gradient.setColorAt(0.5, QColor(0, 20, 35, 20))
        gradient.setColorAt(1, QColor(0, 0, 0, 0))
        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.NoPen)
        painter.drawRect(0, 0, w, h)
        
        # 3. Circuit board lines and nodes
        self._draw_circuits(painter, w, h)
        
        # 4. Outer ring
        self._draw_outer_ring(painter, cx, cy, min(w, h) * 0.38)
        
        # 5. Middle ring (rotating)
        self._draw_middle_ring(painter, cx, cy, min(w, h) * 0.30)
        
        # 6. Inner ring (counter-rotating)
        self._draw_inner_ring(painter, cx, cy, min(w, h) * 0.22)
        
        # 7. Core glow
        self._draw_core(painter, cx, cy, min(w, h) * 0.14)
        
        # 8. Corner info boxes
        self._draw_info_boxes(painter, w, h)
        
        painter.end()
    
    def _draw_circuits(self, painter, w, h):
        """Draw circuit board-like lines and nodes."""
        # Lines
        for idx, (i, j) in enumerate(self.circuit_lines):
            n1 = self.circuit_nodes[i]
            n2 = self.circuit_nodes[j]
            x1, y1 = n1[0] * w, n1[1] * h
            x2, y2 = n2[0] * w, n2[1] * h
            
            alpha = int(30 + 20 * math.sin(self.pulse_value * math.pi + idx * 0.3))
            pen = QPen(QColor(0, 180, 220, alpha))
            pen.setWidth(1)
            painter.setPen(pen)
            
            # Draw as right-angled lines (circuit style)
            mid_x = (x1 + x2) / 2
            painter.drawLine(int(x1), int(y1), int(mid_x), int(y1))
            painter.drawLine(int(mid_x), int(y1), int(mid_x), int(y2))
            painter.drawLine(int(mid_x), int(y2), int(x2), int(y2))
        
        # Nodes (small dots)
        for idx, (nx, ny) in enumerate(self.circuit_nodes):
            x, y = nx * w, ny * h
            alpha = int(60 + 40 * math.sin(self.pulse_value * math.pi + idx * 0.5))
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(0, 200, 240, alpha))
            painter.drawEllipse(QPointF(x, y), 2, 2)
            
            # Occasional bright nodes
            if idx % 5 == 0:
                glow = QRadialGradient(x, y, 8)
                glow.setColorAt(0, QColor(0, 200, 240, alpha))
                glow.setColorAt(1, QColor(0, 200, 240, 0))
                painter.setBrush(QBrush(glow))
                painter.drawEllipse(QPointF(x, y), 8, 8)
    
    def _draw_outer_ring(self, painter, cx, cy, radius):
        """Draw the outer decorative ring."""
        # Dashed circle
        pen = QPen(QColor(0, 160, 200, 60))
        pen.setWidth(2)
        pen.setStyle(Qt.DashLine)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(QPointF(cx, cy), radius, radius)
        
        # Tick marks around the outer ring
        num_ticks = 72
        for i in range(num_ticks):
            angle = math.radians(i * (360 / num_ticks) + self.rotation_angle)
            
            if i % 9 == 0:
                inner_r = radius - 12
                pen_width = 2
                alpha = 120
            elif i % 3 == 0:
                inner_r = radius - 8
                pen_width = 1
                alpha = 80
            else:
                inner_r = radius - 5
                pen_width = 1
                alpha = 40
            
            x1 = cx + math.cos(angle) * inner_r
            y1 = cy + math.sin(angle) * inner_r
            x2 = cx + math.cos(angle) * radius
            y2 = cy + math.sin(angle) * radius
            
            pen = QPen(QColor(0, 200, 240, alpha))
            pen.setWidth(pen_width)
            painter.setPen(pen)
            painter.drawLine(int(x1), int(y1), int(x2), int(y2))
    
    def _draw_middle_ring(self, painter, cx, cy, radius):
        """Draw the middle rotating ring with arc segments."""
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(self.rotation_angle * 2)
        
        # Draw arc segments
        segments = [
            (0, 50), (70, 40), (130, 60), (210, 30), (260, 50), (330, 20)
        ]
        
        for start, span in segments:
            pen = QPen(QColor(0, 180, 220, 100))
            pen.setWidth(3)
            pen.setCapStyle(Qt.RoundCap)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            rect = QRectF(-radius, -radius, radius * 2, radius * 2)
            painter.drawArc(rect, start * 16, span * 16)
        
        painter.restore()
    
    def _draw_inner_ring(self, painter, cx, cy, radius):
        """Draw the inner counter-rotating ring."""
        painter.save()
        painter.translate(cx, cy)
        painter.rotate(self.inner_rotation)
        
        # Solid arcs with gaps
        segments = [(10, 80), (100, 70), (190, 80), (280, 70)]
        
        for start, span in segments:
            alpha = int(120 + 60 * math.sin(self.pulse_value * math.pi))
            pen = QPen(QColor(0, 220, 255, alpha))
            pen.setWidth(4)
            pen.setCapStyle(Qt.RoundCap)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            rect = QRectF(-radius, -radius, radius * 2, radius * 2)
            painter.drawArc(rect, start * 16, span * 16)
        
        # Small decorative dots on ring
        for i in range(8):
            angle = math.radians(i * 45 + 22.5)
            x = math.cos(angle) * radius
            y = math.sin(angle) * radius
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(0, 220, 255, 150))
            painter.drawEllipse(QPointF(x, y), 3, 3)
        
        painter.restore()
    
    def _draw_core(self, painter, cx, cy, radius):
        """Draw the glowing core circle."""
        # Outer glow
        glow_radius = radius * 1.3
        glow = QRadialGradient(cx, cy, glow_radius)
        pulse_alpha = int(40 + 25 * math.sin(self.pulse_value * math.pi))
        glow.setColorAt(0, QColor(0, 200, 240, pulse_alpha + 30))
        glow.setColorAt(0.7, QColor(0, 150, 200, pulse_alpha))
        glow.setColorAt(1, QColor(0, 100, 150, 0))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(glow))
        painter.drawEllipse(QPointF(cx, cy), glow_radius, glow_radius)
        
        # Core circle fill
        core_gradient = QRadialGradient(cx, cy, radius)
        core_gradient.setColorAt(0, QColor(10, 35, 50, 200))
        core_gradient.setColorAt(0.8, QColor(5, 25, 40, 180))
        core_gradient.setColorAt(1, QColor(0, 15, 25, 160))
        painter.setBrush(QBrush(core_gradient))
        pen = QPen(QColor(0, 200, 240, 150))
        pen.setWidth(2)
        painter.setPen(pen)
        painter.drawEllipse(QPointF(cx, cy), radius, radius)
    
    def _draw_info_boxes(self, painter, w, h):
        """Draw decorative info panels in corners."""
        boxes = [
            # (x, y, width, height, lines_from_center)
            (15, 15, 160, 50),     # Top-left
            (w-175, 15, 160, 50),  # Top-right
            (15, h-65, 160, 50),   # Bottom-left
            (w-175, h-65, 160, 50), # Bottom-right
        ]
        
        for bx, by, bw, bh in boxes:
            # Box background
            painter.setPen(QPen(QColor(0, 160, 200, 50)))
            painter.setBrush(QColor(0, 20, 30, 80))
            painter.drawRect(int(bx), int(by), int(bw), int(bh))
            
            # Top line accent
            painter.setPen(QPen(QColor(0, 200, 240, 100)))
            painter.drawLine(int(bx), int(by), int(bx+bw), int(by))
    
    def resizeEvent(self, event):
        """Regenerate circuits on resize."""
        super().resizeEvent(event)
        self._generate_circuits()


# ==================== MAIN JARVIS GUI ====================
class JarvisGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # Cyan/Blue theme colors
        self.colors = {
            'background': '#080C12',
            'cyan': '#00D4FF',
            'cyan_dim': '#00A0C8',
            'cyan_dark': '#006080',
            'text_bright': '#E0F4FF',
            'text_dim': '#7AB8CC',
            'panel_bg': 'rgba(0, 25, 40, 180)',
            'panel_border': '#004060',
            'success': '#00FF88',
            'error': '#FF4444',
            'warning': '#FFB800',
        }
        
        self.signals = GUISignals()
        self.signals.update_log.connect(self._update_log)
        self.signals.update_status.connect(self._update_status)
        self.signals.update_listening.connect(self._update_listening_state)
        
        self.setup_window()
        self.setup_ui()
        self.setup_timer()
    
    def setup_window(self):
        """Configure main window."""
        self.setWindowTitle("J.A.R.V.I.S")
        self.setGeometry(50, 50, 1200, 750)
        self.setMinimumSize(1000, 650)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #080C12;
            }
        """)
    
    def setup_ui(self):
        """Build the UI with HUD background."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout uses a stacked approach - HUD background + overlays
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Container with HUD background
        self.container = QWidget()
        container_layout = QHBoxLayout(self.container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        
        # HUD Background (drawn behind everything)
        self.hud_bg = HUDBackground(self.container)
        self.hud_bg.setGeometry(0, 0, 1200, 750)
        
        # Overlay layout on top of HUD
        overlay = QWidget(self.container)
        overlay_layout = QHBoxLayout(overlay)
        overlay_layout.setSpacing(15)
        overlay_layout.setContentsMargins(15, 15, 15, 15)
        
        # Left Panel
        left_panel = self.create_left_panel()
        overlay_layout.addWidget(left_panel, 1)
        
        # Center Panel (JARVIS title over the HUD)
        center_panel = self.create_center_panel()
        overlay_layout.addWidget(center_panel, 2)
        
        # Right Panel
        right_panel = self.create_right_panel()
        overlay_layout.addWidget(right_panel, 1)
        
        container_layout.addWidget(overlay)
        main_layout.addWidget(self.container)
    
    def create_left_panel(self):
        """Create left info panel."""
        panel = QFrame()
        panel.setStyleSheet(f"""
            QFrame {{
                background-color: {self.colors['panel_bg']};
                border: 1px solid {self.colors['panel_border']};
                border-radius: 10px;
            }}
        """)
        
        layout = QVBoxLayout(panel)
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # System Status header
        header = self._make_label("SYSTEM STATUS", 11, self.colors['cyan'], bold=True)
        header.setAlignment(Qt.AlignCenter)
        layout.addWidget(header)
        
        self._add_separator(layout)
        
        # Status indicator
        self.status_frame = QFrame()
        self.status_frame.setStyleSheet(f"""
            QFrame {{
                background-color: rgba(0, 200, 240, 0.1);
                border: 1px solid {self.colors['cyan_dark']};
                border-radius: 8px;
                padding: 8px;
            }}
        """)
        status_layout = QVBoxLayout(self.status_frame)
        status_layout.setSpacing(4)
        
        self.status_label = self._make_label("READY", 14, self.colors['success'], bold=True)
        self.status_label.setAlignment(Qt.AlignCenter)
        status_layout.addWidget(self.status_label)
        
        self.status_detail = self._make_label("Say 'Hey Jarvis' or press 'J'", 9, self.colors['text_dim'])
        self.status_detail.setAlignment(Qt.AlignCenter)
        status_layout.addWidget(self.status_detail)
        
        layout.addWidget(self.status_frame)
        
        layout.addSpacing(10)
        
        # System metrics
        metrics_header = self._make_label("METRICS", 10, self.colors['cyan_dim'], bold=True)
        layout.addWidget(metrics_header)
        self._add_separator(layout)
        
        # CPU
        self.cpu_label = self._make_label("▸ CPU: 0%", 11, self.colors['text_bright'])
        layout.addWidget(self.cpu_label)
        
        # RAM
        self.ram_label = self._make_label("▸ RAM: 0%", 11, self.colors['text_bright'])
        layout.addWidget(self.ram_label)
        
        # Battery
        self.battery_label = self._make_label("▸ BAT: --%", 11, self.colors['text_bright'])
        layout.addWidget(self.battery_label)
        
        layout.addSpacing(10)
        
        # Time & Date
        time_header = self._make_label("CLOCK", 10, self.colors['cyan_dim'], bold=True)
        layout.addWidget(time_header)
        self._add_separator(layout)
        
        self.time_label = self._make_label("--:--:--", 20, self.colors['cyan'], bold=True)
        self.time_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.time_label)
        
        self.date_label = self._make_label("----", 10, self.colors['text_dim'])
        self.date_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.date_label)
        
        layout.addStretch()
        
        # Online status
        self.auth_label = self._make_label("● ONLINE", 11, self.colors['success'], bold=True)
        self.auth_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.auth_label)
        
        return panel
    
    def create_center_panel(self):
        """Create center panel - transparent, shows HUD through it."""
        panel = QWidget()
        panel.setStyleSheet("background-color: transparent;")
        
        layout = QVBoxLayout(panel)
        layout.setSpacing(5)
        layout.setContentsMargins(10, 10, 10, 10)
        
        layout.addStretch(3)
        
        # JARVIS title - positioned over the core
        title = self._make_label("J.A.R.V.I.S", 32, self.colors['cyan'], bold=True)
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['cyan']};
                font-size: 32pt;
                font-weight: bold;
                background-color: transparent;
                letter-spacing: 8px;
            }}
        """)
        layout.addWidget(title)
        
        subtitle = self._make_label("Just A Rather Very Intelligent System", 9, self.colors['text_dim'])
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet(f"""
            QLabel {{
                color: {self.colors['text_dim']};
                font-size: 9pt;
                background-color: transparent;
                letter-spacing: 3px;
            }}
        """)
        layout.addWidget(subtitle)
        
        layout.addStretch(2)
        
        # Listening indicator at bottom center
        self.listening_frame = QFrame()
        self.listening_frame.setFixedHeight(40)
        self.listening_frame.setStyleSheet(f"""
            QFrame {{
                background-color: rgba(0, 20, 30, 150);
                border: 1px solid {self.colors['panel_border']};
                border-radius: 20px;
            }}
        """)
        listening_layout = QHBoxLayout(self.listening_frame)
        self.listening_label = self._make_label("○ Say 'Hey Jarvis' or press 'J'", 10, self.colors['text_dim'])
        self.listening_label.setAlignment(Qt.AlignCenter)
        listening_layout.addWidget(self.listening_label)
        
        layout.addWidget(self.listening_frame)
        
        return panel
    
    def create_right_panel(self):
        """Create right console panel."""
        panel = QFrame()
        panel.setStyleSheet(f"""
            QFrame {{
                background-color: {self.colors['panel_bg']};
                border: 1px solid {self.colors['panel_border']};
                border-radius: 10px;
            }}
        """)
        
        layout = QVBoxLayout(panel)
        layout.setSpacing(8)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Console header
        console_header = self._make_label("CONSOLE OUTPUT", 11, self.colors['cyan'], bold=True)
        console_header.setAlignment(Qt.AlignCenter)
        layout.addWidget(console_header)
        
        self._add_separator(layout)
        
        # Console output
        self.console = QTextEdit()
        self.console.setReadOnly(True)
        self.console.setFont(QFont('Consolas', 10))
        self.console.setStyleSheet(f"""
            QTextEdit {{
                background-color: rgba(0, 10, 20, 200);
                color: {self.colors['text_bright']};
                border: 1px solid {self.colors['panel_border']};
                border-radius: 8px;
                padding: 12px;
                selection-background-color: {self.colors['cyan_dark']};
            }}
            QScrollBar:vertical {{
                background-color: rgba(0, 20, 30, 150);
                width: 8px;
                border-radius: 4px;
            }}
            QScrollBar::handle:vertical {{
                background-color: {self.colors['cyan_dark']};
                border-radius: 4px;
                min-height: 30px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
        """)
        layout.addWidget(self.console)
        
        return panel
    
    def _make_label(self, text, size, color, bold=False):
        """Create a styled label."""
        label = QLabel(text)
        weight = "bold" if bold else "normal"
        label.setStyleSheet(f"""
            QLabel {{
                color: {color};
                font-size: {size}pt;
                font-weight: {weight};
                background-color: transparent;
                border: none;
            }}
        """)
        return label
    
    def _add_separator(self, layout):
        """Add a cyan separator line."""
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background-color: {self.colors['cyan_dark']}; border: none;")
        layout.addWidget(sep)
    
    def resizeEvent(self, event):
        """Keep HUD background sized correctly."""
        super().resizeEvent(event)
        if hasattr(self, 'hud_bg'):
            self.hud_bg.setGeometry(0, 0, self.width(), self.height())
    
    def setup_timer(self):
        """Setup timer for system info updates."""
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_system_info)
        self.timer.start(1000)
    
    def update_system_info(self):
        """Update system information display."""
        import psutil
        from datetime import datetime
        
        cpu = psutil.cpu_percent()
        ram = psutil.virtual_memory().percent
        current_time = datetime.now().strftime("%H:%M:%S")
        current_date = datetime.now().strftime("%A, %b %d %Y")
        
        self.cpu_label.setText(f"▸ CPU: {cpu:.1f}%")
        self.ram_label.setText(f"▸ RAM: {ram:.1f}%")
        self.time_label.setText(current_time)
        self.date_label.setText(current_date)
        
        # Battery
        try:
            battery = psutil.sensors_battery()
            if battery:
                bat_icon = "⚡" if battery.power_plugged else "🔋"
                self.battery_label.setText(f"▸ BAT: {battery.percent}% {bat_icon}")
            else:
                self.battery_label.setText("▸ BAT: N/A")
        except:
            self.battery_label.setText("▸ BAT: N/A")
    
    # ==================== SIGNAL HANDLERS ====================
    
    def _update_log(self, message):
        """Update console log (thread-safe)."""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        if message.startswith("JARVIS:"):
            formatted = f'<span style="color: {self.colors["cyan"]};">[{timestamp}] {message}</span>'
        elif message.startswith("You:"):
            formatted = f'<span style="color: {self.colors["text_bright"]};">[{timestamp}] {message}</span>'
        elif "Error" in message or "error" in message:
            formatted = f'<span style="color: {self.colors["error"]};">[{timestamp}] {message}</span>'
        elif "Command:" in message:
            formatted = f'<span style="color: {self.colors["warning"]};">[{timestamp}] {message}</span>'
        else:
            formatted = f'<span style="color: {self.colors["text_dim"]};">[{timestamp}] {message}</span>'
        
        self.console.append(formatted)
        scrollbar = self.console.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def _update_status(self, status, color):
        """Update status label."""
        self.status_label.setText(status)
        self.status_label.setStyleSheet(f"""
            QLabel {{
                color: {color};
                font-size: 14pt;
                font-weight: bold;
                background-color: transparent;
                border: none;
            }}
        """)
    
    def _update_listening_state(self, is_listening):
        """Update listening indicator."""
        if is_listening:
            self.listening_label.setText("● LISTENING...")
            self.listening_label.setStyleSheet(f"""
                QLabel {{
                    color: {self.colors['success']};
                    font-size: 11pt;
                    font-weight: bold;
                    background-color: transparent;
                    border: none;
                }}
            """)
            self.listening_frame.setStyleSheet(f"""
                QFrame {{
                    background-color: rgba(0, 255, 136, 0.1);
                    border: 1px solid {self.colors['success']};
                    border-radius: 20px;
                }}
            """)
        else:
            self.listening_label.setText("○ Say 'Hey Jarvis' or press 'J'")
            self.listening_label.setStyleSheet(f"""
                QLabel {{
                    color: {self.colors['text_dim']};
                    font-size: 10pt;
                    background-color: transparent;
                    border: none;
                }}
            """)
            self.listening_frame.setStyleSheet(f"""
                QFrame {{
                    background-color: rgba(0, 20, 30, 150);
                    border: 1px solid {self.colors['panel_border']};
                    border-radius: 20px;
                }}
            """)
    
    # ==================== PUBLIC API ====================
    
    def update_log(self, message):
        """Thread-safe log update."""
        self.signals.update_log.emit(message)
    
    def update_status(self, status, color):
        """Thread-safe status update."""
        self.signals.update_status.emit(status, color)
    
    def set_listening(self, is_listening):
        """Thread-safe listening state update."""
        self.signals.update_listening.emit(is_listening)
    
    def set_authorized(self, is_authorized):
        """Update authorization status."""
        if is_authorized:
            self.auth_label.setText("● AUTHORIZED")
            self.auth_label.setStyleSheet(f"""
                QLabel {{
                    color: {self.colors['success']};
                    font-size: 11pt;
                    font-weight: bold;
                    background-color: transparent;
                    border: none;
                }}
            """)
        else:
            self.auth_label.setText("○ UNAUTHORIZED")
            self.auth_label.setStyleSheet(f"""
                QLabel {{
                    color: {self.colors['error']};
                    font-size: 11pt;
                    font-weight: bold;
                    background-color: transparent;
                    border: none;
                }}
            """)

    # Legacy method compatibility
    def create_label(self, text, size, color, bold=False):
        """Alias for _make_label for backward compatibility."""
        return self._make_label(text, size, color, bold)


# Test if run directly
if __name__ == "__main__":
    import sys
    
    app = QApplication(sys.argv)
    window = JarvisGUI()
    window.show()
    
    # Test updates
    window.update_log("JARVIS: System initialized. All modules online.")
    window.update_log("JARVIS: AI Backend: Ollama (llama3.2) - Local")
    window.update_log("You: Hey Jarvis, what's my battery status?")
    window.update_log("JARVIS: Battery is at 57%, approximately 2 hours remaining.")
    window.update_log("Command: battery status")
    
    sys.exit(app.exec_())
