
"""Load the platform-specific bitmap_matcher Cython extension."""

import importlib.util
import importlib.machinery
import platform
import sys
from pathlib import Path


def _find_extension():
    """Find a compatible Cython extension for the current platform."""

    py_version = f"{sys.version_info.major}{sys.version_info.minor}"
    arch = platform.machine().lower()

    arch_map = {
        "amd64": "x86_64",
        "x86_64": "x86_64",
        "arm64": "arm64",
        "aarch64": "arm64",
        "i386": "x86",
        "i686": "x86",
    }
    arch = arch_map.get(arch, arch)

    # Only use extension suffixes supported by the current Python runtime.
    suffixes = importlib.machinery.EXTENSION_SUFFIXES

    # Search directories relative to this package.
    package_dir = Path(__file__).parent
    search_dirs = [
        package_dir,
        package_dir / "dist",
        package_dir / f"py{py_version}",
        package_dir / "dist" / f"py{py_version}",
    ]

    # Preferred filenames, from most specific to generic.
    patterns = [
        f"bitmap_matcher_py{py_version}_{arch}",
        f"bitmap_matcher_{arch}_py{py_version}",
        f"bitmap_matcher_py{py_version}",
        f"bitmap_matcher_{arch}",
        "bitmap_matcher",
    ]

    for directory in search_dirs:
        if not directory.is_dir():
            continue

        for pattern in patterns:
            for suffix in suffixes:
                extension = directory / f"{pattern}{suffix}"

                if extension.is_file():
                    return extension

    raise ImportError(
        f"No compatible bitmap_matcher extension found.\n"
        f"Python: {sys.version.split()[0]}\n"
        f"Platform: {platform.system()} ({arch})\n"
        f"Supported extensions: {suffixes}\n"
        f"Searched directories: {search_dirs}"
    )


def _load_extension():
    """Load the Cython extension and expose its public attributes."""

    extension_path = _find_extension()

    # The final module name must match the Cython initialization symbol:
    # PyInit_bitmap_matcher
    module_name = f"{__name__}.bitmap_matcher"

    spec = importlib.util.spec_from_file_location(
        module_name, extension_path
    )

    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load extension: {extension_path}")

    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module

    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(module_name, None)
        raise

    return module


# Load the extension and expose its public functions/classes.
_extension = _load_extension()

__all__ = [
    name for name in dir(_extension)
    if not name.startswith("_")
]

globals().update({
    name: getattr(_extension, name)
    for name in __all__
})
