"""The identity of the package: its distribution name and its version.

The package carries these itself, so they are the same in a checkout, in a source copy
and when installed (no project file and no package metadata are needed to read them).
To change the version, edit ``VERSION`` here and ``[project].version`` in
``pyproject.toml`` together, then run ``uv lock``; a guard test compares both and the
lock file.
"""

NAME = "advent-of-code-framework"
VERSION = "0.5.0"
