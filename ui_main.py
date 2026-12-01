# ui_main.py
# 星地链路预算计算器 —— PySide6 主窗口
# 深色/浅色主题、圆角卡片分组、四条链路结果卡、历史记录表格、DeepSeek AI 分析入口
import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QLineEdit, QPushButton, QComboBox, QCheckBox, QScrollArea, QFrame,
    QTableWidget, QTableWidgetItem, QHeaderView, QSplitter, QMessageBox,
    QAbstractItemView, QSizePolicy,
)

from link_budget_calculator import (
    distance_to_ground_station,
    free_space_path_loss,
    calculate_TTC_link_cn0,
    calculate_TTC_link_EbN0,
    calculate_TTC_link_margin,
    calculate_Telemetry_link_cn0,
    calculate_Telemetry_link_EbN0,
    calculate_Telemetry_link_margin,
    calculate_Data_Downlink_pn0_Real,
    calculate_Data_Downlink_pn0_Need,
    calculate_Data_Downlink_link_margin,
    calculate_Data_Uplink_cn0,
    calculate_Data_Uplink_EbN0,
    calculate_Data_Uplink_link_margin,
)
from database.db_manager import save_record, fetch_recent, delete_all_records
from ai_chat import MODEL, DeepSeekChat
from history_manager import ChatHistoryManager
from ui_dialogs import AIChatDialog

# 状态阈值常量
MARGIN_GOOD = 3.0
MARGIN_WARN = 0.0


def resource_path(relative_path):
    """资源路径，兼容开发环境与 PyInstaller 打包环境"""
    if getattr(sys, 'frozen', False):
        base_path = getattr(sys, '_MEIPASS', os.path.dirname(sys.executable))
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


# ==================== 主题配色 ====================
THEMES = {
    "dark": {
        "bg": "#0f1420",
        "panel": "#161c2b",
        "card": "#1b2333",
        "card_hover": "#212b3e",
        "border": "#2a354d",
        "text": "#e6edf3",
        "muted": "#93a1b5",
        "accent": "#4da3ff",
        "accent_text": "#06121f",
        "input_bg": "#0d1526",
        "table_alt": "#141b29",
        "good": "#33d17a",
        "warn": "#f5a623",
        "bad": "#ff5c5c",
    },
    "light": {
        "bg": "#eef2f9",
        "panel": "#ffffff",
        "card": "#ffffff",
        "card_hover": "#f3f7ff",
        "border": "#d5deee",
        "text": "#1b2333",
        "muted": "#5b6b82",
        "accent": "#2a72d4",
        "accent_text": "#ffffff",
        "input_bg": "#f7f9fd",
        "table_alt": "#f4f7fc",
        "good": "#1a9e57",
        "warn": "#d98a00",
        "bad": "#d93838",
    },
}


def build_qss(theme_name):
    """根据主题生成全局 QSS 样式表"""
    c = THEMES.get(theme_name, THEMES["dark"])
    return f"""
    QMainWindow, QDialog, QWidget#centralRoot {{
        background-color: {c['bg']};
        color: {c['text']};
    }}
    QWidget {{
        color: {c['text']};
        font-family: "Microsoft YaHei", "微软雅黑", "Segoe UI", sans-serif;
        font-size: 13px;
    }}
    QScrollArea {{ border: none; background: transparent; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}

    QFrame#card {{
        background-color: {c['card']};
        border: 1px solid {c['border']};
        border-radius: 12px;
    }}
    QFrame#topbar {{
        background-color: {c['panel']};
        border: 1px solid {c['border']};
        border-radius: 12px;
        margin: 8px 8px 0 8px;
    }}
    QFrame#resultCard {{
        background-color: {c['card']};
        border: 1px solid {c['border']};
        border-radius: 12px;
    }}

    QLabel#appTitle {{ font-size: 18px; font-weight: bold; color: {c['text']}; }}
    QLabel#cardTitle {{ font-size: 14px; font-weight: bold; color: {c['text']}; }}
    QLabel#subLabel {{ color: {c['muted']}; font-size: 12px; }}
    QLabel#metaLabel {{ color: {c['muted']}; font-size: 12px; }}
    QLabel#infoLabel {{ color: {c['muted']}; font-size: 12px; padding: 4px; }}
    QLabel#dialogTitle {{ font-size: 18px; font-weight: bold; }}
    QLabel#valueLabel {{
        font-family: "Consolas", "Cascadia Mono", monospace;
        font-size: 19px; font-weight: bold; color: {c['accent']};
    }}
    QLabel#valueLabelDark {{
        font-family: "Consolas", "Cascadia Mono", monospace;
        font-size: 19px; font-weight: bold; color: {c['text']};
    }}
    QLabel#fieldLabel {{ color: {c['muted']}; }}
    QLabel#statusText {{ font-size: 14px; font-weight: bold; }}

    QLineEdit, QComboBox, QTextEdit {{
        background-color: {c['input_bg']};
        border: 1px solid {c['border']};
        border-radius: 8px;
        padding: 5px 8px;
        color: {c['text']};
        selection-background-color: {c['accent']};
    }}
    QLineEdit:focus, QComboBox:focus, QTextEdit:focus {{ border: 1px solid {c['accent']}; }}
    QLineEdit[readOnly="true"] {{ color: {c['muted']}; }}
    QComboBox::drop-down {{ border: none; width: 22px; }}
    QComboBox QAbstractItemView {{
        background-color: {c['panel']};
        border: 1px solid {c['border']};
        selection-background-color: {c['accent']};
        color: {c['text']};
    }}

    QPushButton {{
        background-color: {c['card_hover']};
        border: 1px solid {c['border']};
        border-radius: 8px;
        padding: 7px 14px;
        color: {c['text']};
    }}
    QPushButton:hover {{ border: 1px solid {c['accent']}; }}
    QPushButton:disabled {{ color: {c['muted']}; border-color: {c['border']}; }}
    QPushButton#primaryButton {{
        background-color: {c['accent']};
        color: {c['accent_text']};
        border: none;
        font-weight: bold;
    }}
    QPushButton#accentButton {{
        background-color: {c['card_hover']};
        color: {c['accent']};
        border: 1px solid {c['accent']};
    }}
    QPushButton#ghostButton {{ background-color: transparent; }}
    QPushButton#collapseButton {{
        background-color: transparent;
        border: none;
        text-align: left;
        font-weight: bold;
        color: {c['text']};
    }}

    QCheckBox {{ spacing: 6px; }}
    QCheckBox::indicator {{
        width: 16px; height: 16px;
        border: 1px solid {c['border']};
        border-radius: 4px;
        background: {c['input_bg']};
    }}
    QCheckBox::indicator:checked {{ background: {c['accent']}; border-color: {c['accent']}; }}

    QTableWidget {{
        background-color: {c['panel']};
        alternate-background-color: {c['table_alt']};
        gridline-color: {c['border']};
        border: 1px solid {c['border']};
        border-radius: 8px;
        color: {c['text']};
    }}
    QHeaderView::section {{
        background-color: {c['card_hover']};
        color: {c['muted']};
        border: none;
        border-right: 1px solid {c['border']};
        padding: 6px;
        font-weight: bold;
    }}
    QTableWidget::item:selected {{ background-color: {c['accent']}; color: {c['accent_text']}; }}

    QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: {c['border']}; border-radius: 5px; min-height: 24px; }}
    QScrollBar::handle:vertical:hover {{ background: {c['accent']}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
    QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
    QScrollBar::handle:horizontal {{ background: {c['border']}; border-radius: 5px; min-width: 24px; }}

    QSplitter::handle {{ background: transparent; }}
    QTextBrowser#userBubbleText, QTextBrowser#aiBubbleText {{
        background: transparent; border: none; color: {c['text']};
    }}
    QFrame#userBubble {{ background-color: {c['accent']}; border-radius: 12px; }}
    QFrame#aiBubble {{ background-color: {c['card']}; border: 1px solid {c['border']}; border-radius: 12px; }}
    QScrollArea#chatScroll {{ background: {c['bg']}; border: 1px solid {c['border']}; border-radius: 8px; }}
    QWidget#chatContainer {{ background: {c['bg']}; }}
    """


class MainWindow(QMainWindow):
    """主窗口：参数输入 + 结果展示 + 历史记录 + AI 分析入口"""

    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config = config_manager
        self.setWindowTitle("Satellite-To-Ground Link Budget (4 links)  |  Author: YXJ")
        self.resize(1520, 940)
        self.setMinimumSize(1280, 780)

        # 输入控件与结果引用
        self.entries = {}       # key -> QLineEdit
        self.link_vars = {}     # key -> {a: QLabel, b: QLabel, margin: QLabel}
        self.link_status = {}   # key -> {dot: QLabel, text: QLabel}
        self.results = None     # 最近一次计算结果（供 AI 上下文使用）
        self._history_rows = []

        # AI 相关
        self.chat = DeepSeekChat(api_key=config_manager.get_api_key())
        self.chat_history = ChatHistoryManager()

        # 主题
        self._theme = config_manager.get_theme()

        # 加载配置（deep merge 默认配置）
        self.load_config()

        # 构建界面
        self._build_ui()
        self.apply_theme(self._theme)
        self._restore_ai_state()
        self.refresh_history()

    # ==================== 配置加载 ====================
    def _deep_merge(self, default, custom):
        """深合并默认配置与用户配置（与原版一致）"""
        if not isinstance(default, dict) or not isinstance(custom, dict):
            return custom if custom is not None else default
        result = default.copy()
        for key, value in custom.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        return result

    def load_config(self):
        """加载 YAML 配置并与内置默认值深合并；失败时回退默认值并打印告警"""
        default_config = {
            'satellite': {
                'telemetry_eirp_dBm': 28.0,
                'data_eirp_dBm': 30.0,
                'sat_gt_dB/K': -40.0,
                'orbit': {'altitude_km': 500, 'inclination_deg': 97.4},
                'frequency': {
                    'TTC_freq_ghz': 7.2385,
                    'Telemetry_freq_ghz': 8.350,
                    'Data_Uplink_freq_ghz': 7.5,
                    'Data_Downlink_freq_ghz': 8.0,
                },
                'rate': {
                    'TTC_rate_bps': 2000,
                    'Telemetry_rate_bps': 4096,
                    'Data_Upload_rate_Mbps': 1.0,
                    'Data_Transmission_rate_Mbps': 5.0
                }
            },
            'ground_station': {
                'elevation_deg': 5.0,
                '13m': {'eirp_dBW': 74.50, 'gt_dB/K': 35.50},
                '12m': {'eirp_dBW': 72.00, 'gt_dB/K': 35.00},
                '7.5m': {'eirp_dBW': 68.00, 'gt_dB/K': 30.50},
                '4.5m': {'eirp_dBW': 64.00, 'gt_dB/K': 26.00},
                '1.8m': {'eirp_dBW': 57.30, 'gt_dB/K': 18.00}
            },
            'condition': {
                'atmospheric_attenuation': 2.0,
                'rain_attenuation': 0.5,
                'polarization_loss': 1.0,
                'feed_loss': 1.5,
                'decoding_loss': 2.5,
                'coding_gain': 3.0,
                'EbN0_QPSK_theory': 8.4,
                'Data_Uplink_power_split_ratio_Loss': 0.0
            },
            'physical_constants': {
                'Earth_Radius_Km': 6378.137,
                'Boltzmann_constant': -198.60
            }
        }
        try:
            loaded = self.config.load_yaml()
            if not loaded:
                raise ValueError("YAML 内容为空")
            self.cfg = self._deep_merge(default_config, loaded)
        except Exception as e:
            print(f"⚠️ YAML加载失败，使用默认配置: {e}")
            self.cfg = default_config

    # ==================== 界面构建 ====================
    def _build_ui(self):
        root = QWidget()
        root.setObjectName("centralRoot")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(8, 8, 8, 8)
        outer.setSpacing(8)

        # 顶部工具条（AI 相关 + 主题）
        outer.addWidget(self._build_topbar())

        # 左参数区 + 右结果区
        left = self._build_left_panel()
        right = self._build_right_panel()
        hor = QSplitter(Qt.Horizontal)
        hor.addWidget(left)
        hor.addWidget(right)
        hor.setStretchFactor(0, 2)
        hor.setStretchFactor(1, 1)
        hor.setSizes([900, 560])

        # 底部历史记录
        history = self._build_history_panel()

        vert = QSplitter(Qt.Vertical)
        vert.addWidget(hor)
        vert.addWidget(history)
        vert.setStretchFactor(0, 3)
        vert.setStretchFactor(1, 1)
        vert.setSizes([620, 260])
        outer.addWidget(vert, 1)

    # ---------- 顶部工具条 ----------
    def _build_topbar(self):
        bar = QFrame()
        bar.setObjectName("topbar")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(10)

        title = QLabel("Satellite-To-Ground Link Budget")
        title.setObjectName("appTitle")
        lay.addWidget(title)
        lay.addSpacing(16)

        # AI 启用复选框
        self.ai_checkbox = QCheckBox("启用 AI 分析")
        self.ai_checkbox.stateChanged.connect(self._on_ai_toggle)
        lay.addWidget(self.ai_checkbox)

        # API Key 输入 + 回显切换 + 保存/清除
        lay.addWidget(QLabel("DeepSeek API Key："))
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        self.api_key_edit.setPlaceholderText("sk-...")
        self.api_key_edit.setMinimumWidth(260)
        lay.addWidget(self.api_key_edit)

        self.eye_btn = QPushButton("👁")
        self.eye_btn.setToolTip("显示/隐藏 API Key")
        self.eye_btn.setFixedWidth(44)
        self.eye_btn.clicked.connect(self._toggle_key_echo)
        lay.addWidget(self.eye_btn)

        self.save_key_btn = QPushButton("保存")
        self.save_key_btn.clicked.connect(self._save_api_key)
        lay.addWidget(self.save_key_btn)

        self.clear_key_btn = QPushButton("清除")
        self.clear_key_btn.setObjectName("ghostButton")
        self.clear_key_btn.clicked.connect(self._clear_api_key)
        lay.addWidget(self.clear_key_btn)

        self.open_ai_btn = QPushButton("🤖 打开 AI 对话")
        self.open_ai_btn.setObjectName("accentButton")
        self.open_ai_btn.clicked.connect(self._open_ai_dialog)
        lay.addWidget(self.open_ai_btn)

        lay.addStretch(1)

        self.theme_btn = QPushButton("🌙 切换主题")
        self.theme_btn.clicked.connect(self._toggle_theme)
        lay.addWidget(self.theme_btn)
        return bar

    # ---------- 卡片工具 ----------
    def _make_card(self, title):
        card = QFrame()
        card.setObjectName("card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)
        lbl = QLabel(title)
        lbl.setObjectName("cardTitle")
        lay.addWidget(lbl)
        return card, lay

    @staticmethod
    def _new_entry(default, readonly=False):
        e = QLineEdit()
        e.setText(str(default))
        e.setMinimumWidth(120)
        if readonly:
            e.setReadOnly(True)
            e.setProperty("readOnly", True)
        return e

    def _add_field(self, grid, row, col, label, key, default, readonly=False):
        lbl = QLabel(label)
        lbl.setObjectName("fieldLabel")
        lbl.setMinimumWidth(120)
        entry = self._new_entry(default, readonly)
        grid.addWidget(lbl, row, col * 2)
        grid.addWidget(entry, row, col * 2 + 1)
        self.entries[key] = entry
        return entry

    # ---------- 左参数区 ----------
    def _build_left_panel(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        v = QVBoxLayout(container)
        v.setContentsMargins(4, 4, 4, 4)
        v.setSpacing(12)
        scroll.setWidget(container)

        sat = self.cfg['satellite']
        orbit = sat['orbit']
        freq = sat['frequency']
        rate = sat['rate']
        cond = self.cfg['condition']
        gs = self.cfg['ground_station']

        # ---- 卫星与轨道 ----
        card, cl = self._make_card("📡 卫星与轨道")
        g = QGridLayout()
        g.setHorizontalSpacing(10)
        g.setVerticalSpacing(8)
        g.setColumnStretch(1, 1)
        g.setColumnStretch(3, 1)
        sat_fields = [
            ("遥测EIRP (dBm)", "telemetry_eirp_dBm", sat['telemetry_eirp_dBm']),
            ("数传EIRP (dBm)", "data_eirp_dBm", sat['data_eirp_dBm']),
            ("卫星G/T (dB/K)", "sat_gt_dB/K", sat['sat_gt_dB/K']),
            ("轨道高度 (km)", "altitude_km", orbit['altitude_km']),
            ("轨道倾角 (deg)", "inclination_deg", orbit['inclination_deg']),
        ]
        for i, (label, key, default) in enumerate(sat_fields):
            self._add_field(g, i // 2, i % 2, label, key, default)
        cl.addLayout(g)
        v.addWidget(card)

        # ---- 链路频率与速率 ----
        card, cl = self._make_card("📶 链路频率与速率")
        g = QGridLayout()
        g.setHorizontalSpacing(10)
        g.setVerticalSpacing(8)
        g.setColumnStretch(1, 1)
        g.setColumnStretch(3, 1)
        freq_fields = [
            ("遥控上行频率 (GHz)", "TTC_freq_ghz", freq['TTC_freq_ghz']),
            ("遥控速率 (bps)", "TTC_rate_bps", rate['TTC_rate_bps']),
            ("遥测下行频率 (GHz)", "Telemetry_freq_ghz", freq['Telemetry_freq_ghz']),
            ("遥测速率 (bps)", "Telemetry_rate_bps", rate['Telemetry_rate_bps']),
            ("上注上行频率 (GHz)", "Data_Uplink_freq_ghz", freq['Data_Uplink_freq_ghz']),
            ("上注速率 (Mbps)", "Data_Upload_rate_Mbps", rate['Data_Upload_rate_Mbps']),
            ("数传下行频率 (GHz)", "Data_Downlink_freq_ghz", freq['Data_Downlink_freq_ghz']),
            ("数传速率 (Mbps)", "Data_Transmission_rate_Mbps", rate['Data_Transmission_rate_Mbps']),
        ]
        for i, (label, key, default) in enumerate(freq_fields):
            self._add_field(g, i // 2, i % 2, label, key, default)
        cl.addLayout(g)
        v.addWidget(card)

        # ---- 地面站 ----
        card, cl = self._make_card("🏢 地面站")
        g = QGridLayout()
        g.setHorizontalSpacing(10)
        g.setVerticalSpacing(8)
        g.setColumnStretch(1, 1)

        station_names = list(gs.keys())
        if 'elevation_deg' in station_names:
            station_names.remove('elevation_deg')
        self.station_combo = QComboBox()
        self.station_combo.addItems(station_names)
        self.station_combo.currentTextChanged.connect(self.on_station_change)

        lbl = QLabel("站点")
        lbl.setObjectName("fieldLabel")
        lbl.setMinimumWidth(120)
        g.addWidget(lbl, 0, 0)
        g.addWidget(self.station_combo, 0, 1)

        self.gs_eirp = self._new_entry(gs[station_names[0]]['eirp_dBW'])
        self.gs_gt = self._new_entry(gs[station_names[0]]['gt_dB/K'])
        self.elev_entry = self._new_entry(gs['elevation_deg'])
        self.entries["elevation_deg"] = self.elev_entry

        def _gs_row(row, label, widget):
            l = QLabel(label)
            l.setObjectName("fieldLabel")
            l.setMinimumWidth(120)
            g.addWidget(l, row, 0)
            g.addWidget(widget, row, 1)

        _gs_row(1, "仰角 (deg)", self.elev_entry)
        _gs_row(2, "EIRP (dBW)", self.gs_eirp)
        _gs_row(3, "G/T (dB/K)", self.gs_gt)
        cl.addLayout(g)
        v.addWidget(card)

        # ---- 链路损耗 ----
        card, cl = self._make_card("🌧️ 链路损耗")
        g = QGridLayout()
        g.setHorizontalSpacing(10)
        g.setVerticalSpacing(8)
        g.setColumnStretch(1, 1)
        loss_fields = [
            ("大气衰减 (dB)", "atmospheric_attenuation", cond['atmospheric_attenuation']),
            ("极化损耗 (dB)", "polarization_loss", cond['polarization_loss']),
            ("解码损失 (dB)", "decoding_loss", cond['decoding_loss']),
            ("编码增益 (dB)", "coding_gain", cond['coding_gain']),
        ]
        for i, (label, key, default) in enumerate(loss_fields):
            self._add_field(g, i, 0, label, key, default)
        cl.addLayout(g)
        v.addWidget(card)

        # ---- 高级参数（可折叠）----
        card, cl = self._make_card("⚙️ 高级参数")
        self.adv_toggle = QPushButton("🔽 高级参数（点击折叠）")
        self.adv_toggle.setObjectName("collapseButton")
        self.adv_toggle.clicked.connect(self._toggle_advanced)
        cl.addWidget(self.adv_toggle)

        self.adv_content = QWidget()
        ag = QGridLayout(self.adv_content)
        ag.setContentsMargins(0, 0, 0, 0)
        ag.setHorizontalSpacing(10)
        ag.setVerticalSpacing(8)
        ag.setColumnStretch(1, 1)
        ag.setColumnStretch(3, 1)
        adv_fields = [
            ("BPSK理论EbN0 (dB)", "EbN0_BPSK_theory", 10.5, False),
            ("QPSK理论EbN0 (dB)", "EbN0_QPSK_theory", cond.get('EbN0_QPSK_theory', 8.4), False),
            ("遥控功率分配损耗(dB)", "TTC_power_split", 0.0, False),
            ("遥测功率分配损耗(dB)", "Telemetry_power_split", 0.0, False),
            ("上注功率分配损耗(dB)", "Data_Uplink_power_split_ratio_Loss",
             cond.get('Data_Uplink_power_split_ratio_Loss', 0.0), False),
            ("地球半径 (km)", "Earth_Radius_Km", self.cfg['physical_constants']['Earth_Radius_Km'], True),
            ("玻尔兹曼 (dBm/Hz/K)", "Boltzmann_constant", self.cfg['physical_constants']['Boltzmann_constant'], True),
        ]
        for i, (label, key, default, ro) in enumerate(adv_fields):
            self._add_field(ag, i // 2, i % 2, label, key, default, readonly=ro)
        self.adv_visible = True
        cl.addWidget(self.adv_content)
        v.addWidget(card)

        v.addStretch(1)
        return scroll

    # ---------- 右结果区 ----------
    def _build_right_panel(self):
        panel = QWidget()
        g = QGridLayout(panel)
        g.setContentsMargins(4, 4, 4, 4)
        g.setSpacing(10)
        g.setColumnStretch(0, 1)
        g.setColumnStretch(1, 1)
        g.setRowStretch(0, 1)
        g.setRowStretch(1, 1)

        link_configs = [
            {"name": "遥控上行", "key": "ttc"},
            {"name": "上注上行", "key": "data_up"},
            {"name": "遥测下行", "key": "tele"},
            {"name": "数传下行", "key": "data_down"},
        ]
        for idx, cfg in enumerate(link_configs):
            row = idx // 2
            col = idx % 2
            g.addWidget(self._build_result_card(cfg["name"], cfg["key"]), row, col)
        return panel

    def _build_result_card(self, name, key):
        card = QFrame()
        card.setObjectName("resultCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(6)

        title = QLabel(f"📡 {name} 结果")
        title.setObjectName("cardTitle")
        lay.addWidget(title)

        if key == 'data_down':
            items = [("P/N0_Real (dBHz)", "a"), ("P/N0_Need (dBHz)", "b"), ("链路余量 (dB)", "margin")]
        else:
            items = [("C/N0 (dBHz)", "a"), ("Eb/N0 (dB)", "b"), ("链路余量 (dB)", "margin")]

        vars_dict = {}
        for i, (label, var_key) in enumerate(items):
            row = QHBoxLayout()
            lbl = QLabel(label)
            lbl.setObjectName("fieldLabel")
            value = QLabel("---")
            value.setObjectName("valueLabel" if var_key == "margin" else "valueLabelDark")
            value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            row.addWidget(lbl)
            row.addStretch(1)
            row.addWidget(value)
            lay.addLayout(row)
            vars_dict[var_key] = value

        # 状态指示（圆点 + 文本）
        status_row = QHBoxLayout()
        dot = QLabel()
        dot.setFixedSize(14, 14)
        dot.setStyleSheet("background:#8a94a6;border-radius:7px;")
        status_text = QLabel("等待计算")
        status_text.setObjectName("statusText")
        status_row.addWidget(dot)
        status_row.addWidget(status_text)
        status_row.addStretch(1)
        lay.addSpacing(4)
        lay.addLayout(status_row)

        lay.addStretch(1)
        self.link_vars[key] = vars_dict
        self.link_status[key] = {"dot": dot, "text": status_text}
        return card

    # ---------- 底部历史 ----------
    def _build_history_panel(self):
        card, cl = self._make_card("📜 历史记录（双击行回填参数）")

        btn_row = QHBoxLayout()
        self.calc_btn = QPushButton("🚀 计算并保存")
        self.calc_btn.setObjectName("primaryButton")
        self.calc_btn.setMinimumHeight(42)
        self.calc_btn.clicked.connect(self.calculate)
        self.clear_hist_btn = QPushButton("🗑️ 清空历史")
        self.clear_hist_btn.setObjectName("ghostButton")
        self.clear_hist_btn.setMinimumHeight(42)
        self.clear_hist_btn.clicked.connect(self.clear_history)
        btn_row.addWidget(self.calc_btn)
        btn_row.addWidget(self.clear_hist_btn)
        btn_row.addStretch(1)
        cl.addLayout(btn_row)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(
            ["ID", "链路", "时间", "高度", "频率", "EIRP", "余量", "状态"]
        )
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.itemDoubleClicked.connect(self._on_history_double_click)
        cl.addWidget(self.table, 1)
        return card

    # ==================== 高级参数折叠 ====================
    def _toggle_advanced(self):
        """展开/折叠高级参数区，按钮文字随状态变化"""
        if self.adv_visible:
            self.adv_content.setVisible(False)
            self.adv_toggle.setText("▶ 高级参数（点击展开）")
            self.adv_visible = False
        else:
            self.adv_content.setVisible(True)
            self.adv_toggle.setText("🔽 高级参数（点击折叠）")
            self.adv_visible = True

    # ==================== 主题 ====================
    def apply_theme(self, theme_name):
        self._theme = theme_name
        self.setStyleSheet(build_qss(theme_name))
        self.theme_btn.setText("☀️ 切换浅色" if theme_name == "dark" else "🌙 切换深色")

    def _toggle_theme(self):
        new_theme = "light" if self._theme == "dark" else "dark"
        self.config.set_theme(new_theme)
        self.apply_theme(new_theme)

    # ==================== AI 相关 ====================
    def _restore_ai_state(self):
        enabled = self.config.get_ai_enabled()
        self.ai_checkbox.setChecked(enabled)
        key = self.config.get_api_key()
        if key:
            self.api_key_edit.setText(key)
        self._update_ai_state()

    def _on_ai_toggle(self, _state=None):
        self.config.set_ai_enabled(self.ai_checkbox.isChecked())
        self._update_ai_state()

    def _update_ai_state(self):
        """未勾选时 AI 相关按钮/输入区保持禁用态"""
        enabled = self.ai_checkbox.isChecked()
        for w in (self.api_key_edit, self.eye_btn, self.save_key_btn, self.clear_key_btn, self.open_ai_btn):
            w.setEnabled(enabled)

    def _toggle_key_echo(self):
        if self.api_key_edit.echoMode() == QLineEdit.Password:
            self.api_key_edit.setEchoMode(QLineEdit.Normal)
        else:
            self.api_key_edit.setEchoMode(QLineEdit.Password)

    def _save_api_key(self):
        key = self.api_key_edit.text().strip()
        if not key:
            QMessageBox.warning(self, "提示", "请输入 DeepSeek API Key 后再保存。")
            return
        if self.config.set_api_key(key):
            self.chat.set_api_key(key)
            QMessageBox.information(self, "已保存", "API Key 已加密保存到本地。")
        else:
            QMessageBox.critical(self, "保存失败", "API Key 保存失败，请重试。")

    def _clear_api_key(self):
        if QMessageBox.question(self, "确认清除", "确定要清除本地保存的 API Key 吗？") != QMessageBox.Yes:
            return
        self.config.clear_api_key()
        self.chat.set_api_key(None)
        self.api_key_edit.clear()
        QMessageBox.information(self, "已清除", "本地 API Key 已清除。")

    def _open_ai_dialog(self):
        if not self.ai_checkbox.isChecked():
            QMessageBox.information(self, "未启用", "请先勾选“启用 AI 分析”。")
            return
        if not self.chat.api_key:
            QMessageBox.warning(self, "缺少 API Key", "请先填写并保存 DeepSeek API Key。")
            return
        context = self._current_results_context()
        dlg = AIChatDialog(self.config, self.chat, context, self.chat_history, parent=self)
        dlg.exec()

    # ==================== 计算逻辑 ====================
    def on_station_change(self, choice):
        """切换站点时刷新地面站 EIRP / G/T"""
        data = self.cfg['ground_station'].get(choice)
        if not data:
            return
        self.gs_eirp.setText(str(data['eirp_dBW']))
        self.gs_gt.setText(str(data['gt_dB/K']))

    def _gather_inputs(self):
        e = self.entries
        return {
            'telemetry_eirp': float(e["telemetry_eirp_dBm"].text()),
            'data_eirp': float(e["data_eirp_dBm"].text()),
            'sat_gt': float(e["sat_gt_dB/K"].text()),
            'altitude': float(e["altitude_km"].text()),
            'ttc_freq': float(e["TTC_freq_ghz"].text()),
            'tele_freq': float(e["Telemetry_freq_ghz"].text()),
            'uplink_freq': float(e["Data_Uplink_freq_ghz"].text()),
            'downlink_freq': float(e["Data_Downlink_freq_ghz"].text()),
            'ttc_rate': int(e["TTC_rate_bps"].text()),
            'tele_rate': int(e["Telemetry_rate_bps"].text()),
            'uplink_rate_mbps': float(e["Data_Upload_rate_Mbps"].text()),
            'downlink_rate_mbps': float(e["Data_Transmission_rate_Mbps"].text()),
            'elevation': float(e["elevation_deg"].text()),
            'atmos_loss': float(e["atmospheric_attenuation"].text()),
            'pol_loss': float(e["polarization_loss"].text()),
            'dec_loss': float(e["decoding_loss"].text()),
            'coding_gain': float(e["coding_gain"].text()),
            'ebno_bpsk': float(e["EbN0_BPSK_theory"].text()),
            'ebno_qpsk': float(e["EbN0_QPSK_theory"].text()),
            'ttc_split': float(e["TTC_power_split"].text()),
            'tele_split': float(e["Telemetry_power_split"].text()),
            'uplink_split': float(e["Data_Uplink_power_split_ratio_Loss"].text()),
            'gs_eirp_dBW': float(self.gs_eirp.text()),
            'gs_gt': float(self.gs_gt.text()),
        }

    def _compute(self, p):
        """核心计算，返回 (结果字典, AI 上下文用的结果摘要字典)；算法与原版完全等价"""
        dist = distance_to_ground_station(p['altitude'], p['elevation'])
        fspl_ttc = free_space_path_loss(p['ttc_freq'], dist)
        fspl_tele = free_space_path_loss(p['tele_freq'], dist)
        fspl_uplink = free_space_path_loss(p['uplink_freq'], dist)
        fspl_downlink = free_space_path_loss(p['downlink_freq'], dist)

        gs_eirp_dBm = p['gs_eirp_dBW'] + 30.0
        uplink_rate_bps = int(p['uplink_rate_mbps'] * 1e6)
        downlink_rate_bps = int(p['downlink_rate_mbps'] * 1e6)

        # TTC
        ttc_cn0 = calculate_TTC_link_cn0(gs_eirp_dBm, p['sat_gt'], fspl_ttc, p['pol_loss'], p['atmos_loss'])
        ttc_en0 = calculate_TTC_link_EbN0(ttc_cn0, p['ttc_rate'], p['ttc_split'])
        ttc_margin = calculate_TTC_link_margin(ttc_en0, p['ebno_bpsk'], p['dec_loss'])

        # 上注
        uplink_cn0 = calculate_Data_Uplink_cn0(gs_eirp_dBm, p['sat_gt'], fspl_uplink, p['pol_loss'], p['atmos_loss'])
        uplink_en0 = calculate_Data_Uplink_EbN0(uplink_cn0, uplink_rate_bps, p['uplink_split'])
        uplink_margin = calculate_Data_Uplink_link_margin(uplink_en0, p['ebno_bpsk'], p['dec_loss'], p['coding_gain'])

        # 遥测
        tele_cn0 = calculate_Telemetry_link_cn0(p['telemetry_eirp'], p['gs_gt'], fspl_tele, p['pol_loss'], p['atmos_loss'])
        tele_en0 = calculate_Telemetry_link_EbN0(tele_cn0, p['tele_rate'], p['tele_split'])
        tele_margin = calculate_Telemetry_link_margin(tele_en0, p['ebno_bpsk'], p['dec_loss'])

        # 数传
        pn0_real = calculate_Data_Downlink_pn0_Real(p['data_eirp'], p['gs_gt'], fspl_downlink, p['pol_loss'], p['atmos_loss'])
        pn0_need = calculate_Data_Downlink_pn0_Need(downlink_rate_bps, p['coding_gain'], p['dec_loss'], p['ebno_qpsk'])
        data_down_margin = calculate_Data_Downlink_link_margin(pn0_real, pn0_need)

        results = {
            'dist': dist, 'fspl_ttc': fspl_ttc, 'fspl_tele': fspl_tele,
            'fspl_uplink': fspl_uplink, 'fspl_downlink': fspl_downlink,
            'gs_eirp_dBm': gs_eirp_dBm,
            'uplink_rate_bps': uplink_rate_bps, 'downlink_rate_bps': downlink_rate_bps,
            'ttc_cn0': float(ttc_cn0), 'ttc_en0': float(ttc_en0), 'ttc_margin': float(ttc_margin),
            'uplink_cn0': float(uplink_cn0), 'uplink_en0': float(uplink_en0), 'uplink_margin': float(uplink_margin),
            'tele_cn0': float(tele_cn0), 'tele_en0': float(tele_en0), 'tele_margin': float(tele_margin),
            'pn0_real': float(pn0_real), 'pn0_need': float(pn0_need), 'data_down_margin': float(data_down_margin),
        }

        def status_of(m):
            return "✅ 良好" if m > MARGIN_GOOD else ("⚠️ 临界" if m > MARGIN_WARN else "❌ 中断")

        context = {
            "altitude_km": p['altitude'],
            "elevation_deg": p['elevation'],
            "distance_km": float(dist),
            "frequency_ghz": {
                "遥控上行": p['ttc_freq'], "上注上行": p['uplink_freq'],
                "遥测下行": p['tele_freq'], "数传下行": p['downlink_freq'],
            },
            "links": {
                "TTC": {"cn0": results['ttc_cn0'], "en0": results['ttc_en0'],
                        "margin": results['ttc_margin'], "status": status_of(results['ttc_margin']),
                        "rate_label": f"{p['ttc_rate']} bps"},
                "Data_Uplink": {"cn0": results['uplink_cn0'], "en0": results['uplink_en0'],
                                "margin": results['uplink_margin'], "status": status_of(results['uplink_margin']),
                                "rate_label": f"{p['uplink_rate_mbps']} Mbps"},
                "Telemetry": {"cn0": results['tele_cn0'], "en0": results['tele_en0'],
                              "margin": results['tele_margin'], "status": status_of(results['tele_margin']),
                              "rate_label": f"{p['tele_rate']} bps"},
                "Data_Downlink": {"pn0_real": results['pn0_real'], "pn0_need": results['pn0_need'],
                                  "margin": results['data_down_margin'], "status": status_of(results['data_down_margin']),
                                  "rate_label": f"{p['downlink_rate_mbps']} Mbps"},
            },
        }
        return results, context

    def _status_color(self, margin):
        c = THEMES[self._theme]
        if margin > MARGIN_GOOD:
            return c["good"], "✅ 良好"
        if margin > MARGIN_WARN:
            return c["warn"], "⚠️ 临界"
        return c["bad"], "❌ 中断"

    def _update_link_display(self, r):
        def update(key, v1, v2, margin, unit2="dB", unit1="dBHz"):
            vd = self.link_vars[key]
            vd["a"].setText(f"{v1:.3f} {unit1}")
            vd["b"].setText(f"{v2:.3f} {unit2}")
            vd["margin"].setText(f"{margin:.3f} dB")
            color, text = self._status_color(margin)
            self.link_status[key]["dot"].setStyleSheet(f"background:{color};border-radius:7px;")
            self.link_status[key]["text"].setText(f"状态：{text}")
            self.link_status[key]["text"].setStyleSheet(f"color:{color};")

        update("ttc", r['ttc_cn0'], r['ttc_en0'], r['ttc_margin'])
        update("data_up", r['uplink_cn0'], r['uplink_en0'], r['uplink_margin'])
        update("tele", r['tele_cn0'], r['tele_en0'], r['tele_margin'])
        update("data_down", r['pn0_real'], r['pn0_need'], r['data_down_margin'], unit1="dBHz", unit2="dBHz")

    def _set_all_status(self, text, color="#ff5c5c"):
        for key in self.link_status:
            self.link_status[key]["dot"].setStyleSheet(f"background:{color};border-radius:7px;")
            self.link_status[key]["text"].setText(text)
            self.link_status[key]["text"].setStyleSheet(f"color:{color};")

    def _save_records(self, r, p):
        def save_one(link_type, freq, eirp, gt, rate, margin, status, cn0=0, en0=0):
            record = {
                'link_type': link_type,
                'altitude': p['altitude'],
                'elevation': p['elevation'],
                'frequency': freq,
                'eirp': eirp,
                'gt': gt,
                'rate': rate,
                'decoding_loss': p['dec_loss'],
                'distance': r['dist'],
                'fspl': r['fspl_ttc'] if link_type in ['TTC', 'Data_Uplink'] else (
                    r['fspl_tele'] if link_type == 'Telemetry' else r['fspl_downlink']),
                'cn0': cn0,
                'en0': en0,
                'margin': margin,
                'status': status,
            }
            save_record(record)

        def get_status_text(m):
            return "✅ 良好" if m > MARGIN_GOOD else ("⚠️ 临界" if m > MARGIN_WARN else "❌ 中断")

        save_one('TTC', p['ttc_freq'], r['gs_eirp_dBm'], p['sat_gt'], p['ttc_rate'],
                 r['ttc_margin'], get_status_text(r['ttc_margin']), r['ttc_cn0'], r['ttc_en0'])
        save_one('Data_Uplink', p['uplink_freq'], r['gs_eirp_dBm'], p['sat_gt'], r['uplink_rate_bps'],
                 r['uplink_margin'], get_status_text(r['uplink_margin']), r['uplink_cn0'], r['uplink_en0'])
        save_one('Telemetry', p['tele_freq'], p['telemetry_eirp'], p['gs_gt'], p['tele_rate'],
                 r['tele_margin'], get_status_text(r['tele_margin']), r['tele_cn0'], r['tele_en0'])
        save_one('Data_Downlink', p['downlink_freq'], p['data_eirp'], p['gs_gt'], r['downlink_rate_bps'],
                 r['data_down_margin'], get_status_text(r['data_down_margin']), r['pn0_real'], r['pn0_need'])

    def calculate(self):
        """计算并保存：异常时在四个状态位显示错误信息"""
        try:
            p = self._gather_inputs()
        except Exception as e:
            self._set_all_status(f"❌ 错误：{e}")
            return
        try:
            r, context = self._compute(p)
            self._update_link_display(r)
            self._save_records(r, p)
            self.results = context
            self.refresh_history()
        except Exception as e:
            self._set_all_status(f"❌ 错误：{e}")

    def _current_results_context(self):
        """获取当前链路结果摘要文本（供 AI 上下文）；失败时返回空串"""
        try:
            if self.results is None:
                p = self._gather_inputs()
                _r, self.results = self._compute(p)
            return self.chat.build_result_context(self.results)
        except Exception as e:
            print(f"⚠️ 构建链路结果上下文失败: {e}")
            return ""

    # ==================== 历史记录 ====================
    def refresh_history(self):
        rows = fetch_recent(limit=30)
        self._history_rows = rows
        self.table.setRowCount(0)
        for row in rows:
            data = [
                str(row[0]),
                row[2],
                (row[1][5:16] if isinstance(row[1], str) and len(row[1]) > 16 else row[1]),
                f"{row[3]:.1f}",
                f"{row[5]:.2f}",
                f"{row[6]:.1f}",
                f"{row[9]:.2f}",
                row[10],
            ]
            r = self.table.rowCount()
            self.table.insertRow(r)
            for col, text in enumerate(data):
                item = QTableWidgetItem(str(text))
                if col == 0:
                    item.setData(Qt.UserRole, row)
                self.table.setItem(r, col, item)

    def _on_history_double_click(self, item):
        if item is None:
            return
        row = item.data(Qt.UserRole) or self.table.item(item.row(), 0).data(Qt.UserRole)
        if row:
            self.load_history_to_input(row)

    def load_history_to_input(self, row):
        """双击历史行回填参数（与原版规则一致）"""
        try:
            self.entries["altitude_km"].setText(str(row[3]))
            self.entries["elevation_deg"].setText(str(row[4]))
            if row[2] in ['TTC', 'Data_Uplink']:
                self.entries["TTC_freq_ghz"].setText(str(row[5]))
            else:
                self.entries["Telemetry_freq_ghz"].setText(str(row[5]))
            if row[2] == 'Telemetry':
                self.entries["telemetry_eirp_dBm"].setText(str(row[6]))
            elif row[2] == 'Data_Downlink':
                self.entries["data_eirp_dBm"].setText(str(row[6]))
            self.entries["sat_gt_dB/K"].setText(str(row[7]))
            color = THEMES[self._theme]["good"]
            self.link_status['ttc']["dot"].setStyleSheet(f"background:{color};border-radius:7px;")
            self.link_status['ttc']["text"].setText("✅ 已加载历史参数，点击计算")
            self.link_status['ttc']["text"].setStyleSheet(f"color:{color};")
        except Exception as e:
            color = THEMES[self._theme]["warn"]
            self.link_status['ttc']["text"].setText(f"⚠️ 加载失败：{e}")
            self.link_status['ttc']["text"].setStyleSheet(f"color:{color};")

    def clear_history(self):
        """清空历史（二次确认）"""
        if QMessageBox.question(self, "确认清空", "确定要删除所有历史记录吗？") == QMessageBox.Yes:
            delete_all_records()
            self.refresh_history()
            self._set_all_status("🗑️ 历史已清空", THEMES[self._theme]["muted"])
