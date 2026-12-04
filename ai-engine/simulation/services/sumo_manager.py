"""
SUMO Binary Discovery and Process Lifecycle Manager.
Supports both system-installed SUMO (SUMO_HOME / PATH) and Python's `eclipse-sumo` package.
"""

import os
import shutil
import subprocess
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger("SUMOManager")


def ensure_sumo_home() -> Optional[str]:
    """Ensure SUMO_HOME is set in os.environ, discovering from eclipse-sumo if needed."""
    sumo_home = os.environ.get("SUMO_HOME")
    if sumo_home and os.path.isdir(sumo_home):
        return sumo_home

    try:
        import sumo  # provided by eclipse-sumo wheel
        if hasattr(sumo, "SUMO_HOME") and os.path.isdir(sumo.SUMO_HOME):
            os.environ["SUMO_HOME"] = sumo.SUMO_HOME
            return sumo.SUMO_HOME
    except ImportError:
        pass

    # Fallback common Windows/Linux paths
    for candidate in [
        r"C:\Program Files (x86)\Eclipse\Sumo",
        r"C:\Program Files\Eclipse\Sumo",
        "/usr/share/sumo",
        "/usr/local/share/sumo",
    ]:
        if os.path.isdir(candidate):
            os.environ["SUMO_HOME"] = candidate
            return candidate
    return None


def find_sumo_binary(name: str = "sumo") -> Optional[str]:
    """
    Locate a SUMO executable ('sumo', 'sumo-gui', 'netconvert', 'netgenerate').
    Checks PATH first, then SUMO_HOME/bin, then eclipse-sumo package bin.
    """
    ensure_sumo_home()
    ext = ".exe" if os.name == "nt" else ""
    target = f"{name}{ext}" if not name.endswith(ext) else name

    # 1. Check SUMO_HOME/bin
    sumo_home = os.environ.get("SUMO_HOME")
    if sumo_home:
        candidate = os.path.join(sumo_home, "bin", target)
        if os.path.isfile(candidate):
            return candidate

    # 2. Check eclipse-sumo python package
    try:
        import sumo
        pkg_bin = os.path.join(os.path.dirname(sumo.__file__), "bin", target)
        if os.path.isfile(pkg_bin):
            return pkg_bin
    except ImportError:
        pass

    # 3. Check system PATH
    found = shutil.which(name) or shutil.which(target)
    if found:
        return found

    return None


def check_sumo_environment() -> Dict[str, Any]:
    """Inspect SUMO, SUMO-GUI, netconvert, TraCI, and sumolib availability."""
    sumo_home = ensure_sumo_home()
    sumo_bin = find_sumo_binary("sumo")
    gui_bin = find_sumo_binary("sumo-gui")
    netconvert_bin = find_sumo_binary("netconvert")

    traci_ok = False
    sumolib_ok = False
    traci_error = None
    try:
        import traci  # noqa: F401
        traci_ok = True
    except Exception as e:
        traci_error = str(e)

    try:
        import sumolib  # noqa: F401
        sumolib_ok = True
    except Exception:
        pass

    version = None
    if sumo_bin:
        try:
            res = subprocess.run([sumo_bin, "--version"], capture_output=True, text=True, timeout=5)
            if res.returncode == 0 and res.stdout:
                version = res.stdout.splitlines()[0].strip()
        except Exception:
            pass

    ready = bool(sumo_bin and traci_ok and sumolib_ok)
    return {
        "ready": ready,
        "sumo_home": sumo_home,
        "sumo_binary": sumo_bin,
        "sumo_gui_binary": gui_bin,
        "netconvert_binary": netconvert_bin,
        "traci_available": traci_ok,
        "sumolib_available": sumolib_ok,
        "traci_error": traci_error,
        "version": version,
    }


class SUMOManager:
    """Manages active SUMO / SUMO-GUI process and prevents orphaned or duplicate runs."""

    def __init__(self):
        self.process: Optional[subprocess.Popen] = None
        self.use_gui: bool = False
        self.port: Optional[int] = None

    def is_running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def get_exit_code(self) -> Optional[int]:
        if self.process is None:
            return None
        return self.process.poll()

    def build_command(
        self,
        sumocfg_path: str,
        use_gui: bool = False,
        step_length: float = 1.0,
        seed: int = 42,
        start_immediately: bool = True,
    ) -> list:
        binary_name = "sumo-gui" if use_gui else "sumo"
        binary = find_sumo_binary(binary_name)
        if not binary and use_gui:
            logger.warning("sumo-gui not found; falling back to headless sumo binary.")
            binary = find_sumo_binary("sumo")
            use_gui = False
        if not binary:
            raise FileNotFoundError(
                "SUMO executable not found. Install eclipse-sumo (`pip install eclipse-sumo traci sumolib`) "
                "or install SUMO and set SUMO_HOME."
            )

        self.use_gui = use_gui
        cmd = [
            binary,
            "-c", sumocfg_path,
            "--step-length", str(step_length),
            "--seed", str(seed),
            "--no-warnings", "true",
            "--duration-log.disable", "true",
            "--quit-on-end", "true" if not use_gui else "false",
        ]
        if use_gui and start_immediately:
            cmd.extend(["--start", "true"])
        return cmd

    def cleanup(self):
        if self.process is not None:
            try:
                if self.process.poll() is None:
                    self.process.terminate()
                    try:
                        self.process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        self.process.kill()
            except Exception as e:
                logger.warning(f"Error terminating SUMO process: {e}")
            finally:
                self.process = None
                self.port = None
