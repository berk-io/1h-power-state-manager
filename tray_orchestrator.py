"""
System Tray orchestration and event management module for the 1H Utility.

This module initializes the graphical lifecycle, loads dynamic state-aware icon files
from disk, and registers global asynchronous keyboard hooks to maintain seamless
background execution.
"""
import sys
import os
import win32com.client  # Add this for Windows shortcut creation
import logging
import keyboard
import pystray
import sys
import os
from pystray import MenuItem as item
from PIL import Image
from typing import Any

# Importing the core business logic module
# Ensure power_manager.py is in the same directory
try:
    from power_manager import PowerStateManager
except ImportError:
     logging.critical("Could not import 'PowerStateManager'. Ensure 'power_manager.py' is present.")
     sys.exit(1)


class TrayOrchestrator:
    """
    Manages the GUI lifecycle, dynamic icon loading from external resources, and OS-level hotkey bindings.
    Couples user input mechanisms with the core PowerStateManager.
    """

    def __init__(self, power_manager: 'PowerStateManager') -> None:
        self.power_manager: 'PowerStateManager' = power_manager
        
        # --- Configuration for External Resources ---
        self.active_icon_filename: str = "1h_active.ico"
        self.inactive_icon_filename: str = "1h_inactive.ico"

        self.hotkey_combination: str = "ctrl+alt+shift+h"

        # --- AUTO-ACTIVATE ON STARTUP ---
        # State mutation via core manager immediately upon initialization
        initial_state: bool = self.power_manager.toggle_1h_mode()

        # Initialize tray icon with the newly activated state (Green Cyberpunk Icon)
        initial_icon_image = self._load_icon_state(is_active=initial_state)
        status_text: str = "1H Active" if initial_state else "Default Plan"
        
        self.icon: pystray.Icon = pystray.Icon(
            "1H_Utility",
            initial_icon_image,
            f"1H Power Manager: {status_text}",
            self._build_menu()
        )

        # Ensure Windows Search integration is active
        self._ensure_start_menu_shortcut()

    def _get_resource_path(self, relative_path: str) -> str:
        """
        CRITICAL HELPER FUNCTION FOR PyInstaller.
        Get absolute path to resource, works for dev and for PyInstaller EXE context.
        PyInstaller unpacks data into a temporary folder accessed via sys._MEIPASS.
        """
        try:
            # PyInstaller creates a temp folder and stores path in _MEIPASS
            base_path = sys._MEIPASS
        except AttributeError:
            # Running in standard Python environment
            base_path = os.path.abspath(".")
        
        return os.path.join(base_path, relative_path)

    def _ensure_start_menu_shortcut(self) -> None:
        """
        Verifies the existence of a Start Menu shortcut for the executable.
        Creates the shortcut dynamically if it does not exist, ensuring seamless
        Windows Search integration for end-users.
        """
        # Determinate if running as a compiled PyInstaller executable
        if getattr(sys, 'frozen', False):
            # sys.executable points to the .exe file when compiled
            current_exe_path: str = sys.executable
        else:
            # Skip shortcut creation during development (.py script)
            logging.info("Running in development mode; skipping shortcut creation.")
            return
        
        # Resolve the standard Windows Start Menu Programs directory
        start_menu_dir: str = os.path.join(os.environ["APPDATA"], "Microsoft", "Windows", "Start Menu", "Programs")
        shortcut_name: str = "1H_Utility.lnk"
        shortcut_path: str = os.path.join(start_menu_dir, shortcut_name)

        if not os.path.exists(shortcut_path):
            logging.info(f"Start Menu shortcut not found. Creating at: {shortcut_path}")
            try:
                shell: win32com.client.CDispatch = win32com.client.Dispatch("WScript.Shell")
                shortcut = shell.CreateShortCut(shortcut_path)
                shortcut.Targetpath = current_exe_path
                shortcut.WorkingDirectory = os.path.dirname(current_exe_path)
                shortcut.IconLocation = current_exe_path
                shortcut.save()
                logging.info("Start Menu shortcut created successfully.")
            except Exception as e:
                logging.error(f"Failed to create Start Menu shortcut: {e}")
        else:
            logging.debug("Start Menu shortcut already exists.")

    def _load_icon_state(self, is_active: bool) -> Image.Image:
        """
        Loads the appropriate .ico file from disk based on the current operational state.

        Args: 
            is_active (bool): Represents the current operational state of the power override.

        Returns:
            Image.Image: A PIL Image object loaded from the external file.
        """
        # Determine target filename based on state
        target_filename = self.active_icon_filename if is_active else self.inactive_icon_filename
        
        # Resolve the full system path compatible with EXE environment
        full_path = self._get_resource_path(target_filename)

        try:
            # Attempt to load the image asset
            return Image.open(full_path)
        except FileNotFoundError:
            # Critical fallback mechanism if assets are missing
            logging.error(f"CRITICAL ERROR: Icon asset not found at path: {full_path}")
            # Return a basic red panic square to prevent silent crash
            return Image.new('RGB', (64, 64), color='red')
    
    def _build_menu(self) -> pystray.Menu:
        """
        Constructs the context menu for system tray icon interactions.
        """
        return pystray.Menu(
            item('Toggle 1H Mode', self._on_toggle_clicked, default=True),
            item('Exit Application', self._on_exit_clicked)
        )

    def _on_toggle_clicked(self, icon: pystray.Icon, query: Any) -> None:
        """Event handler for tray menu toggle interactions."""
        self._execute_toggle()

    def _on_hotkey_pressed(self) -> None:
        """Asynchronous event handler triggered by the global OS keyboard hook."""
        logging.info(f"Global hotkey '{self.hotkey_combination}' triggered.")
        self._execute_toggle()

    def _execute_toggle(self) -> None:
        """
        Centralized execution controller to alter state and update UI components concurrently.
        """
        # State mutation via core manager
        new_state: bool = self.power_manager.toggle_1h_mode()

        # UI synchronization: Load the new state image from disk
        self.icon.icon = self._load_icon_state(is_active=new_state)

        status_text: str = "1H Active" if new_state else "Default Plan"
        self.icon.title = f"1H Power Manager: {status_text}"
        logging.info(f"UI State updated. Active: {new_state}")

    def _on_exit_clicked(self, icon: pystray.Icon, query: Any) -> None:
        """Graceful teardown process for application termination."""
        logging.info("Initiating graceful shutdown sequence...")

        # Revert to standard OS configuration if active
        if self.power_manager.is_1h_active:
            self.power_manager.toggle_1h_mode()

        # Resource deallocation
        keyboard.unhook_all()
        self.icon.stop()

    def run(self) -> None:
        """Bootstraps the application and blocks main thread for event loop."""
        logging.info(f"Binding global OS hotkey: {self.hotkey_combination}")
        try:
            keyboard.add_hotkey(self.hotkey_combination, self._on_hotkey_pressed)
        except ImportError:
             logging.warning("Keyboard library issue detected. Hotkeys might not work properly if not run as admin.")

        logging.info("Initializing system tray event loop with external assets...")
        # Check if icons loaded correctly before starting
        if self.icon.icon is None:
             logging.critical("Failed to load initial icon file. Aborting.")
             return

        self.icon.run()


if __name__ == "__main__":
    # Configure logging to show up in terminal for debugging before compiling
    logging.basicConfig(level=logging.DEBUG, format="%(asctime)s - %(levelname)s - %(message)s")
    
    logging.info("Starting 1H Utility Orchestrator...")
    # Architecture instantiation and dependency injection
    manager = PowerStateManager()
    orchestrator = TrayOrchestrator(manager)
    orchestrator.run()