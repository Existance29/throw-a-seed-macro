"""
macOS Window Manager
Requires: pip install pyobjc-framework-Cocoa pyobjc-framework-Quartz
 
Uses the Accessibility API — you MUST grant the running app (e.g. Terminal,
your IDE, or Python) Accessibility access in:
  System Settings → Privacy & Security → Accessibility
"""
 
import Quartz
from AppKit import NSWorkspace, NSRunningApplication
from ApplicationServices import (
    AXUIElementCreateApplication,
    AXUIElementCreateSystemWide,
    AXUIElementCopyAttributeValue,
    AXUIElementSetAttributeValue,
    AXUIElementPerformAction,
    AXValueCreate,
    AXValueGetValue,
    kAXValueCGPointType,
    kAXValueCGSizeType,
    kAXErrorSuccess
)
from Quartz import CGPoint, CGSize
import CoreFoundation
from typing import Optional
import objc
 
 
# ---------------------------------------------------------------------------
# Accessibility attribute / action constants
# ---------------------------------------------------------------------------
kAXWindowsAttribute       = "AXWindows"
kAXFocusedWindowAttribute = "AXFocusedWindow"
kAXTitleAttribute         = "AXTitle"
kAXPositionAttribute      = "AXPosition"
kAXSizeAttribute          = "AXSize"
kAXMinimizedAttribute     = "AXMinimized"
kAXCloseButtonAttribute   = "AXCloseButton"
kAXRaiseAction            = "AXRaise"
kAXPressAction            = "AXPress"
kAXMainAttribute          = "AXMain"
 
 
def _ax_get(element, attribute):
    """Return an AX attribute value, or None on failure."""
    err, value = AXUIElementCopyAttributeValue(element, attribute, None)
    return value if err == 0 else None
 
 
def _ax_set(element, attribute, value) -> bool:
    """Set an AX attribute value. Returns True on success."""
    err = AXUIElementSetAttributeValue(element, attribute, value)
    return err == 0
 
 
def _ax_action(element, action) -> bool:
    """Perform an AX action. Returns True on success."""
    err = AXUIElementPerformAction(element, action)
    return err == 0
 
 
# ---------------------------------------------------------------------------
# Module-level helper
# ---------------------------------------------------------------------------
 
def get_window_by_title(
    substring: str,
    case_sensitive: bool = False,
) -> Optional[tuple]:
    """
    Find the first visible window whose title contains *substring*.
 
    Searches across all running applications.
 
    Args:
        substring: Text to look for inside window titles.
        case_sensitive: Whether matching is case-sensitive. Defaults to False.
 
    Returns:
        A (pid, ax_window_element) tuple, or None if no match is found.
        Pass the pid to WindowManager; keep ax_window_element if you need it.
 
    Example:
        result = get_window_by_title("Safari")
        if result:
            pid, _ = result
            wm = WindowManager(pid)
    """
    search = substring if case_sensitive else substring.lower()
 
    for app in NSWorkspace.sharedWorkspace().runningApplications():
        pid = app.processIdentifier()
        ax_app = AXUIElementCreateApplication(pid)
        windows = _ax_get(ax_app, kAXWindowsAttribute)
        if not windows:
            continue
        for win in windows:
            title = _ax_get(win, kAXTitleAttribute) or ""
            candidate = title if case_sensitive else title.lower()
            if search in candidate:
                return pid, win
    return None
 
def get_pid_by_app_name(name: str) -> Optional[int]:
    """Find a running application by its name, regardless of window state."""

    apps = NSWorkspace.sharedWorkspace().runningApplications()

    # Prefer exact match
    for app in apps:
        app_name = app.localizedName() or ""

        if app_name.lower() == name.lower():
            return app.processIdentifier()

    # Fall back to partial match
    for app in apps:
        app_name = app.localizedName() or ""

        if name.lower() in app_name.lower():
            return app.processIdentifier()

    return None
 
# ---------------------------------------------------------------------------
# WindowManager
# ---------------------------------------------------------------------------
 
class WindowManager:
    """
    Manages the *focused / main* window of a macOS application via the
    Accessibility API.
 
    Args:
        pid: The process ID (int) of the target application.
 
    Raises:
        RuntimeError: If Accessibility access has not been granted.
        ValueError:   If no window can be found for the given PID.
 
    Example:
        result = get_window_by_title("Finder")
        if result:
            pid, _ = result
            wm = WindowManager(pid)
            wm.bring_to_front()
            print(wm.get_rect())
            wm.close()
    """
 
    def __init__(self, pid: int):
        self.pid = pid
        self._ax_app = AXUIElementCreateApplication(pid)
        # Verify accessibility is available
        windows = _ax_get(self._ax_app, kAXWindowsAttribute)
        if windows is None:
            raise RuntimeError(
                f"Cannot access windows for PID {pid}. "
                "Grant Accessibility permission in System Settings → "
                "Privacy & Security → Accessibility."
            )
 
    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
 
    def _get_main_window(self):
        """Return the focused/main AX window element."""
        win = _ax_get(self._ax_app, kAXFocusedWindowAttribute)
        if win is None:
            windows = _ax_get(self._ax_app, kAXWindowsAttribute)
            if windows:
                win = windows[0]
        if win is None:
            raise RuntimeError(f"No window found for PID {self.pid}.")
        return win
 
    def _ns_app(self) -> Optional[NSRunningApplication]:
        apps = NSRunningApplication.runningApplicationsWithBundleIdentifier_(
            NSWorkspace.sharedWorkspace()
            .runningApplications()
        )
        # Fall back to iterating by PID
        for app in NSWorkspace.sharedWorkspace().runningApplications():
            if app.processIdentifier() == self.pid:
                return app
        return None
 
    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------
 
    @property
    def title(self) -> str:
        """Return the title of the main window."""
        try:
            win = self._get_main_window()
            return _ax_get(win, kAXTitleAttribute) or ""
        except RuntimeError:
            return ""
 
    @property
    def is_alive(self) -> bool:
        """Return True if the application process is still running."""
        for app in NSWorkspace.sharedWorkspace().runningApplications():
            if app.processIdentifier() == self.pid:
                return True
        return False
 
    def _assert_alive(self):
        if not self.is_alive:
            raise RuntimeError(f"Application with PID {self.pid} is no longer running.")
 
    # ------------------------------------------------------------------
    # Core operations
    # ------------------------------------------------------------------
 
    def close(self):
        """
        Close the main window by pressing its AXCloseButton.
        The application may prompt to save unsaved work.
        """
        self._assert_alive()
        win = self._get_main_window()
        close_btn = _ax_get(win, kAXCloseButtonAttribute)
        if close_btn is None:
            raise RuntimeError("Could not find the close button for this window.")
        _ax_action(close_btn, kAXPressAction)
 
    def force_close(self):
        """
        Forcefully terminate the application process.
        Unsaved data will be lost.
        """
        self._assert_alive()
        import signal, os
        os.kill(self.pid, signal.SIGKILL)
 
    def quit(self):
        """
        Ask the application to quit gracefully (equivalent to Cmd+Q).
        """
        self._assert_alive()
        for app in NSWorkspace.sharedWorkspace().runningApplications():
            if app.processIdentifier() == self.pid:
                app.terminate()
                return
        raise RuntimeError(f"No running application found for PID {self.pid}.")
 
    def bring_to_front(self):
        """
        Bring the application to the foreground and raise its main window.
        Unminimises the window if it is minimised.
        """
        self._assert_alive()
 
        # Activate the application
        for app in NSWorkspace.sharedWorkspace().runningApplications():
            if app.processIdentifier() == self.pid:
                app.activateWithOptions_(1 << 1)  # NSApplicationActivateIgnoringOtherApps
                break
 
        win = self._get_main_window()
 
        # Unminimise if needed
        minimised = _ax_get(win, kAXMinimizedAttribute)
        if minimised:
            _ax_set(win, kAXMinimizedAttribute, False)
 
        # Raise the window
        _ax_action(win, kAXRaiseAction)
 
    def get_rect(self) -> dict:
        """
        Return the main window's position and size in screen coordinates.
 
        Returns:
            Dict with keys: x, y, width, height.
            (x, y) is the top-left corner; y increases downward.
 
        Example:
            {"x": 100, "y": 50, "width": 1200, "height": 800}
        """
        self._assert_alive()
        win = self._get_main_window()
 
        pos_val  = _ax_get(win, kAXPositionAttribute)
        size_val = _ax_get(win, kAXSizeAttribute)
 
        if pos_val is None or size_val is None:
            raise RuntimeError("Could not read window position/size.")
 
        point = CGPoint()
        size  = CGSize()
        AXValueGetValue(pos_val,  kAXValueCGPointType, point)
        AXValueGetValue(size_val, kAXValueCGSizeType,  size)
 
        return {
            "x":      int(point.x),
            "y":      int(point.y),
            "width":  int(size.width),
            "height": int(size.height),
        }
 
    # ------------------------------------------------------------------
    # Convenience helpers
    # ------------------------------------------------------------------
 
    def move(self, x: int, y: int):
        """Move the main window to (x, y) without changing its size."""
        self._assert_alive()
        win = self._get_main_window()
        point = CGPoint(x, y)
        val = AXValueCreate(kAXValueCGPointType, point)
        if not _ax_set(win, kAXPositionAttribute, val):
            raise RuntimeError("Failed to move window — check Accessibility permissions.")
 
    def resize(self, width: int, height: int):
        """Resize the main window without moving it."""
        self._assert_alive()
        win = self._get_main_window()
        size = CGSize(width, height)
        val = AXValueCreate(kAXValueCGSizeType, size)
        if not _ax_set(win, kAXSizeAttribute, val):
            raise RuntimeError("Failed to resize window — check Accessibility permissions.")
 
    def move_and_resize(self, x: int, y: int, width: int, height: int):
        """Move and resize the main window in two consecutive calls."""
        self.move(x, y)
        self.resize(width, height)
 
    def minimise(self):
        """Minimise the main window to the Dock."""
        self._assert_alive()
        win = self._get_main_window()
        _ax_set(win, kAXMinimizedAttribute, True)
    
    def maximise(self):
        """Maximise the main window to fill the screen."""
        self._assert_alive()

        win = self._get_main_window()

        pos = AXValueCreate(kAXValueCGPointType, CGPoint(0, 0))

        size = AXValueCreate(kAXValueCGSizeType, CGSize(99999, 99999))

        if not _ax_set(win, kAXPositionAttribute, pos):
            raise RuntimeError("Failed to maximise window position.")

        if not _ax_set(win, kAXSizeAttribute, size):
            raise RuntimeError("Failed to maximise window size.")
    
    def fullscreen(self):
        """Set an app to fullscreen mode"""
        win = self._get_main_window()

        # Try setting fullscreen state
        result = AXUIElementSetAttributeValue(win, "AXFullScreen", objc.YES) #if fullscreen else objc.NO)
        if result == kAXErrorSuccess:
            raise RuntimeError("Failed to fullscreen window")
 
    def restore(self):
        """Restore a minimised window."""
        self._assert_alive()
        win = self._get_main_window()
        _ax_set(win, kAXMinimizedAttribute, False)
 
    def __repr__(self) -> str:
        alive = self.is_alive
        title = self.title if alive else "<closed>"
        return f"WindowManager(pid={self.pid}, title={title!r}, alive={alive})"
 