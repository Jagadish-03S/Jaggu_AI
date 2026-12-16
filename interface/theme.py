"""Futuristic dark-navy, blue, and violet glassmorphic theme for JAGGU AI."""

DARK_NAVY_QSS = """
QMainWindow, QWidget#RootWindow {
    background-color: #070B19;
    color: #E2E8F0;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}

/* Sidebar */
QFrame#Sidebar {
    background-color: rgba(13, 19, 38, 0.95);
    border-right: 1px solid rgba(139, 92, 246, 0.22);
}

QLabel#BrandTitle {
    color: #F8FAFC;
    font-size: 18px;
    font-weight: 700;
    letter-spacing: 1.5px;
}

QLabel#BrandSubtitle {
    color: #8B5CF6;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1px;
}

QPushButton#NavButton {
    background-color: transparent;
    color: #94A3B8;
    border: 1px solid transparent;
    border-radius: 10px;
    padding: 10px 14px;
    text-align: left;
    font-size: 13px;
    font-weight: 500;
}

QPushButton#NavButton:hover {
    background-color: rgba(59, 130, 246, 0.12);
    color: #E2E8F0;
    border: 1px solid rgba(59, 130, 246, 0.25);
}

QPushButton#NavButton[active="true"] {
    background-color: qlineargradient(
        x1:0, y1:0, x2:1, y2:0,
        stop:0 rgba(59, 130, 246, 0.28),
        stop:1 rgba(139, 92, 246, 0.28)
    );
    color: #FFFFFF;
    border: 1px solid rgba(139, 92, 246, 0.55);
    font-weight: 600;
}

/* Top Control Bar */
QFrame#TopBar {
    background-color: rgba(12, 18, 36, 0.88);
    border-bottom: 1px solid rgba(59, 130, 246, 0.2);
}

QLabel#StatusBadge {
    background-color: rgba(16, 185, 129, 0.14);
    color: #34D399;
    border: 1px solid rgba(16, 185, 129, 0.35);
    border-radius: 12px;
    padding: 4px 12px;
    font-size: 11px;
    font-weight: 600;
}

QPushButton#ControlBtn {
    background-color: rgba(30, 41, 59, 0.8);
    color: #E2E8F0;
    border: 1px solid rgba(148, 163, 184, 0.25);
    border-radius: 8px;
    padding: 6px 14px;
    font-weight: 600;
}

QPushButton#ControlBtn:hover {
    background-color: rgba(59, 130, 246, 0.25);
    border-color: #3B82F6;
}

QPushButton#EmergencyStopBtn {
    background-color: rgba(220, 38, 38, 0.2);
    color: #FCA5A5;
    border: 1px solid rgba(239, 68, 68, 0.55);
    border-radius: 8px;
    padding: 6px 14px;
    font-weight: 700;
}

QPushButton#EmergencyStopBtn:hover {
    background-color: rgba(220, 38, 38, 0.45);
    color: #FFFFFF;
}

/* Glass Cards */
QFrame#GlassCard {
    background-color: rgba(17, 25, 48, 0.72);
    border: 1px solid rgba(148, 163, 184, 0.16);
    border-radius: 14px;
}

/* Chat Area */
QScrollArea#ChatScroll {
    background-color: transparent;
    border: none;
}

QWidget#ChatContainer {
    background-color: transparent;
}

QLineEdit#ChatInput {
    background-color: rgba(15, 23, 42, 0.9);
    color: #F8FAFC;
    border: 1px solid rgba(59, 130, 246, 0.35);
    border-radius: 12px;
    padding: 12px 16px;
    font-size: 13px;
}

QLineEdit#ChatInput:focus {
    border: 1px solid #8B5CF6;
}

QPushButton#SendBtn {
    background-color: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 #3B82F6,
        stop:1 #8B5CF6
    );
    color: #FFFFFF;
    border: none;
    border-radius: 12px;
    padding: 10px 20px;
    font-weight: 600;
}

QPushButton#SendBtn:hover {
    background-color: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 #2563EB,
        stop:1 #7C3AED
    );
}

QPushButton#VoiceBtn {
    background-color: rgba(139, 92, 246, 0.18);
    color: #C4B5FD;
    border: 1px solid rgba(139, 92, 246, 0.45);
    border-radius: 12px;
    padding: 10px 16px;
    font-weight: 600;
}

QPushButton#VoiceBtn:hover {
    background-color: rgba(139, 92, 246, 0.35);
    color: #FFFFFF;
}

QPushButton#VoiceBtn[listening="true"] {
    background-color: rgba(239, 68, 68, 0.25);
    color: #FCA5A5;
    border: 1px solid #EF4444;
}

/* Inputs & Lists */
QLineEdit, QComboBox, QListWidget, QTextEdit {
    background-color: rgba(15, 23, 42, 0.85);
    color: #E2E8F0;
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: 8px;
    padding: 8px;
}

QScrollBar:vertical {
    background: transparent;
    width: 8px;
    margin: 2px;
}

QScrollBar::handle:vertical {
    background: rgba(139, 92, 246, 0.35);
    border-radius: 4px;
    min-height: 24px;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
"""
