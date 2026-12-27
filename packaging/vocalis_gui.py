"""Start script for the Windows app built with PyInstaller.

PyInstaller needs a script file as its entry point. It follows the imports from
here and bundles everything the application needs.
"""

import os
import sys

from platformdirs import user_cache_path

# librosa's pitch tracking uses numba, which caches compiled code next to the
# source files. Inside the app folder that may not be possible, so use a
# writable cache folder in the user's profile instead.
os.environ.setdefault(
    "NUMBA_CACHE_DIR",
    str(user_cache_path("Vocalis Analyzer", appauthor=False) / "numba"),
)

from vocalis_analyzer.gui.app import main  # noqa: E402  (after setting the variable)

sys.exit(main())
