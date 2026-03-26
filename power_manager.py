"""
Core module for the 1H Power State Manager utility.

This module provides the architectural foundation for managing Windows power plans
(specifically monitor timeout and standby timeout). It acts as a direct interface
to the Windows 'powercfg' executable.
"""

import subprocess
import logging
from typing import Dict, Tuple

class PowerStateManager:
    """
    Handles the execution of Windows 'powercfg' commands to modify power plan timeouts.
    Maintains the state of the current configuration (1H active vs. default settings).
    """

    def __init__(self) -> None:
        # State tracking for the 1-hour override mode
        self.is_1h_active: bool = False

        # Mapping for default system timeout configurations
        # Format - 'PowerState': (monitor_timeout_minutes, standby_timeout_minutes)
        self.default_settings: Dict[str, Tuple[int, int]] = {
            "AC": (5, 5), # Plugged in
            "DC": (3, 3)  # On battery
        }

        self.target_override_minutes: int = 60

    def _execute_powercfg(self, scheme_flag: str, timeout_minutes: int) -> bool:
        """
        Executes a specific powercfg command to alter system power settings.
        Utilizes creation flags to prevent console window flashing during execution in compiled binaries.

        Args:
            scheme_flag (str): The powercfg scheme flag (e.g., 'monitor-timeout-ac).
            timeout_minutes (int): The target timeout duration in minutes.

        Returns:
            bool: True if the subprocess execution is successful, False otherwise.
        """
        try:
            # CREATE_NO_WINDOW (0x08000000) prevents the host OS from spawning a visible console window
            creation_flag: int = subprocess.CREATE_NO_WINDOW

            command: list[str] = ["powercfg", "/change", scheme_flag, str(timeout_minutes)]
            subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True,
                creationflags=creation_flag
            )
            return True
        
        except subprocess.CalledProcessError as e:
            # Critical state failure tracking
            logging.error(f"Command execution failed for scheme '{scheme_flag}': {e.stderr}")
            return False
        
    def toggle_1h_mode(self) -> bool:
        """
        Toggles the system power plan timeouts between 1 Hour and default settings.

        Returns:
            bool: The new active state (True if 1H mode is now active, False otherwise).
        """
        self.is_1h_active = not self.is_1h_active

        if self.is_1h_active:
            # Override both battery and plugged-in states to 60 minutes
            self._execute_powercfg("monitor-timeout-ac", self.target_override_minutes)
            self._execute_powercfg("standby-timeout-ac", self.target_override_minutes)
            self._execute_powercfg("monitor-timeout-dc", self.target_override_minutes)
            self._execute_powercfg("standby-timeout-dc", self.target_override_minutes)
            logging.info("System timeouts overridden to 60 minutes.")
        else:
            # Revert to recommended settings based on initial mapping
            ac_monitor, ac_standby = self.default_settings["AC"]
            dc_monitor, dc_standby = self.default_settings["DC"]

            self._execute_powercfg("monitor-timeout-ac", ac_monitor)
            self._execute_powercfg("standby-timeout-ac", ac_standby)
            self._execute_powercfg("monitor-timeout-dc", dc_monitor)
            self._execute_powercfg("standby-timeout-dc", dc_standby)
            logging.info("System timeouts reverted to default recommended settings.")

        return self.is_1h_active