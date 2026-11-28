"""
Windows Window Manager
Requires: pip install pywin32
"""
 
import win32gui
import win32con
import win32api
import win32process
import ctypes
import subprocess
import time
from typing import Optional
 
def launch_uri(
    uri: str,
    wait_for_window: str = None,
    timeout: float = 15.0,
    poll_interval: float = 0.2,
) -> Optional[int]:
    """
    Launch a URI / deep link using the Windows registered protocol handler.
    Works for custom schemes such as:
        googleplaygames://launch/?id=com.voidpet.dungeon
        steam://rungameid/480
        spotify:track:6rqhFgbbKwnb9MLmUQDhG6
        https://example.com
 
    Args:
        uri:              The full URI string to open.
        wait_for_window:  If provided, polls until a visible window whose title
                          contains this substring appears, then returns its HWND.
                          If None, returns None immediately after launching.
        timeout:          Seconds to wait for the window. Defaults to 15.
        poll_interval:    How often (seconds) to poll. Defaults to 0.2.
 
    Returns:
        The HWND (int) of the matched window if wait_for_window is set and
        found within the timeout, otherwise None.
 
    Raises:
        OSError: If no handler is registered for the URI scheme.
 
    Examples:
        # Fire and forget
        launch_uri("googleplaygames://launch/?id=com.voidpet.dungeon")
 
        # Wait for the game window
        hwnd = launch_uri(
            "googleplaygames://launch/?id=com.voidpet.dungeon",
            wait_for_window="Dungeon",
            timeout=30.0,
        )
        if hwnd:
            wm = WindowManager(hwnd)
    """
    import os
    os.startfile(uri)
 
    if wait_for_window is None:
        return None
 
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        hwnd = get_hwnd_by_title(wait_for_window)
        if hwnd is not None:
            return hwnd
        time.sleep(poll_interval)
 
    return None  # Timed out

def launch_app(
    path: str,
    args: list[str] = None,
    wait_for_window: str = None,
    timeout: float = 10.0,
    poll_interval: float = 0.2,
) -> Optional[int]:
    """
    Launch an application and optionally wait for its window to appear.
 
    Args:
        path:             Full path to the executable, or just the name if it's
                          on the system PATH (e.g. "notepad.exe").
        args:             Optional list of command-line arguments.
        wait_for_window:  If provided, polls until a visible window whose title
                          contains this substring appears, then returns its HWND.
                          If None, launches and returns the process PID instead.
        timeout:          Seconds to wait for the window before giving up.
                          Defaults to 10.
        poll_interval:    How often (seconds) to check for the window.
                          Defaults to 0.2.
 
    Returns:
        The HWND (int) of the matched window if wait_for_window is set,
        the process PID (int) if wait_for_window is None,
        or None if the window was not found within the timeout.
 
    Raises:
        FileNotFoundError: If the executable cannot be found.
 
    Examples:
        # Fire and forget — just get the PID
        pid = launch_app("notepad.exe")
 
        # Launch and get the HWND once the window is ready
        hwnd = launch_app("notepad.exe", wait_for_window="Notepad")
        wm = WindowManager(hwnd)
 
        # Launch with arguments
        hwnd = launch_app(
            r"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
            args=["--new-window", "https://example.com"],
            wait_for_window="Chrome",
        )
    """
    cmd = [path] + (args or [])
    proc = subprocess.Popen(cmd)
 
    if wait_for_window is None:
        return proc.pid
 
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        hwnd = get_hwnd_by_title(wait_for_window)
        if hwnd is not None:
            return hwnd
        time.sleep(poll_interval)
 
    return None  # Timed out

def get_hwnd_by_title(substring: str, case_sensitive: bool = False) -> Optional[int]:
    """
    Find the first window whose title contains the given substring.
 
    Args:
        substring: The string to search for within window titles.
        case_sensitive: Whether the search should be case-sensitive. Defaults to False.
 
    Returns:
        The HWND (int) of the first matching window, or None if not found.
 
    Example:
        hwnd = get_hwnd_by_title("Notepad")
        hwnd = get_hwnd_by_title("chrome", case_sensitive=False)
    """
    match = {"hwnd": None}
    search = substring if case_sensitive else substring.lower()
 
    def _callback(hwnd: int, _) -> bool:
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            candidate = title if case_sensitive else title.lower()
            if search in candidate:
                match["hwnd"] = hwnd
                return False  # Stop enumeration
        return True  # Continue enumeration
 
    win32gui.EnumWindows(_callback, None)
    return match["hwnd"]
 
 
class WindowManager:
    """
    Manages a single Windows window identified by its HWND.
 
    Args:
        hwnd: The window handle (HWND) to manage.
 
    Raises:
        ValueError: If the provided HWND does not correspond to a valid window.
 
    Example:
        hwnd = get_hwnd_by_title("Notepad")
        wm = WindowManager(hwnd)
        wm.bring_to_front()
        print(wm.get_rect())
        wm.close()
    """
 
    def __init__(self, hwnd: int):
        if not win32gui.IsWindow(hwnd):
            raise ValueError(f"HWND {hwnd} is not a valid window handle.")
        self.hwnd = hwnd
 
    @property
    def title(self) -> str:
        """Return the current window title."""
        return win32gui.GetWindowText(self.hwnd)
 
    @property
    def is_alive(self) -> bool:
        """Return True if the window handle is still valid."""
        return bool(win32gui.IsWindow(self.hwnd))
 
    def _assert_alive(self):
        if not self.is_alive:
            raise RuntimeError(f"Window {self.hwnd} no longer exists.")
 
    def close(self):
        """
        Send a WM_CLOSE message to the window (graceful close).
        Equivalent to clicking the X button.
        The application may prompt the user to save unsaved work.
        """
        self._assert_alive()
        win32gui.PostMessage(self.hwnd, win32con.WM_CLOSE, 0, 0)
 
    def force_close(self):
        """
        Forcefully terminate the process that owns this window.
        Use with caution — unsaved data will be lost.
        """
        self._assert_alive()
        _, pid = win32process.GetWindowThreadProcessId(self.hwnd)
        handle = ctypes.windll.kernel32.OpenProcess(0x0001, False, pid)  # PROCESS_TERMINATE
        if handle:
            ctypes.windll.kernel32.TerminateProcess(handle, 0)
            ctypes.windll.kernel32.CloseHandle(handle)
 
    def bring_to_front(self):
        """
        Bring the window to the foreground and give it focus.
        Restores the window first if it is minimised.
        """
        self._assert_alive()
 
        # Restore if minimised
        placement = win32gui.GetWindowPlacement(self.hwnd)
        if placement[1] == win32con.SW_SHOWMINIMIZED:
            win32gui.ShowWindow(self.hwnd, win32con.SW_RESTORE)
 
        # SetForegroundWindow can be blocked by Windows when the calling
        # process is not the foreground process. The workaround below uses
        # an AttachThreadInput trick to reliably steal focus.
        current_thread = win32api.GetCurrentThreadId()
        target_thread, _ = win32process.GetWindowThreadProcessId(self.hwnd)
 
        if current_thread != target_thread:
            ctypes.windll.user32.AttachThreadInput(current_thread, target_thread, True)
 
        win32gui.SetForegroundWindow(self.hwnd)
        win32gui.BringWindowToTop(self.hwnd)
 
        if current_thread != target_thread:
            ctypes.windll.user32.AttachThreadInput(current_thread, target_thread, False)
 
    def get_rect(self) -> dict:
        """
        Return the window's position and size.
 
        Returns:
            A dict with keys: left, top, right, bottom, width, height.
            All values are in screen pixels.
 
        Example:
            {"left": 100, "top": 200, "right": 900, "bottom": 700,
             "width": 800, "height": 500}
        """
        self._assert_alive()
        left, top, right, bottom = win32gui.GetWindowRect(self.hwnd)
        return {
            "left":   left,
            "top":    top,
            "right":  right,
            "bottom": bottom,
            "width":  right - left,
            "height": bottom - top,
        }
 
    def get_client_rect(self) -> dict:
        """
        Return the window's *client area* size (excludes title bar and borders).
 
        Returns:
            A dict with keys: width, height.
        """
        self._assert_alive()
        left, top, right, bottom = win32gui.GetClientRect(self.hwnd)
        return {
            "width":  right - left,
            "height": bottom - top,
        }
 
    def move(self, x: int, y: int):
        """Move the window to (x, y) without changing its size."""
        self._assert_alive()
        rect = self.get_rect()
        win32gui.MoveWindow(self.hwnd, x, y, rect["width"], rect["height"], True)
 
    def resize(self, width: int, height: int):
        """Resize the window without moving it."""
        self._assert_alive()
        rect = self.get_rect()
        win32gui.MoveWindow(self.hwnd, rect["left"], rect["top"], width, height, True)
 
    def move_and_resize(self, x: int, y: int, width: int, height: int):
        """Move and resize the window in one call."""
        self._assert_alive()
        win32gui.MoveWindow(self.hwnd, x, y, width, height, True)
 
    def minimise(self):
        """Minimise the window to the taskbar."""
        self._assert_alive()
        win32gui.ShowWindow(self.hwnd, win32con.SW_MINIMIZE)
 
    def maximise(self):
        """Maximise the window to fill the screen."""
        self._assert_alive()
        win32gui.ShowWindow(self.hwnd, win32con.SW_MAXIMIZE)
 
    def restore(self):
        """Restore a minimised or maximised window to its normal size."""
        self._assert_alive()
        win32gui.ShowWindow(self.hwnd, win32con.SW_RESTORE)
 
    def __repr__(self) -> str:
        alive = self.is_alive
        title = self.title if alive else "<closed>"
        return f"WindowManager(hwnd={self.hwnd}, title={title!r}, alive={alive})"
