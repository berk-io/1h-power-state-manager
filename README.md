# 1H Power State Manager

A lightweight, system-tray based Windows utility designed to temporarily override system power and sleep settings. Built for users who need a quick, one-click solution to keep their monitors and systems active during long downloads, renders, or reading sessions without navigating through Windows Control Panel.

## 🚀 Features

* **One-Click Override:** Instantly changes Windows screen and sleep timeouts to 60 minutes for both AC (Plugged in) and DC (Battery) states.
* **System Tray Integration:** Runs seamlessly in the background with a dynamic, state-aware system tray icon.
* **Global Hotkey Support:** Toggle the 1H active mode anywhere in the OS using a background asynchronous hotkey listener.
* **Zero-Configuration:** Automatically creates a Windows Start Menu shortcut on the first run for instant Windows Search integration.
* **Graceful Teardown:** Reverts to the default/recommended Windows power settings automatically if the application is closed.

## 🛠️ Architecture & Technologies

* **Language:** Python 3.14+
* **Core Concepts:** Object-Oriented Programming (OOP), OS-level Subprocess Management, Event-Driven Architecture.
* **Dependencies:** `pystray` (GUI Lifecycle), `keyboard` (OS Hooks), `Pillow` (Dynamic Asset Loading), `pywin32` (Windows Shell Integration).
* **Deployment:** Compiled into a standalone `.exe` using PyInstaller.

## ⚙️ How It Works

The utility operates by executing synchronous `powercfg` commands directly to the Windows OS via the `subprocess` module. The architecture separates the core business logic (`PowerStateManager`) from the GUI and event orchestration (`TrayOrchestrator`), adhering to the Single Responsibility Principle.

## 💻 Installation & Usage

1. Clone the repository.
2. Install the required dependencies: `pip install -r requirements.txt`
3. Ensure `1h_active.ico` and `1h_inactive.ico` are in the root directory.
4. Run the application: `python tray_orchestrator.py`