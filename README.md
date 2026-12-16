# JAGGU AI — Personal Windows Desktop Assistant

JAGGU AI is a modular Windows desktop AI assistant built with **Python 3.11+**, **PySide6**, **OpenAI API**, **SpeechRecognition**, **pyttsx3**, **MSS**, **Tesseract OCR**, **PyAutoGUI**, **Playwright**, and **SQLite**.

## Features

- **AI Chat & Voice**: Natural language conversation with OpenAI models, microphone speech recognition, text-to-speech output, and an animated voice waveform.
- **Screen Vision**: Primary monitor capture (`mss`), local text extraction (`pytesseract`), active window detection, and multimodal AI Vision analysis.
- **Controlled Computer Automation**: Allowlisted mouse/keyboard control (`pyautogui` with `FAILSAFE = True`) and approved application launching.
- **Browser Automation**: Web navigation and page reading via Playwright.
- **Long-Term Memory**: SQLite persistence (`data/jaggu_memory.db`) for conversations, preferences, and task history.
- **Safety First**: Tool allowlist, confirmation prompts for risky actions, `.env` secret management, and an **EMERGENCY STOP** button.

## Setup Instructions

1. **Create & activate a virtual environment**:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   playwright install chromium
   ```
3. **Configure environment**:
   ```powershell
   Copy-Item .env.example .env
   ```
   Add your `OPENAI_API_KEY` to `.env` (or configure it in the app's **Settings** page).
4. **Run tests**:
   ```powershell
   pytest
   ```
5. **Launch JAGGU AI**:
   ```powershell
   python main.py
   ```

## Building the Windows Executable (`.exe`)

Run the included PyInstaller script:
```powershell
.\build_exe.ps1
```
The executable will be generated at `dist\JAGGU_AI.exe`.
