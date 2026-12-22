import sys
import json
import random
import ssl
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QPushButton, QFrame, QGridLayout,
                             QGraphicsDropShadowEffect, QSizePolicy)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, QRectF, QSize
from PyQt6.QtGui import QColor, QPainter, QPen, QFont, QIcon

# --- MQTT CONFIGURATION ---
MQTT_BROKER = "9af67cc278c1431bbadb4806ff268815.s1.eu.hivemq.cloud"
MQTT_PORT = 8883
MQTT_USER = "Desktop_APP_User"
MQTT_PASS = "Desktop_APP_Password_12345678"

TOPIC_ZONE_A = "parks/gizaSmartPark/status/zoneA"
TOPIC_ZONE_B = "parks/gizaSmartPark/status/zoneB"
TOPIC_GATE_STATUS = "parks/gizaSmartPark/gate/status"
TOPIC_GATE_CMD = "parks/gizaSmartPark/gate/cmd"
TOPIC_GATE_REPORT = "parks/gizaSmartPark/gate/report" 
TOPIC_SLOT_CMD = "parks/gizaSmartPark/slots/cmd" 

# --- GLOBAL STYLESHEET ---
GLOBAL_STYLE = """
    QMainWindow { background-color: #0B1120; }
    QWidget { font-family: 'Segoe UI', Arial, sans-serif; color: #F8FAFC; }

    QFrame#DynamicCard {
        background-color: #1E293B;
        border-radius: 12px;
        border: 1px solid #334155;
    }

    QFrame#DynamicCard QLabel { background-color: transparent; border: none; }

    QLabel#SpotTitle { font-size: 16px; font-weight: 900; color: #94A3B8; }
    QLabel#DistLabel { font-size: 13px; color: #94A3B8; }
    QLabel#PanelTitle { font-size: 20px; font-weight: 900; color: #F8FAFC; }

    QPushButton {
        background-color: #3B82F6; color: #FFFFFF; border-radius: 6px;
        font-weight: 800; font-size: 12px; padding: 8px; border: none;
        text-align: center;
    }
    QPushButton:hover { background-color: #2563EB; }
    QPushButton:pressed { background-color: #1D4ED8; }

    QPushButton#DangerBtn { background-color: #EF4444; }
    QPushButton#DangerBtn:hover { background-color: #DC2626; }
    
    QPushButton#SuccessBtn { background-color: #10B981; }
    QPushButton#SuccessBtn:hover { background-color: #059669; }
"""

class MqttWorker(QThread):
    parking_updated = pyqtSignal(dict)
    gate_updated = pyqtSignal(dict)
    report_updated = pyqtSignal(dict)
    connection_status = pyqtSignal(bool)

    def __init__(self):
        super().__init__()
        import paho.mqtt.client as mqtt
        self.client = mqtt.Client(client_id=f"PyQt6_Dash_{random.randint(0, 1000)}", callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
        self.client.username_pw_set(MQTT_USER, MQTT_PASS)
        context = ssl.create_default_context()
        self.client.tls_set_context(context)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            self.connection_status.emit(True)
            client.subscribe([
                (TOPIC_ZONE_A, 0), 
                (TOPIC_ZONE_B, 0), 
                (TOPIC_GATE_STATUS, 0), 
                (TOPIC_GATE_REPORT, 0)
            ])
            
            # BOOT SYNC: Request physical state immediately upon connection
            sync_payload = json.dumps({"send_state": True})
            client.publish(TOPIC_GATE_CMD, sync_payload)
            client.publish(TOPIC_SLOT_CMD, sync_payload)
        else:
            self.connection_status.emit(False)

    def on_message(self, client, userdata, msg):
        try:
            payload = json.loads(msg.payload.decode())
            if msg.topic == TOPIC_GATE_REPORT:
                self.report_updated.emit(payload)
            elif "gate/status" in msg.topic:
                self.gate_updated.emit(payload)
            else:
                self.parking_updated.emit(payload)
        except Exception:
            pass

    def run(self):
        try:
            self.client.connect(MQTT_BROKER, MQTT_PORT, 60)
            self.client.loop_forever()
        except:
            self.connection_status.emit(False)

    def send_command(self, cmd_dict, topic=TOPIC_GATE_CMD):
        self.client.publish(topic, json.dumps(cmd_dict))


class Card(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("DynamicCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 90))
        shadow.setOffset(0, 6)
        self.setGraphicsEffect(shadow)


class ResponsiveRoad(QWidget):
    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setMinimumHeight(70)
        self.setMaximumHeight(90) 

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        width, height = rect.width(), rect.height()

        painter.fillRect(rect, QColor("#111827"))

        painter.setPen(QPen(QColor("#334155"), 2))
        painter.drawLine(0, 0, width, 0)
        painter.drawLine(0, height, width, height)

        dash_pen = QPen(QColor("#F59E0B")) 
        dash_pen.setWidth(4)
        dash_pen.setStyle(Qt.PenStyle.DashLine)
        painter.setPen(dash_pen)
        
        painter.drawLine(0, int(height * 0.25), width, int(height * 0.25))
        painter.drawLine(0, int(height * 0.75), width, int(height * 0.75))

        painter.setPen(QColor("#94A3B8")) 
        font = QFont("Segoe UI", 16, QFont.Weight.Black)
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 12)
        painter.setFont(font)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "⇦ DRIVEWAY ⇨")


class ResponsiveGate(QWidget):
    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setMinimumHeight(70)
        self.setMaximumHeight(90) 
        self.is_open = False

    def set_state(self, open_state):
        self.is_open = open_state
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        width, height = rect.width(), rect.height()

        pole_width = width * 0.08
        pole_height = height * 0.8
        pole_x = width * 0.1
        pole_y = height * 0.1

        # Draw dark background
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#0F172A"))
        painter.drawRoundedRect(rect, 8, 8)

        # --- THE FIX ---
        if self.is_open:
            # 1. Gate is OPEN: Make the main pole GREEN and draw nothing else
            painter.setBrush(QColor("#10B981")) 
            painter.drawRoundedRect(QRectF(pole_x, pole_y, pole_width, pole_height), 4, 4)
        else:
            # 2. Gate is CLOSED: Draw the GRAY pole
            painter.setBrush(QColor("#64748B"))
            painter.drawRoundedRect(QRectF(pole_x, pole_y, pole_width, pole_height), 4, 4)
            
            # ... and draw the RED horizontal barrier blocking the way
            painter.setBrush(QColor("#EF4444"))
            b_width = width * 0.75
            b_height = pole_width * 0.8
            painter.drawRoundedRect(QRectF(pole_x + pole_width, pole_y + (pole_height / 2) - (b_height / 2), b_width, b_height), 3, 3)

class SpotWidget(Card):
    open_gate_signal = pyqtSignal(int)

    def __init__(self, spot_id):
        super().__init__()
        self.spot_id = spot_id
        self.setMinimumSize(130, 220) 
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(15, 20, 15, 15)
        self.layout.setSpacing(6)

        self.id_label = QLabel(f"P - {spot_id}")
        self.id_label.setObjectName("SpotTitle")

        self.car_indicator = QPushButton()
        self.car_indicator.setFixedSize(46, 46) 
        self.car_indicator.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.car_indicator.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self.status_label = QLabel("AVAILABLE")
        self.dist_label = QLabel("Clear")
        self.dist_label.setObjectName("DistLabel")
        self.gate_status_label = QLabel("GATE: CLOSED")

        self.btn_open = QPushButton(" OPEN GATE")
        self.btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open.setFixedHeight(35)
        
        # --- THE FIX: Connect the button click to the method ---
        self.btn_open.clicked.connect(self.request_open)
        
        icon_path = os.path.join("assets", "btn_gate_up.svg")
        if os.path.exists(icon_path):
            self.btn_open.setIcon(QIcon(icon_path))
            self.btn_open.setIconSize(QSize(18, 18))

        self.layout.addWidget(self.id_label, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.layout.addStretch(1) 
        self.layout.addWidget(self.car_indicator, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.layout.addSpacing(10) 
        self.layout.addWidget(self.status_label, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.layout.addWidget(self.dist_label, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.layout.addWidget(self.gate_status_label, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.layout.addStretch(1) 
        self.layout.addWidget(self.btn_open)
        
        self.update_ui("empty", 0.0, "closed")

    def request_open(self):
        self.gate_status_label.setText("GATE: OPENING...")
        self.gate_status_label.setStyleSheet("font-size: 11px; font-weight: bold; color: #F59E0B; background: transparent;")
        self.open_gate_signal.emit(self.spot_id)

    def update_ui(self, status, dist, gate_state):
        is_empty = (status.lower() == "empty")
        
        color = "#10B981" if is_empty else "#EF4444"
        self.status_label.setText("AVAILABLE" if is_empty else "OCCUPIED")
        self.status_label.setStyleSheet(f"font-weight: 900; font-size: 14px; color: {color}; background-color: transparent;")
        
        self.setStyleSheet(f"#DynamicCard {{ border: 2px solid {color if not is_empty else '#334155'}; }}")

        if is_empty:
            self.car_indicator.setStyleSheet("background-color: #10B981; border-radius: 23px; border: none;")
            icon_path = os.path.join("assets", "icon_empty.svg")
            self.dist_label.setText("Clear")
        else:
            self.car_indicator.setStyleSheet("background-color: #EF4444; border-radius: 23px; border: none;")
            icon_path = os.path.join("assets", "icon_car.svg")
            self.dist_label.setText(f"{dist} cm")

        if os.path.exists(icon_path):
            self.car_indicator.setIcon(QIcon(icon_path))
            self.car_indicator.setIconSize(QSize(26, 26))
        else:
            self.car_indicator.setIcon(QIcon()) # Clear icon if file is missing

        is_gate_open = (gate_state.lower() == "open") if isinstance(gate_state, str) else bool(gate_state)
        gate_color = "#10B981" if is_gate_open else "#EF4444"
        self.gate_status_label.setText("GATE: OPEN" if is_gate_open else "GATE: CLOSED")
        self.gate_status_label.setStyleSheet(f"font-size: 11px; font-weight: bold; color: {gate_color}; background-color: transparent;")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Giza Smart Park - Core Controller")
        
        app_icon_path = os.path.join("assets", "app_icon.png")
        if os.path.exists(app_icon_path):
            self.setWindowIcon(QIcon(app_icon_path))
        
        self.resize(1350, 850)
        self.setStyleSheet(GLOBAL_STYLE)

        self.central = QWidget()
        self.setCentralWidget(self.central)
        self.main_layout = QVBoxLayout(self.central)
        self.main_layout.setContentsMargins(40, 40, 40, 40)
        self.main_layout.setSpacing(25)

        self.header = QHBoxLayout()
        title = QLabel("GIZA SMART PARK")
        title.setStyleSheet("font-size: 32px; font-weight: 900; color: #38BDF8; letter-spacing: 2px; background: transparent;")
        
        self.conn_status_btn = QPushButton(" Connecting...")
        self.conn_status_btn.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.conn_status_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.conn_status_btn.setStyleSheet("""
            background-color: #1E293B; border-radius: 18px; padding: 8px 20px;
            font-size: 14px; font-weight: bold; color: #F59E0B; border: none; text-align: center;
        """)
        
        self.header.addWidget(title)
        self.header.addStretch()
        self.header.addWidget(self.conn_status_btn)
        self.main_layout.addLayout(self.header)

        self.content_layout = QHBoxLayout()
        self.main_layout.addLayout(self.content_layout, stretch=1)

        self.setup_parking_grid()
        self.setup_gate_panel()

        self.mqtt = MqttWorker()
        self.mqtt.connection_status.connect(self.on_conn)
        self.mqtt.parking_updated.connect(self.on_park)
        self.mqtt.gate_updated.connect(self.on_gate)
        self.mqtt.report_updated.connect(self.on_report)
        self.mqtt.start()

    def setup_parking_grid(self):
        self.grid_card = Card()
        grid_vbox = QVBoxLayout(self.grid_card)
        grid_vbox.setContentsMargins(30, 30, 30, 30)
        
        lbl = QLabel("LIVE PARKING LOT")
        lbl.setObjectName("PanelTitle")
        grid_vbox.addWidget(lbl)
        grid_vbox.addSpacing(15)
        
        self.grid = QGridLayout()
        self.grid.setSpacing(20)
        self.grid.setRowStretch(0, 5) 
        self.grid.setRowStretch(1, 1) 
        self.grid.setRowStretch(2, 5) 
        
        for col in range(4):
            self.grid.setColumnStretch(col, 1) 
            
        self.spots = {}
        for i in range(1, 5):
            s = SpotWidget(i)
            # Signal is now properly connected back to the MainWindow
            s.open_gate_signal.connect(self.send_slot_cmd)
            self.spots[i] = s
            self.grid.addWidget(s, 0, i-1)
            
        self.road_visual = ResponsiveRoad()
        self.grid.addWidget(self.road_visual, 1, 0, 1, 4)
        
        for i in range(5, 9):
            s = SpotWidget(i)
            s.open_gate_signal.connect(self.send_slot_cmd)
            self.spots[i] = s
            self.grid.addWidget(s, 2, i-5)
            
        grid_vbox.addLayout(self.grid, stretch=1)
        self.content_layout.addWidget(self.grid_card, stretch=7) 

    def send_slot_cmd(self, slot_id):
        print(f"Sending open command for slot {slot_id}")
        self.mqtt.send_command({"slot": slot_id, "open": True}, topic=TOPIC_SLOT_CMD)

    def setup_gate_panel(self):
        self.side_panel = QVBoxLayout()
        self.side_panel.setSpacing(25)
        
        self.gates_card = Card()
        gates_layout = QVBoxLayout(self.gates_card)
        gates_layout.setContentsMargins(25, 25, 25, 25)
        
        glbl = QLabel("MAIN GATES")
        glbl.setObjectName("PanelTitle")
        gates_layout.addWidget(glbl)
        gates_layout.addSpacing(15)
        
        self.entry_vis = ResponsiveGate()
        self.exit_vis = ResponsiveGate()
        
        # --- ENTRY GATE CONTROLS ---
        lbl_e = QLabel("ENTRY GATE")
        lbl_e.setObjectName("SpotTitle")
        lbl_e.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        entry_btn_layout = QHBoxLayout()
        entry_btn_layout.setContentsMargins(0,0,0,0)
        self.btn_e_open = QPushButton(" OPEN")
        self.btn_e_close = QPushButton(" CLOSE")
        self.btn_e_open.setFixedHeight(35)
        self.btn_e_close.setFixedHeight(35)
        self.btn_e_close.setObjectName("DangerBtn") 
        
        self.btn_e_open.clicked.connect(lambda: self.mqtt.send_command({"entry": True}))
        self.btn_e_close.clicked.connect(lambda: self.mqtt.send_command({"entry": False}))
        
        icon_up = os.path.join("assets", "btn_gate_up.svg")
        icon_down = os.path.join("assets", "btn_gate_down.svg")
        if os.path.exists(icon_up):
            self.btn_e_open.setIcon(QIcon(icon_up))
            self.btn_e_open.setIconSize(QSize(18, 18))
        if os.path.exists(icon_down):
            self.btn_e_close.setIcon(QIcon(icon_down))
            self.btn_e_close.setIconSize(QSize(18, 18))
            
        entry_btn_layout.addWidget(self.btn_e_open)
        entry_btn_layout.addWidget(self.btn_e_close)
        
        gates_layout.addWidget(lbl_e)
        gates_layout.addWidget(self.entry_vis)
        gates_layout.addLayout(entry_btn_layout)
        
        gates_layout.addSpacing(25)
        
        # --- EXIT GATE CONTROLS ---
        lbl_x = QLabel("EXIT GATE")
        lbl_x.setObjectName("SpotTitle")
        lbl_x.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        exit_btn_layout = QHBoxLayout()
        exit_btn_layout.setContentsMargins(0,0,0,0)
        self.btn_x_open = QPushButton(" OPEN")
        self.btn_x_close = QPushButton(" CLOSE")
        self.btn_x_open.setFixedHeight(35)
        self.btn_x_close.setFixedHeight(35)
        self.btn_x_close.setObjectName("DangerBtn") 
        
        self.btn_x_open.clicked.connect(lambda: self.mqtt.send_command({"exit": True}))
        self.btn_x_close.clicked.connect(lambda: self.mqtt.send_command({"exit": False}))
        
        if os.path.exists(icon_up):
            self.btn_x_open.setIcon(QIcon(icon_up))
            self.btn_x_open.setIconSize(QSize(18, 18))
        if os.path.exists(icon_down):
            self.btn_x_close.setIcon(QIcon(icon_down))
            self.btn_x_close.setIconSize(QSize(18, 18))

        exit_btn_layout.addWidget(self.btn_x_open)
        exit_btn_layout.addWidget(self.btn_x_close)
        
        gates_layout.addWidget(lbl_x)
        gates_layout.addWidget(self.exit_vis)
        gates_layout.addLayout(exit_btn_layout)
        gates_layout.addStretch(1) 
        
        self.side_panel.addWidget(self.gates_card, stretch=4)

        # --- SCANNER CONTROLS ---
        self.scanner_card = Card()
        scan_layout = QVBoxLayout(self.scanner_card)
        scan_layout.setContentsMargins(25, 25, 25, 25)
        
        slbl = QLabel("SCANNER")
        slbl.setObjectName("PanelTitle")
        
        self.v_label = QLabel("Detection: None")
        self.v_label.setStyleSheet("font-size: 16px; font-weight: 900; color: #38BDF8; background: transparent;")
        
        self.size_cat_label = QLabel("Class: Waiting...")
        self.size_cat_label.setStyleSheet("font-size: 15px; font-weight: bold; color: #F59E0B; background: transparent;")
        
        self.s_label = QLabel("Sensors: 0 | 0 | 0")
        self.s_label.setStyleSheet("font-size: 14px; color: #94A3B8; font-family: monospace; background: transparent;")
        
        self.btn_m = QPushButton(" FORCE SCAN")
        self.btn_m.setObjectName("DangerBtn")
        self.btn_m.setFixedHeight(35)
        self.btn_m.clicked.connect(lambda: self.mqtt.send_command({"measure": True}))
        
        icon_scan = os.path.join("assets", "btn_scan.svg")
        if os.path.exists(icon_scan):
            self.btn_m.setIcon(QIcon(icon_scan))
            self.btn_m.setIconSize(QSize(18, 18))
        
        scan_layout.addWidget(slbl)
        scan_layout.addSpacing(15)
        scan_layout.addWidget(self.v_label)
        scan_layout.addWidget(self.size_cat_label)
        scan_layout.addWidget(self.s_label)
        scan_layout.addStretch(1)
        scan_layout.addWidget(self.btn_m)
        
        self.side_panel.addWidget(self.scanner_card, stretch=2)
        self.content_layout.addLayout(self.side_panel, stretch=2) 

    def on_conn(self, s):
        if s:
            self.conn_status_btn.setText(" CONNECTED")
            self.conn_status_btn.setStyleSheet("""
                background-color: #1E293B; border-radius: 18px; padding: 8px 20px;
                font-size: 14px; font-weight: bold; color: #10B981; border: none; text-align: center;
            """)
            icon_path = os.path.join("assets", "status_online.svg")
            if os.path.exists(icon_path):
                self.conn_status_btn.setIcon(QIcon(icon_path))
                self.conn_status_btn.setIconSize(QSize(18, 18))
        else:
            self.conn_status_btn.setText(" OFFLINE")
            self.conn_status_btn.setStyleSheet("""
                background-color: #1E293B; border-radius: 18px; padding: 8px 20px;
                font-size: 14px; font-weight: bold; color: #EF4444; border: none; text-align: center;
            """)
            icon_path = os.path.join("assets", "status_offline.svg")
            if os.path.exists(icon_path):
                self.conn_status_btn.setIcon(QIcon(icon_path))
                self.conn_status_btn.setIconSize(QSize(18, 18))

    def on_park(self, data):
        if "spots" in data:
            for s in data["spots"]:
                if s["id"] in self.spots: 
                    self.spots[s["id"]].update_ui(s["status"], s.get("cm", 0.0), s.get("gate", "closed"))

    def on_gate(self, data):
        self.v_label.setText(f"Detection: {data.get('vehicle', 'None')}")
        self.e_state = data.get("entry") == "Open"
        self.x_state = data.get("exit") == "Open"
        
        self.entry_vis.set_state(self.e_state)
        self.exit_vis.set_state(self.x_state)
        
        s = data.get("sensors",)
        if isinstance(s, list) and len(s) >= 3:
             self.s_label.setText(f"Sensors: {s[0]} | {s[1]} | {s[2]}")

    def on_report(self, data):
        self.size_cat_label.setText(f"Class: {data.get('size_category', 'Unknown')}")
        self.v_label.setText(f"Detection: {data.get('detected_type', 'None')}")
        
        dim = data.get("dimensions", {})
        self.s_label.setText(f"Sensors: {dim.get('sensor_left', 0):.1f} | {dim.get('sensor_mid', 0):.1f} | {dim.get('sensor_right', 0):.1f}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())