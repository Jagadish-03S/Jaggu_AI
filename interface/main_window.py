"""Main desktop window for JAGGU AI (Phase 1: UI, AI Chat, and Voice)."""

from datetime import datetime
from pathlib import Path
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QStackedWidget,
    QStyle,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from browser.playwright_agent import navigate_and_read
from computer.app_launcher import get_approved_app_names, open_approved_app
from computer.input_controller import click_mouse, move_mouse, press_hotkey, type_text
from computer.ocr_engine import extract_text
from core.safety import safety_manager
from computer.screen_capture import (
    capture_screen,
    encode_image_base64,
    get_active_window_title,
)

from core.ai_client import AIClient
from core.config import AppConfig, ENV_PATH
from interface.theme import DARK_NAVY_QSS
from interface.widgets import ChatBubble, VoiceWaveformWidget
from memory.sqlite_store import MemoryStore
from voice.speech_recognizer import SpeechRecognitionWorker
from voice.tts_engine import TTSEngine


class AIWorker(QThread):
    """Background thread for non-blocking OpenAI chat completions."""

    response_ready = Signal(str)

    def __init__(self, ai_client: AIClient, prompt: str, parent=None) -> None:
        super().__init__(parent)
        self.ai_client = ai_client
        self.prompt = prompt

    def run(self) -> None:
        reply = self.ai_client.send_message(self.prompt)
        self.response_ready.emit(reply)


class VisionWorker(QThread):
    """Background thread for screen capture, OCR, and optional AI vision analysis."""

    vision_ready = Signal(str, str, str, str)  # image_path, window_title, ocr_text, ai_reply
    vision_error = Signal(str)

    def __init__(
        self,
        ai_client: AIClient,
        prompt: str,
        analyze_with_ai: bool = True,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.ai_client = ai_client
        self.prompt = prompt
        self.analyze_with_ai = analyze_with_ai

    def run(self) -> None:
        try:
            window_title = get_active_window_title()
            image_path = capture_screen()
            ocr_text = extract_text(image_path)
            ai_reply = ""
            if self.analyze_with_ai:
                b64 = encode_image_base64(image_path)
                ai_reply = self.ai_client.send_vision_message(
                    self.prompt,
                    b64,
                    ocr_text=ocr_text,
                    window_title=window_title,
                )
            self.vision_ready.emit(str(image_path), window_title, ocr_text, ai_reply)
        except Exception as exc:
            self.vision_error.emit(str(exc))


class BrowserWorker(QThread):
    """Background thread for Playwright navigation."""

    page_ready = Signal(str, str)  # title, snippet
    page_error = Signal(str)

    def __init__(self, target: str, parent=None) -> None:
        super().__init__(parent)
        self.target = target

    def run(self) -> None:
        try:
            title, snippet = navigate_and_read(self.target, headless=False)
            self.page_ready.emit(title, snippet)
        except Exception as exc:
            self.page_error.emit(str(exc))


class MainWindow(QMainWindow):
    """Primary JAGGU AI desktop interface."""

    def __init__(self, config: AppConfig) -> None:
        super().__init__()
        self.config = config
        self.memory = MemoryStore()
        self.ai_client = AIClient(config)
        self.tts_engine = TTSEngine(rate=config.voice_rate, volume=config.voice_volume)

        self._ai_worker: AIWorker | None = None
        self._vision_worker: VisionWorker | None = None
        self._browser_worker: BrowserWorker | None = None
        self._speech_worker: SpeechRecognitionWorker | None = None
        self._is_paused = False
        self._nav_buttons: list[QPushButton] = []

        self.setWindowTitle("JAGGU AI — Personal Desktop Assistant")
        self.resize(1180, 760)
        self.setMinimumSize(920, 620)
        self.setStyleSheet(DARK_NAVY_QSS)

        self._build_ui()
        self._connect_signals()
        self._add_chat_message(
            "JAGGU AI",
            "System online. Phase 1 (AI Chat & Voice) is ready. "
            "Type a message below or click Voice to speak.",
            is_user=False,
        )
        self._log_activity("Initialized JAGGU AI Phase 5 (SQLite Memory).")
        self._load_persisted_history()
        self._check_api_connection()

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("RootWindow")
        self.setCentralWidget(root)

        main_layout = QHBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        sidebar = self._build_sidebar()
        main_layout.addWidget(sidebar)

        # Right content area
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        top_bar = self._build_top_bar()
        right_layout.addWidget(top_bar)

        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_chat_page())
        self.pages.addWidget(self._build_vision_page())
        self.pages.addWidget(self._build_activity_page())
        self.pages.addWidget(self._build_history_page())
        self.pages.addWidget(self._build_settings_page())

        right_layout.addWidget(self.pages, 1)
        main_layout.addWidget(right_container, 1)

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(230)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 22, 16, 20)
        layout.setSpacing(8)

        title = QLabel("JAGGU AI")
        title.setObjectName("BrandTitle")
        subtitle = QLabel("DESKTOP AGENT • v1.0")
        subtitle.setObjectName("BrandSubtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(18)

        style = self.style()
        nav_items = [
            ("AI Chat", style.standardIcon(QStyle.SP_MessageBoxInformation)),
            ("Screen Vision", style.standardIcon(QStyle.SP_DesktopIcon)),
            ("Computer Activity", style.standardIcon(QStyle.SP_ComputerIcon)),
            ("Task History", style.standardIcon(QStyle.SP_FileDialogDetailedView)),
            ("Settings", style.standardIcon(QStyle.SP_FileDialogListView)),
        ]

        for idx, (label, icon) in enumerate(nav_items):
            btn = QPushButton(f"  {label}")
            btn.setObjectName("NavButton")
            btn.setIcon(icon)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setProperty("active", idx == 0)
            btn.clicked.connect(lambda checked=False, i=idx: self._switch_page(i))
            layout.addWidget(btn)
            self._nav_buttons.append(btn)

        layout.addStretch()

        api_status = "API Checking..." if self.config.has_valid_api_key() else "API Disconnected"
        self.sidebar_api_lbl = QLabel(api_status)
        self.sidebar_api_lbl.setStyleSheet("color: #64748B; font-size: 11px; font-weight: 600;")
        layout.addWidget(self.sidebar_api_lbl)

        return sidebar

    def _build_top_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("TopBar")
        bar.setFixedHeight(60)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(20, 10, 20, 10)
        layout.setSpacing(10)

        self.page_title_lbl = QLabel("AI Chat")
        self.page_title_lbl.setStyleSheet("font-size: 16px; font-weight: 700; color: #F8FAFC;")
        layout.addWidget(self.page_title_lbl)

        layout.addSpacing(12)
        self.status_badge = QLabel("READY")
        self.status_badge.setObjectName("StatusBadge")
        layout.addWidget(self.status_badge)

        layout.addStretch()

        self.start_btn = QPushButton("Start")
        self.start_btn.setObjectName("ControlBtn")
        self.start_btn.setCursor(Qt.PointingHandCursor)

        self.pause_btn = QPushButton("Pause")
        self.pause_btn.setObjectName("ControlBtn")
        self.pause_btn.setCursor(Qt.PointingHandCursor)

        self.stop_btn = QPushButton("EMERGENCY STOP")
        self.stop_btn.setObjectName("EmergencyStopBtn")
        self.stop_btn.setCursor(Qt.PointingHandCursor)

        layout.addWidget(self.start_btn)
        layout.addWidget(self.pause_btn)
        layout.addWidget(self.stop_btn)
        return bar

    def _build_chat_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 16, 20, 20)
        layout.setSpacing(12)

        # Voice waveform card
        wave_card = QFrame()
        wave_card.setObjectName("GlassCard")
        wave_layout = QHBoxLayout(wave_card)
        wave_layout.setContentsMargins(16, 8, 16, 8)
        self.waveform = VoiceWaveformWidget()
        self.voice_status_lbl = QLabel("Voice Idle")
        self.voice_status_lbl.setStyleSheet("color: #94A3B8; font-size: 12px; min-width: 140px;")
        wave_layout.addWidget(self.voice_status_lbl)
        wave_layout.addWidget(self.waveform, 1)
        layout.addWidget(wave_card)

        # Chat scroll area
        self.chat_scroll = QScrollArea()
        self.chat_scroll.setObjectName("ChatScroll")
        self.chat_scroll.setWidgetResizable(True)

        self.chat_container = QWidget()
        self.chat_container.setObjectName("ChatContainer")
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setContentsMargins(4, 8, 4, 8)
        self.chat_layout.setSpacing(8)
        self.chat_layout.addStretch()

        self.chat_scroll.setWidget(self.chat_container)
        layout.addWidget(self.chat_scroll, 1)

        # Input bar
        input_card = QFrame()
        input_card.setObjectName("GlassCard")
        input_layout = QHBoxLayout(input_card)
        input_layout.setContentsMargins(12, 10, 12, 10)
        input_layout.setSpacing(10)

        self.chat_input = QLineEdit()
        self.chat_input.setObjectName("ChatInput")
        self.chat_input.setPlaceholderText("Ask JAGGU AI anything...")

        self.voice_btn = QPushButton("Voice")
        self.voice_btn.setObjectName("VoiceBtn")
        self.voice_btn.setCursor(Qt.PointingHandCursor)

        self.send_btn = QPushButton("Send")
        self.send_btn.setObjectName("SendBtn")
        self.send_btn.setCursor(Qt.PointingHandCursor)

        input_layout.addWidget(self.chat_input, 1)
        input_layout.addWidget(self.voice_btn)
        input_layout.addWidget(self.send_btn)
        layout.addWidget(input_card)

        return page

    def _build_vision_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 16, 20, 20)
        layout.setSpacing(12)

        # Controls card
        ctrl_card = QFrame()
        ctrl_card.setObjectName("GlassCard")
        ctrl_layout = QHBoxLayout(ctrl_card)
        ctrl_layout.setContentsMargins(14, 10, 14, 10)
        ctrl_layout.setSpacing(10)

        self.vision_prompt_input = QLineEdit()
        self.vision_prompt_input.setPlaceholderText("Ask about the screen (e.g., 'What is on my screen?')")

        self.capture_only_btn = QPushButton("Capture Screen")
        self.capture_only_btn.setObjectName("ControlBtn")
        self.capture_only_btn.setCursor(Qt.PointingHandCursor)
        self.capture_only_btn.clicked.connect(lambda: self._run_vision(analyze=False))

        self.capture_analyze_btn = QPushButton("Capture & Analyze")
        self.capture_analyze_btn.setObjectName("SendBtn")
        self.capture_analyze_btn.setCursor(Qt.PointingHandCursor)
        self.capture_analyze_btn.clicked.connect(lambda: self._run_vision(analyze=True))

        ctrl_layout.addWidget(self.vision_prompt_input, 1)
        ctrl_layout.addWidget(self.capture_only_btn)
        ctrl_layout.addWidget(self.capture_analyze_btn)
        layout.addWidget(ctrl_card)

        # App & Browser Automation Card (Phase 4)
        auto_card = QFrame()
        auto_card.setObjectName("GlassCard")
        auto_layout = QVBoxLayout(auto_card)
        auto_layout.setContentsMargins(16, 16, 16, 16)
        auto_layout.setSpacing(10)

        auto_hdr = QLabel("Application & Browser Automation (Phase 4)")
        auto_hdr.setStyleSheet("font-size: 14px; font-weight: 700; color: #F8FAFC;")
        auto_layout.addWidget(auto_hdr)

        app_row = QHBoxLayout()
        self.app_combo = QComboBox()
        self.app_combo.addItems(get_approved_app_names())
        launch_btn = QPushButton("Launch Approved App")
        launch_btn.setObjectName("ControlBtn")
        launch_btn.clicked.connect(self._on_launch_app)
        app_row.addWidget(self.app_combo, 1)
        app_row.addWidget(launch_btn)
        auto_layout.addLayout(app_row)

        browser_row = QHBoxLayout()
        self.browser_input = QLineEdit()
        self.browser_input.setPlaceholderText("Enter URL or search query (e.g. https://example.com)...")
        self.browser_btn = QPushButton("Open & Read Page")
        self.browser_btn.setObjectName("SendBtn")
        self.browser_btn.clicked.connect(self._on_browser_navigate)
        browser_row.addWidget(self.browser_input, 1)
        browser_row.addWidget(self.browser_btn)
        auto_layout.addLayout(browser_row)

        layout.addWidget(auto_card)

        self.active_window_lbl = QLabel("Active Window: —")
        self.active_window_lbl.setStyleSheet("color: #93C5FD; font-size: 12px; font-weight: 600;")
        layout.addWidget(self.active_window_lbl)

        # Preview + OCR/AI split
        content_row = QHBoxLayout()
        content_row.setSpacing(12)

        preview_card = QFrame()
        preview_card.setObjectName("GlassCard")
        preview_layout = QVBoxLayout(preview_card)
        preview_layout.setContentsMargins(12, 12, 12, 12)
        preview_layout.addWidget(QLabel("Screenshot Preview"))
        self.vision_preview_lbl = QLabel("No screenshot captured yet.")
        self.vision_preview_lbl.setAlignment(Qt.AlignCenter)
        self.vision_preview_lbl.setMinimumSize(420, 280)
        self.vision_preview_lbl.setStyleSheet("color: #64748B; border: 1px dashed rgba(148,163,184,0.25); border-radius: 8px;")
        preview_layout.addWidget(self.vision_preview_lbl, 1)
        content_row.addWidget(preview_card, 1)

        text_card = QFrame()
        text_card.setObjectName("GlassCard")
        text_layout = QVBoxLayout(text_card)
        text_layout.setContentsMargins(12, 12, 12, 12)
        text_layout.setSpacing(8)
        text_layout.addWidget(QLabel("Extracted OCR Text"))
        self.ocr_output = QTextEdit()
        self.ocr_output.setReadOnly(True)
        text_layout.addWidget(self.ocr_output, 1)

        text_layout.addWidget(QLabel("AI Vision Analysis"))
        self.vision_ai_output = QTextEdit()
        self.vision_ai_output.setReadOnly(True)
        text_layout.addWidget(self.vision_ai_output, 1)
        content_row.addWidget(text_card, 1)

        layout.addLayout(content_row, 1)
        return page

    def _build_placeholder_page(self, title: str, description: str) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)

        card = QFrame()
        card.setObjectName("GlassCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(24, 24, 24, 24)
        card_layout.setSpacing(10)

        hdr = QLabel(title)
        hdr.setStyleSheet("font-size: 18px; font-weight: 700; color: #F8FAFC;")
        desc = QLabel(description)
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #94A3B8; font-size: 13px;")

        card_layout.addWidget(hdr)
        card_layout.addWidget(desc)
        layout.addWidget(card)
        layout.addStretch()
        return page

    def _build_activity_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        # Computer Control Card (Phase 3)
        ctrl_card = QFrame()
        ctrl_card.setObjectName("GlassCard")
        ctrl_layout = QVBoxLayout(ctrl_card)
        ctrl_layout.setContentsMargins(16, 16, 16, 16)
        ctrl_layout.setSpacing(10)

        hdr = QLabel("Controlled Mouse & Keyboard (Phase 3)")
        hdr.setStyleSheet("font-size: 14px; font-weight: 700; color: #F8FAFC;")
        ctrl_layout.addWidget(hdr)

        mouse_row = QHBoxLayout()
        self.mouse_x_spin = QSpinBox()
        self.mouse_x_spin.setRange(0, 7680)
        self.mouse_x_spin.setValue(500)
        self.mouse_x_spin.setPrefix("X: ")

        self.mouse_y_spin = QSpinBox()
        self.mouse_y_spin.setRange(0, 4320)
        self.mouse_y_spin.setValue(500)
        self.mouse_y_spin.setPrefix("Y: ")

        move_btn = QPushButton("Move Mouse")
        move_btn.setObjectName("ControlBtn")
        move_btn.clicked.connect(self._on_move_mouse)

        click_btn = QPushButton("Left Click")
        click_btn.setObjectName("ControlBtn")
        click_btn.clicked.connect(self._on_click_mouse)

        mouse_row.addWidget(self.mouse_x_spin)
        mouse_row.addWidget(self.mouse_y_spin)
        mouse_row.addWidget(move_btn)
        mouse_row.addWidget(click_btn)
        ctrl_layout.addLayout(mouse_row)

        kb_row = QHBoxLayout()
        self.type_input = QLineEdit()
        self.type_input.setPlaceholderText("Text to type or hotkey (e.g. ctrl+c)...")
        type_btn = QPushButton("Type Text")
        type_btn.setObjectName("ControlBtn")
        type_btn.clicked.connect(self._on_type_text)

        hotkey_btn = QPushButton("Press Hotkey")
        hotkey_btn.setObjectName("ControlBtn")
        hotkey_btn.clicked.connect(self._on_press_hotkey)

        kb_row.addWidget(self.type_input, 1)
        kb_row.addWidget(type_btn)
        kb_row.addWidget(hotkey_btn)
        ctrl_layout.addLayout(kb_row)

        layout.addWidget(ctrl_card)

        # App & Browser Automation Card (Phase 4)
        auto_card = QFrame()
        auto_card.setObjectName("GlassCard")
        auto_layout = QVBoxLayout(auto_card)
        auto_layout.setContentsMargins(16, 16, 16, 16)
        auto_layout.setSpacing(10)

        auto_hdr = QLabel("Application & Browser Automation (Phase 4)")
        auto_hdr.setStyleSheet("font-size: 14px; font-weight: 700; color: #F8FAFC;")
        auto_layout.addWidget(auto_hdr)

        app_row = QHBoxLayout()
        self.app_combo = QComboBox()
        self.app_combo.addItems(get_approved_app_names())
        launch_btn = QPushButton("Launch Approved App")
        launch_btn.setObjectName("ControlBtn")
        launch_btn.clicked.connect(self._on_launch_app)
        app_row.addWidget(self.app_combo, 1)
        app_row.addWidget(launch_btn)
        auto_layout.addLayout(app_row)

        browser_row = QHBoxLayout()
        self.browser_input = QLineEdit()
        self.browser_input.setPlaceholderText("Enter URL or search query (e.g. https://example.com)...")
        self.browser_btn = QPushButton("Open & Read Page")
        self.browser_btn.setObjectName("SendBtn")
        self.browser_btn.clicked.connect(self._on_browser_navigate)
        browser_row.addWidget(self.browser_input, 1)
        browser_row.addWidget(self.browser_btn)
        auto_layout.addLayout(browser_row)

        layout.addWidget(auto_card)

        lbl = QLabel("Live Computer & Agent Activity")
        lbl.setStyleSheet("font-size: 15px; font-weight: 700;")
        self.activity_list = QListWidget()
        layout.addWidget(lbl)
        layout.addWidget(self.activity_list, 1)
        return page

    def _build_history_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        lbl = QLabel("Session Task & Conversation History")
        lbl.setStyleSheet("font-size: 15px; font-weight: 700;")
        self.history_list = QListWidget()
        layout.addWidget(lbl)
        layout.addWidget(self.history_list, 1)
        return page

    def _build_settings_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        card = QFrame()
        card.setObjectName("GlassCard")
        form = QVBoxLayout(card)
        form.setContentsMargins(20, 20, 20, 20)
        form.setSpacing(12)

        form.addWidget(QLabel("OpenAI API Key (stored in .env)"))
        self.api_key_input = QLineEdit()
        self.api_key_input.setEchoMode(QLineEdit.Password)
        self.api_key_input.setText(self.config.openai_api_key)
        self.api_key_input.setPlaceholderText("sk-...")
        form.addWidget(self.api_key_input)

        form.addWidget(QLabel("Model"))
        self.model_combo = QComboBox()
        self.model_combo.addItems(["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini"])
        idx = self.model_combo.findText(self.config.openai_model)
        if idx >= 0:
            self.model_combo.setCurrentIndex(idx)
        form.addWidget(self.model_combo)

        self.voice_enabled_chk = QCheckBox("Enable Voice Output (Text-to-Speech)")
        self.voice_enabled_chk.setChecked(self.config.voice_enabled)
        form.addWidget(self.voice_enabled_chk)

        form.addWidget(QLabel("Voice Speed (WPM)"))
        self.rate_slider = QSlider(Qt.Horizontal)
        self.rate_slider.setRange(100, 260)
        self.rate_slider.setValue(self.config.voice_rate)
        form.addWidget(self.rate_slider)

        save_btn = QPushButton("Save Settings")
        save_btn.setObjectName("SendBtn")
        save_btn.setCursor(Qt.PointingHandCursor)
        save_btn.clicked.connect(self._save_settings)
        form.addWidget(save_btn)

        layout.addWidget(card)
        layout.addStretch()
        return page

    def _connect_signals(self) -> None:
        self.send_btn.clicked.connect(self._on_send_clicked)
        self.chat_input.returnPressed.connect(self._on_send_clicked)
        self.voice_btn.clicked.connect(self._on_voice_clicked)

        self.start_btn.clicked.connect(self._on_start)
        self.pause_btn.clicked.connect(self._on_pause)
        self.stop_btn.clicked.connect(self._on_emergency_stop)

        self.tts_engine.speaking_started.connect(lambda: self._set_waveform(True, "Speaking..."))
        self.tts_engine.speaking_finished.connect(lambda: self._set_waveform(False, "Voice Idle"))

    def _switch_page(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        titles = ["AI Chat", "Screen Vision", "Computer Activity", "Task History", "Settings"]
        self.page_title_lbl.setText(titles[index])
        for i, btn in enumerate(self._nav_buttons):
            btn.setProperty("active", i == index)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _set_waveform(self, active: bool, status_text: str) -> None:
        self.waveform.set_active(active)
        self.voice_status_lbl.setText(status_text)

    def _add_chat_message(self, sender: str, text: str, is_user: bool) -> None:
        bubble = ChatBubble(sender, text, is_user)
        # Insert before the trailing stretch
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, bubble)
        self.chat_scroll.verticalScrollBar().setValue(
            self.chat_scroll.verticalScrollBar().maximum()
        )

    def _log_activity(self, message: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self.activity_list.addItem(f"[{ts}] {message}")

    def _on_send_clicked(self) -> None:
        if self._is_paused:
            self._add_chat_message("JAGGU AI", "Agent is paused. Click Start to resume.", is_user=False)
            return

        text = self.chat_input.text().strip()
        if not text:
            return

        self.chat_input.clear()
        self._send_prompt(text)

    def _send_prompt(self, text: str) -> None:
        self._add_chat_message("You", text, is_user=True)
        self.memory.save_message("user", text)
        self.memory.log_task(text)
        self.history_list.addItem(f"[{datetime.now().strftime('%H:%M')}] {text}")
        self._log_activity(f"Sent prompt to AI: {text[:60]}")
        self.status_badge.setText("THINKING")
        self.send_btn.setEnabled(False)

        self._ai_worker = AIWorker(self.ai_client, text, self)
        self._ai_worker.response_ready.connect(self._on_ai_response)
        self._ai_worker.start()

    def _on_ai_response(self, reply: str) -> None:
        self.send_btn.setEnabled(True)
        self.status_badge.setText("READY")
        self._add_chat_message("JAGGU AI", reply, is_user=False)
        self.memory.save_message("assistant", reply)
        self._log_activity("Received AI response.")
        if self.config.voice_enabled and not self._is_paused:
            self.tts_engine.speak(reply)

    def _on_voice_clicked(self) -> None:
        if self._is_paused:
            return
        if self._speech_worker and self._speech_worker.isRunning():
            self._speech_worker.request_stop()
            self.voice_btn.setProperty("listening", False)
            self.voice_btn.style().unpolish(self.voice_btn)
            self.voice_btn.style().polish(self.voice_btn)
            self._set_waveform(False, "Voice Idle")
            return

        self.voice_btn.setProperty("listening", True)
        self.voice_btn.style().unpolish(self.voice_btn)
        self.voice_btn.style().polish(self.voice_btn)
        self._set_waveform(True, "Listening...")
        self._log_activity("Started voice recognition.")

        self._speech_worker = SpeechRecognitionWorker(parent=self)
        self._speech_worker.status_changed.connect(lambda s: self._set_waveform(True, s))
        self._speech_worker.recognized.connect(self._on_speech_recognized)
        self._speech_worker.error.connect(self._on_speech_error)
        self._speech_worker.finished.connect(self._reset_voice_button)
        self._speech_worker.start()

    def _on_speech_recognized(self, text: str) -> None:
        self._log_activity(f"Voice recognized: {text}")
        self._send_prompt(text)

    def _on_speech_error(self, err: str) -> None:
        self._log_activity(f"Voice error: {err}")
        self._add_chat_message("JAGGU AI", err, is_user=False)

    def _reset_voice_button(self) -> None:
        self.voice_btn.setProperty("listening", False)
        self.voice_btn.style().unpolish(self.voice_btn)
        self.voice_btn.style().polish(self.voice_btn)
        self._set_waveform(False, "Voice Idle")

    def _on_start(self) -> None:
        self._is_paused = False
        safety_manager.clear_emergency_stop()
        self.status_badge.setText("READY")
        self._log_activity("Agent started/resumed.")

    def _on_pause(self) -> None:
        self._is_paused = True
        self.status_badge.setText("PAUSED")
        self.tts_engine.stop()
        self._log_activity("Agent paused.")

    def _on_emergency_stop(self) -> None:
        self._is_paused = True
        safety_manager.trigger_emergency_stop()
        self.tts_engine.stop()
        if self._speech_worker and self._speech_worker.isRunning():
            self._speech_worker.request_stop()
        self.status_badge.setText("STOPPED")
        self._set_waveform(False, "Stopped")
        self._log_activity("EMERGENCY STOP triggered.")
        self._add_chat_message("JAGGU AI", "Emergency stop activated. All active speech and input halted.", is_user=False)

    def _confirm_if_risky(self, action_desc: str) -> bool:
        if not safety_manager.requires_confirmation(action_desc):
            return True
        reply = QMessageBox.question(
            self,
            "Confirm Action",
            f"JAGGU AI requests confirmation for:\n\n{action_desc}\n\nProceed?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        return reply == QMessageBox.Yes

    def _on_move_mouse(self) -> None:
        try:
            msg = move_mouse(self.mouse_x_spin.value(), self.mouse_y_spin.value())
            self._log_activity(msg)
        except Exception as exc:
            self._log_activity(f"Mouse move error: {exc}")

    def _on_click_mouse(self) -> None:
        try:
            msg = click_mouse(self.mouse_x_spin.value(), self.mouse_y_spin.value())
            self._log_activity(msg)
        except Exception as exc:
            self._log_activity(f"Mouse click error: {exc}")

    def _on_type_text(self) -> None:
        text = self.type_input.text()
        if not text or not self._confirm_if_risky(f"Type text: {text}"):
            return
        try:
            msg = type_text(text)
            self._log_activity(msg)
        except Exception as exc:
            self._log_activity(f"Type text error: {exc}")

    def _on_press_hotkey(self) -> None:
        raw = self.type_input.text().strip()
        if not raw:
            return
        keys = [k.strip() for k in raw.split("+") if k.strip()]
        if not self._confirm_if_risky(f"Press hotkey: {' + '.join(keys)}"):
            return
        try:
            msg = press_hotkey(*keys)
            self._log_activity(msg)
        except Exception as exc:
            self._log_activity(f"Hotkey error: {exc}")

    def _on_launch_app(self) -> None:
        app_name = self.app_combo.currentText()
        try:
            msg = open_approved_app(app_name)
            self._log_activity(msg)
        except Exception as exc:
            self._log_activity(f"App launch error: {exc}")

    def _on_browser_navigate(self) -> None:
        target = self.browser_input.text().strip()
        if not target:
            return
        self.browser_btn.setEnabled(False)
        self.status_badge.setText("BROWSING")
        self._log_activity(f"Opening in Playwright: {target}")
        self._browser_worker = BrowserWorker(target, parent=self)
        self._browser_worker.page_ready.connect(self._on_browser_ready)
        self._browser_worker.page_error.connect(self._on_browser_error)
        self._browser_worker.start()

    def _on_browser_ready(self, title: str, snippet: str) -> None:
        self.browser_btn.setEnabled(True)
        self.status_badge.setText("READY")
        self._log_activity(f"Loaded page: {title}")
        self._add_chat_message("JAGGU AI", f"Browser loaded: **{title}**\n\n{snippet[:500]}", is_user=False)

    def _on_browser_error(self, err: str) -> None:
        self.browser_btn.setEnabled(True)
        self.status_badge.setText("READY")
        self._log_activity(f"Browser error: {err}")

    def _run_vision(self, analyze: bool) -> None:
        if self._is_paused:
            self._log_activity("Vision capture blocked: agent is paused.")
            return

        prompt = self.vision_prompt_input.text().strip() or "Describe what is visible on the screen."
        self.status_badge.setText("CAPTURING" if not analyze else "ANALYZING")
        self.capture_only_btn.setEnabled(False)
        self.capture_analyze_btn.setEnabled(False)
        self._log_activity("Capturing screen" + (" and analyzing with AI Vision..." if analyze else "..."))

        self._vision_worker = VisionWorker(self.ai_client, prompt, analyze_with_ai=analyze, parent=self)
        self._vision_worker.vision_ready.connect(self._on_vision_ready)
        self._vision_worker.vision_error.connect(self._on_vision_error)
        self._vision_worker.start()

    def _on_vision_ready(self, image_path: str, window_title: str, ocr_text: str, ai_reply: str) -> None:
        self.capture_only_btn.setEnabled(True)
        self.capture_analyze_btn.setEnabled(True)
        self.status_badge.setText("READY")

        self.active_window_lbl.setText(f"Active Window: {window_title}")
        pixmap = QPixmap(image_path)
        if not pixmap.isNull():
            scaled = pixmap.scaled(
                self.vision_preview_lbl.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
            self.vision_preview_lbl.setPixmap(scaled)

        self.ocr_output.setPlainText(ocr_text)
        if ai_reply:
            self.vision_ai_output.setPlainText(ai_reply)
            if self.config.voice_enabled and not self._is_paused:
                self.tts_engine.speak(ai_reply)
        self._log_activity(f"Screen captured ({Path(image_path).name}).")

    def _on_vision_error(self, err: str) -> None:
        self.capture_only_btn.setEnabled(True)
        self.capture_analyze_btn.setEnabled(True)
        self.status_badge.setText("READY")
        self.vision_ai_output.setPlainText(f"Vision error: {err}")
        self._log_activity(f"Vision error: {err}")

    def _save_settings(self) -> None:
        api_key = self.api_key_input.text().strip()
        model = self.model_combo.currentText()
        voice_enabled = self.voice_enabled_chk.isChecked()
        rate = self.rate_slider.value()

        ENV_PATH.write_text(
            f"OPENAI_API_KEY={api_key}\n"
            f"OPENAI_MODEL={model}\n"
            f"JAGGU_VOICE_ENABLED={'true' if voice_enabled else 'false'}\n"
            f"JAGGU_VOICE_RATE={rate}\n"
            f"JAGGU_VOICE_VOLUME={self.config.voice_volume}\n",
            encoding="utf-8",
        )

        self.config = AppConfig.from_env()
        self.memory.set_preference("openai_model", model)
        self.memory.set_preference("voice_enabled", str(voice_enabled))
        self.ai_client.reload_config(self.config)
        self.tts_engine.set_rate(rate)
        self._check_api_connection()
        self._log_activity("Settings saved to .env.")
        self._add_chat_message("JAGGU AI", "Settings updated and saved.", is_user=False)

    def _check_api_connection(self) -> None:
        ok, status_text = self.ai_client.test_connection()
        self.sidebar_api_lbl.setText(status_text)
        color = "#34D399" if ok else "#FCA5A5"
        self.sidebar_api_lbl.setStyleSheet(f"color: {color}; font-size: 11px; font-weight: 600;")
        self._log_activity(status_text)

    def _load_persisted_history(self) -> None:
        for desc, created_at in self.memory.get_recent_tasks(limit=30):
            self.history_list.addItem(f"[{created_at[-8:]}] {desc}")

    def closeEvent(self, event) -> None:  # noqa: N802
        self.tts_engine.shutdown()
        super().closeEvent(event)
