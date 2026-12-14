"""Fixtures of the infrastructure guards (features 005 and 013).

These checks look at the repository and the test tooling as a whole (project file,
versions, lock file, build contents, the marker rule, the style guard), not at one
source module, so they live outside ``tests/aoc_framework``. They reuse the boundary
scanner and the allow-lists of ``tests/aoc_framework/package`` and the helper modules
of this folder, loaded by path (tests run with ``--import-mode=importlib``, so
siblings cannot be imported).
"""

# Standard libraries
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType

# Third-party packages
import pytest

# Local application
# None

HERE = Path(__file__).resolve().parent
REPOSITORY = HERE.parents[1]
PACKAGE_DIR = REPOSITORY / "tests" / "aoc_framework" / "package"
ROOT_CONFTEST = HERE.parent / "conftest.py"
ROOT_VARIABLE = "REPOSITORY_ROOT"
PINNED_UV = ((0, 13, 13), (0, 14, 0))


def load_by_path(*, name: str, path: Path) -> ModuleType:
    """Import a plain module from ``path`` under the unique ``name``."""
    cached = sys.modules.get(name)
    if cached is not None:
        return cached
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="session")
def scanning() -> ModuleType:
    """Return the boundary scanner module."""
    return load_by_path(name="boundary_scanning", path=PACKAGE_DIR / "scanning.py")


@pytest.fixture(scope="session")
def allowlists() -> ModuleType:
    """Return the allow-lists module."""
    return load_by_path(name="boundary_allowlists", path=PACKAGE_DIR / "allowlists.py")


@pytest.fixture(scope="session")
def callsites() -> ModuleType:
    """Return the call-site scanner module (rules C1 to C3)."""
    return load_by_path(name="call_site_scanner", path=HERE / "callsites.py")


@pytest.fixture(scope="session")
def ci_reader() -> ModuleType:
    """Return the small reader of ``.gitlab-ci.yml`` (no YAML library)."""
    return load_by_path(name="ci_file_reader", path=HERE / "ci_reader.py")


@pytest.fixture(scope="session")
def excluded_names() -> ModuleType:
    """Return the module that lists the method names rule C3 skips."""
    return load_by_path(name="call_site_excluded", path=HERE / "excluded_names.py")


@pytest.fixture(scope="session")
def repository_root() -> Path:
    """Return the tree to check: the repository, or ``REPOSITORY_ROOT`` when set.

    The mutation runs point this at a copy with a planted mismatch.
    """
    override = os.environ.get(ROOT_VARIABLE, "").strip()
    return Path(override) if override else REPOSITORY


def uv_version(*, uv: str) -> tuple[int, ...]:
    """Return the version of the installed ``uv`` as a tuple of numbers."""
    text = subprocess.run(  # noqa: S603  # fixed command
        [uv, "--version"], capture_output=True, text=True, check=True
    ).stdout
    match = re.search(r"(\d+)\.(\d+)\.(\d+)", text)
    assert match is not None, text
    return tuple(int(part) for part in match.groups())


@pytest.fixture(scope="session")
def built(
    tmp_path_factory: pytest.TempPathFactory, repository_root: Path
) -> dict[str, Path]:
    """Build the wheel and the sdist offline once and return their paths."""
    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv is not on PATH, so the package cannot be built here")
    found = uv_version(uv=uv)
    if not PINNED_UV[0] <= found < PINNED_UV[1]:
        pytest.fail(
            f"uv {'.'.join(map(str, found))} is outside the pinned uv_build range "
            ">=0.13.13,<0.14; update [build-system] and the dev group together"
        )
    work = tmp_path_factory.mktemp("build")
    out = work / "dist"
    environment = {
        "PATH": os.environ["PATH"],
        "HOME": str(work),
        "UV_OFFLINE": "1",
        "UV_CACHE_DIR": os.environ.get(
            "UV_CACHE_DIR", str(Path.home() / ".cache" / "uv")
        ),
    }
    if "UV_PYTHON_INSTALL_DIR" in os.environ:
        environment["UV_PYTHON_INSTALL_DIR"] = os.environ["UV_PYTHON_INSTALL_DIR"]
    for kind in ("--wheel", "--sdist"):
        completed = subprocess.run(  # noqa: S603  # fixed command
            [
                uv,
                "build",
                str(repository_root),
                kind,
                "--no-build-isolation",
                "--offline",
                "--python",
                sys.executable,
                "--out-dir",
                str(out),
            ],
            env=environment,
            cwd=work,
            capture_output=True,
            text=True,
            check=False,
        )
        assert completed.returncode == 0, completed.stderr
    return {
        "wheel": next(out.glob("*.whl")),
        "sdist": next(out.glob("*.tar.gz")),
    }


@pytest.fixture(scope="session")
def tracked_text_files(repository_root: Path) -> dict[str, str]:
    """Return ``{relative path: text}`` of every tracked file that is valid UTF-8.

    Only files that git tracks are read, so the data folder, ``dist/``, caches and the
    git-ignored solutions are never touched. The test is skipped with a reason when the
    tree is not a git work tree (for example a plain copy).
    """
    git = shutil.which("git")
    if git is None:
        pytest.skip("git is not on PATH")
    listed = subprocess.run(  # noqa: S603  # fixed command
        [git, "-C", str(repository_root), "ls-files", "-z"],
        capture_output=True,
        check=False,
    )
    if listed.returncode != 0:
        pytest.skip("the repository root is not a git work tree")
    texts: dict[str, str] = {}
    for name in listed.stdout.decode().split("\0"):
        path = repository_root / name
        if not name or not path.is_file():
            continue
        try:
            texts[name] = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # a binary file
    return texts


@pytest.fixture
def root_conftest() -> ModuleType:
    """Load ``tests/conftest.py`` as a plain module to test its hooks and rules."""
    spec = importlib.util.spec_from_file_location("conftest_under_test", ROOT_CONFTEST)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def style_scanner() -> ModuleType:
    """Load the style scanner (``style_scanner.py`` of this folder) by path."""
    path = HERE / "style_scanner.py"
    spec = importlib.util.spec_from_file_location("style_scanner_under_test", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def support_scanner() -> ModuleType:
    """Load the support scanner (``support_scanner.py`` of this folder) by path."""
    path = HERE / "support_scanner.py"
    spec = importlib.util.spec_from_file_location("support_scanner_under_test", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def source_scanner() -> ModuleType:
    """Load the source scanner (``source_scanner.py`` of this folder) by path."""
    path = HERE / "source_scanner.py"
    spec = importlib.util.spec_from_file_location("source_scanner_under_test", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def behavior_scanner() -> ModuleType:
    """Load the behavior scanner (``behavior_scanner.py`` of this folder) by path."""
    path = HERE / "behavior_scanner.py"
    spec = importlib.util.spec_from_file_location("behavior_scanner_under_test", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
