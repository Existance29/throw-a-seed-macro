import Quartz
from AppKit import NSWorkspace
from ApplicationServices import (
    AXUIElementCreateApplication,
    AXUIElementCopyAttributeValue
)

for app in NSWorkspace.sharedWorkspace().runningApplications():
    name = app.localizedName() or ""

    if "Roblox" in name:
        pid = app.processIdentifier()
        ax_app = AXUIElementCreateApplication(pid)

        err, windows = AXUIElementCopyAttributeValue(
            ax_app, "AXWindows", None
        )

        err2, focused = AXUIElementCopyAttributeValue(
            ax_app, "AXFocusedWindow", None
        )

        print(f"\nApp: {name}")
        print(f"PID: {pid}")
        print(f"AXWindows error: {err}")
        print(f"Windows: {windows}")
        print(f"Focused window error: {err2}")
        print(f"Focused window: {focused}")