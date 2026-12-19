"""Unit tests for choosing the data folder and pointing aocd at it (FR-018, FR-019)."""

# Standard libraries
import json
import logging
import os
import stat
import sys
from collections.abc import Callable
from pathlib import Path

# Third-party packages
import aocd.cookies
import aocd.models
import aocd.runner
import pytest

# Local application
from aoc_framework.users import paths
from aoc_framework.users.errors import (
    REJECTION_REASONS,
    DataFolderNotFoundError,
    DataFolderRejectedError,
)
from aoc_framework.users.paths import (
    PACKAGE_DIR,
    _configure_if_chosen,
    configure_aocd,
    data_dir,
    ensure_private_dir,
    find_checkout_root,
    resolve_data_dir,
)
from aoc_framework.users.redaction import TOKEN_FILTER

REPO_ROOT = Path(__file__).resolve().parents[5]
PRIVATE_MODE = 0o700
VARIABLE = "AOC_FRAMEWORK_DATA_DIR"
(
    NOT_ABSOLUTE,
    INSIDE_PACKAGE,
    CANNOT_EXAMINE,
    NOT_A_DIRECTORY,
    NOT_OWNED,
    NOT_WRITABLE,
    NOT_A_DATA_FOLDER,
    DIFFERENT_FOLDER,
) = (reason for reason, _fix in REJECTION_REASONS)


def mode_of(path: Path) -> int:
    """Return the permission bits of ``path``."""
    return stat.S_IMODE(path.stat().st_mode)


def make_checkout(root: Path, *, name: str = "advent-of-code-framework") -> Path:
    """Build the layout of a checkout under ``root`` and return the module path."""
    module = root / "src" / "aoc_framework" / "users" / "paths.py"
    module.parent.mkdir(parents=True)
    module.write_text("", encoding="utf-8")
    (root / "pyproject.toml").write_text(
        f'[project]\nname = "{name}"\n', encoding="utf-8"
    )
    return module


def refusal(*, call: Callable[[], object], source: str, reason: str) -> None:
    """Check that ``call`` is refused for ``reason``, naming ``source``."""
    with pytest.raises(DataFolderRejectedError) as raised:
        call()
    assert f"(from {source})" in str(raised.value)
    assert f"cannot be used: {reason}" in str(raised.value)


# ---------------------------------------------------------------- checkout detection


@pytest.mark.unit
def test_the_real_source_is_a_checkout() -> None:
    """Show that the real source is a checkout."""
    # Act / Assert
    assert find_checkout_root() == REPO_ROOT


@pytest.mark.unit
def test_a_checkout_layout_with_the_right_project_name_is_found(tmp_path: Path) -> None:
    """Show that a checkout layout with the right project name is found."""
    # Act
    module = make_checkout(tmp_path)

    # Assert
    assert find_checkout_root(start=module) == tmp_path


@pytest.mark.unit
def test_a_symlink_to_the_module_is_resolved(tmp_path: Path) -> None:
    """Show that a symlink to the module is resolved."""
    # Arrange
    module = make_checkout(tmp_path / "repo")
    link = tmp_path / "link.py"

    # Act
    link.symlink_to(module)

    # Assert
    assert find_checkout_root(start=link) == tmp_path / "repo"


@pytest.mark.unit
def test_an_installed_layout_is_not_a_checkout(tmp_path: Path) -> None:
    """Show that an installed layout is not a checkout."""
    # Arrange
    module = tmp_path / "venv" / "lib" / "site-packages" / "aoc_framework" / "users"
    module.mkdir(parents=True)

    # Act
    (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")

    # Assert
    assert find_checkout_root(start=module / "paths.py") is None


@pytest.mark.unit
def test_another_project_in_the_same_layout_is_not_a_checkout(tmp_path: Path) -> None:
    """Show that another project in the same layout is not a checkout."""
    # Act
    module = make_checkout(tmp_path, name="some-other-project")

    # Assert
    assert find_checkout_root(start=module) is None


@pytest.mark.unit
def test_a_very_short_path_is_not_a_checkout() -> None:
    """Show that a very short path is not a checkout."""
    # Act / Assert
    assert find_checkout_root(start=Path("/paths.py")) is None


@pytest.mark.unit
@pytest.mark.parametrize("kind", ["not toml", "directory", "bad utf8", "no project"])
def test_an_unusable_project_file_means_not_a_checkout(
    tmp_path: Path, kind: str
) -> None:
    """Show that an unusable project file means not a checkout."""
    # Arrange
    module = make_checkout(tmp_path)
    project = tmp_path / "pyproject.toml"
    project.unlink()

    # Act
    if kind == "directory":
        project.mkdir()
    elif kind == "bad utf8":
        project.write_bytes(b"\xff\xfe\x00")
    else:
        project.write_text("[[[" if kind == "not toml" else "[tool.x]\n", "utf-8")

    # Assert
    assert find_checkout_root(start=module) is None


@pytest.mark.unit
def test_a_project_entry_that_is_not_a_table_means_not_a_checkout(
    tmp_path: Path,
) -> None:
    """Show that a project entry that is not a table is not a checkout."""
    # Arrange
    module = make_checkout(tmp_path)
    (tmp_path / "pyproject.toml").write_text('project = "text"\n', encoding="utf-8")

    # Act / Assert
    assert find_checkout_root(start=module) is None


# ---------------------------------------------------------------- resolution order


@pytest.mark.unit
def test_the_default_data_dir_is_aoc_data_in_the_checkout() -> None:
    """Show that the default data dir is aoc data in the checkout."""
    # Act / Assert
    assert resolve_data_dir() == REPO_ROOT / "aoc-data"


@pytest.mark.unit
def test_an_explicit_data_dir_wins_over_the_variable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that an explicit data dir wins over the variable."""
    # Act
    monkeypatch.setenv(VARIABLE, str(tmp_path / "from-variable"))

    # Assert
    assert resolve_data_dir(data_dir=tmp_path / "elsewhere") == tmp_path / "elsewhere"


@pytest.mark.unit
def test_the_variable_wins_over_the_checkout_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the variable wins over the checkout default."""
    # Act
    monkeypatch.setenv(VARIABLE, str(tmp_path / "chosen"))

    # Assert
    assert resolve_data_dir() == tmp_path / "chosen"


@pytest.mark.unit
@pytest.mark.parametrize("value", ["", "   ", "\t\n"])
def test_an_empty_or_blank_variable_is_ignored(
    value: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that an empty or blank variable is ignored."""
    # Act
    monkeypatch.setenv(VARIABLE, value)

    # Assert
    assert resolve_data_dir() == REPO_ROOT / "aoc-data"


@pytest.mark.unit
def test_a_variable_with_spaces_around_the_folder_is_stripped(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that spaces around the variable's folder are ignored."""
    # Act
    monkeypatch.setenv(VARIABLE, f"  {tmp_path / 'chosen'}\t ")

    # Assert
    assert resolve_data_dir() == tmp_path / "chosen"


@pytest.mark.unit
@pytest.mark.usefixtures("no_data_folder")
def test_with_nothing_chosen_the_error_is_lazy_and_creates_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that with nothing chosen the error is lazy and creates nothing."""
    # Arrange
    monkeypatch.chdir(tmp_path)

    # Act / Assert
    with pytest.raises(DataFolderNotFoundError, match=r"configure_aocd"):
        resolve_data_dir()
    with pytest.raises(DataFolderNotFoundError):
        data_dir()

    assert list(tmp_path.iterdir()) == []


@pytest.mark.unit
@pytest.mark.parametrize("value", ["relative/folder", "~/folder", "./x", "."])
def test_a_relative_variable_is_refused_naming_the_variable(
    value: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a relative variable is refused naming the variable."""
    # Arrange
    monkeypatch.setenv(VARIABLE, value)

    # Act / Assert
    refusal(call=resolve_data_dir, source=VARIABLE, reason=NOT_ABSOLUTE)


@pytest.mark.unit
@pytest.mark.parametrize("value", ["relative", "~/x", ""])
def test_a_relative_or_empty_argument_is_refused(value: str) -> None:
    """Show that a relative or empty argument is refused."""
    # Act / Assert
    refusal(
        call=lambda: resolve_data_dir(data_dir=Path(value)),
        source="argument",
        reason=NOT_ABSOLUTE,
    )


@pytest.mark.unit
def test_a_value_that_cannot_be_resolved_is_refused() -> None:
    """Show that a value that cannot be resolved is refused."""
    # Act / Assert
    refusal(
        call=lambda: resolve_data_dir(data_dir=Path("/folder\x00name")),
        source="argument",
        reason=CANNOT_EXAMINE,
    )


# ---------------------------------------------------------------- refusal reasons


@pytest.mark.unit
def test_a_folder_inside_the_package_is_refused() -> None:
    """Show that a folder inside the package is refused."""
    # Act / Assert
    refusal(
        call=lambda: resolve_data_dir(data_dir=PACKAGE_DIR / "data"),
        source="argument",
        reason=INSIDE_PACKAGE,
    )


@pytest.mark.unit
def test_a_file_instead_of_a_folder_is_refused(tmp_path: Path) -> None:
    """Show that a file instead of a folder is refused."""
    # Arrange
    target = tmp_path / "a-file"
    target.write_text("", encoding="utf-8")

    # Act / Assert
    refusal(
        call=lambda: resolve_data_dir(data_dir=target),
        source="argument",
        reason=NOT_A_DIRECTORY,
    )


@pytest.mark.unit
def test_a_folder_of_another_user_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a folder of another user is refused."""
    # Arrange
    monkeypatch.setattr(os, "getuid", lambda: tmp_path.stat().st_uid + 1)

    # Act / Assert
    refusal(
        call=lambda: resolve_data_dir(data_dir=tmp_path),
        source="argument",
        reason=NOT_OWNED,
    )


@pytest.mark.unit
def test_a_folder_that_cannot_be_written_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a folder that cannot be written is refused."""
    # The CI image runs as root, which can write anywhere, so the check is patched.

    # Arrange
    monkeypatch.setattr(os, "access", lambda *_args, **_kwargs: False)

    # Act / Assert
    refusal(
        call=lambda: resolve_data_dir(data_dir=tmp_path),
        source="argument",
        reason=NOT_WRITABLE,
    )


@pytest.mark.unit
def test_a_folder_that_cannot_be_examined_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a folder that cannot be examined is refused."""
    # Arrange
    real_stat = Path.stat

    def denied(self: Path, *, follow_symlinks: bool = True) -> os.stat_result:
        if self == tmp_path:
            raise PermissionError
        return real_stat(self, follow_symlinks=follow_symlinks)

    monkeypatch.setattr(Path, "stat", denied)

    # Act / Assert
    refusal(
        call=lambda: resolve_data_dir(data_dir=tmp_path),
        source="argument",
        reason=CANNOT_EXAMINE,
    )


@pytest.mark.unit
def test_a_new_folder_that_ends_up_owned_by_someone_else_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a new folder that ends up owned by someone else is refused."""
    # Arrange
    owner = tmp_path.stat().st_uid
    monkeypatch.setattr(os, "getuid", lambda: owner + 1)
    target = tmp_path / "data"

    # The folder is missing, so the read-only check passes; the check after creation
    # (open without following links, then fstat) is what catches the wrong owner.

    # Act / Assert
    refusal(
        call=lambda: configure_aocd(data_dir=target),
        source="argument",
        reason=NOT_OWNED,
    )


@pytest.mark.unit
def test_a_folder_that_cannot_be_listed_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a folder that cannot be listed is refused."""

    # Arrange
    def fail(_folder: object) -> list[str]:
        raise PermissionError

    monkeypatch.setattr(os, "listdir", fail)

    # Act / Assert
    refusal(
        call=lambda: resolve_data_dir(data_dir=tmp_path),
        source="argument",
        reason=CANNOT_EXAMINE,
    )


@pytest.mark.unit
def test_a_non_empty_folder_that_is_not_a_data_folder_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a non empty folder that is not a data folder is refused."""
    # Arrange
    (tmp_path / "notes.txt").write_text("", encoding="utf-8")
    monkeypatch.setenv(VARIABLE, str(tmp_path))

    # Act / Assert
    refusal(call=resolve_data_dir, source=VARIABLE, reason=NOT_A_DATA_FOLDER)


@pytest.mark.unit
def test_the_refusal_is_checked_before_anything_is_written(tmp_path: Path) -> None:
    """Show that the refusal is checked before anything is written."""
    # Arrange
    (tmp_path / "notes.txt").write_text("keep", encoding="utf-8")
    tmp_path.chmod(0o755)

    # Act / Assert
    with pytest.raises(DataFolderRejectedError):
        configure_aocd(data_dir=tmp_path)

    assert mode_of(tmp_path) == 0o755
    assert sorted(p.name for p in tmp_path.iterdir()) == ["notes.txt"]


ACCEPTED_CONTENTS = {
    "new folder": None,
    "empty folder": {},
    "lock file only": {".tokens.lock": ""},
    "legacy tokens only": {"tokens.json": "{}"},
    "legacy users only": {"users.json": "{}"},
    "aocd memo only": {"token2id.json": "{}"},
    "settings file": {"config.json": '{"request_gap": 2}'},
    "accounts file and other folders": {"accounts.json": "{}", "prose": None},
}


@pytest.mark.unit
@pytest.mark.parametrize(
    "contents", ACCEPTED_CONTENTS.values(), ids=list(ACCEPTED_CONTENTS)
)
def test_new_empty_and_framework_made_folders_are_accepted(
    tmp_path: Path, contents: dict[str, str | None] | None
) -> None:
    """Show that new empty and framework made folders are accepted."""
    # Arrange
    target = tmp_path / "data"

    # Act
    if contents is not None:
        target.mkdir()
        for name, text in contents.items():
            if text is None:
                (target / name).mkdir()
            else:
                (target / name).write_text(text, encoding="utf-8")

    # Assert
    assert resolve_data_dir(data_dir=target) == target
    assert configure_aocd(data_dir=target) == target
    assert configure_aocd(data_dir=target) == target  # a second call works too


@pytest.mark.unit
@pytest.mark.parametrize("text", ["[1, 2]", "not json", '"text"'])
def test_a_settings_file_that_is_not_a_json_object_makes_the_folder_foreign(
    tmp_path: Path, text: str
) -> None:
    """Show that a settings file that is not a json object makes the folder foreign."""
    # Arrange
    (tmp_path / "config.json").write_text(text, encoding="utf-8")

    # Act / Assert
    refusal(
        call=lambda: resolve_data_dir(data_dir=tmp_path),
        source="argument",
        reason=NOT_A_DATA_FOLDER,
    )


@pytest.mark.unit
def test_a_marker_that_is_a_symlink_makes_the_folder_foreign(tmp_path: Path) -> None:
    """Show that a marker that is a symlink makes the folder foreign."""
    # Arrange
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    data = tmp_path / "data"
    data.mkdir()
    (data / "accounts.json").symlink_to(outside)

    # Act / Assert
    refusal(
        call=lambda: resolve_data_dir(data_dir=data),
        source="argument",
        reason=NOT_A_DATA_FOLDER,
    )


@pytest.mark.unit
def test_a_marker_owned_by_someone_else_makes_the_folder_foreign(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a marker owned by someone else makes the folder foreign."""
    # Arrange
    (tmp_path / "accounts.json").write_text("{}", encoding="utf-8")

    # Act
    monkeypatch.setattr(os, "getuid", lambda: tmp_path.stat().st_uid + 1)

    # Assert
    assert paths._is_data_folder(folder=tmp_path) is False


@pytest.mark.unit
def test_the_checkout_default_is_not_checked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the checkout default is not checked."""
    # Arrange
    module = make_checkout(tmp_path)
    (tmp_path / "aoc-data").mkdir()
    (tmp_path / "aoc-data" / "unrelated.txt").write_text("", encoding="utf-8")

    # Act
    monkeypatch.setattr(paths, "find_checkout_root", lambda **_kwargs: tmp_path)

    # Assert
    assert module.exists()
    assert resolve_data_dir() == tmp_path / "aoc-data"


# ---------------------------------------------------------------- the explicit record


@pytest.mark.unit
def test_ensure_private_dir_creates_an_owner_only_directory(tmp_path: Path) -> None:
    """Show that ensure private dir creates an owner only directory."""
    # Act
    target = tmp_path / "parent" / "aoc-data"

    # Assert
    assert ensure_private_dir(path=target) == target
    assert target.is_dir()
    assert mode_of(target) == PRIVATE_MODE


@pytest.mark.unit
def test_ensure_private_dir_tightens_a_looser_existing_directory(
    tmp_path: Path,
) -> None:
    """Show that ensure private dir tightens a looser existing directory."""
    # Arrange
    target = tmp_path / "aoc-data"
    target.mkdir()
    target.chmod(0o755)

    # Act
    ensure_private_dir(path=target)

    # Assert
    assert mode_of(target) == PRIVATE_MODE


@pytest.mark.unit
def test_configure_aocd_creates_the_directory_and_sets_the_environment(
    tmp_path: Path,
) -> None:
    """Show that configure aocd creates the directory and sets the environment."""
    # Act
    target = tmp_path / "aoc-data"

    # Assert
    assert configure_aocd(data_dir=target) == target
    assert mode_of(target) == PRIVATE_MODE
    assert os.environ["AOCD_DIR"] == str(target)
    assert os.environ["AOCD_CONFIG_DIR"] == str(target)


@pytest.mark.unit
def test_configure_aocd_makes_missing_parents_owner_only_too(tmp_path: Path) -> None:
    """Show that configure aocd makes missing parents owner only too."""
    # Arrange
    target = tmp_path / "one" / "two" / "aoc-data"

    # Act
    configure_aocd(data_dir=target)

    # Assert
    assert [
        mode_of(p) for p in (tmp_path / "one", tmp_path / "one" / "two", target)
    ] == [PRIVATE_MODE] * 3


@pytest.mark.unit
def test_configure_aocd_refuses_a_leaf_that_turns_out_to_be_a_symlink(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that configure aocd refuses a leaf that turns out to be a symlink."""
    # Arrange
    target = tmp_path / "data"
    other = tmp_path / "other"
    other.mkdir()

    def planted(self: Path, *_args: object, **_kwargs: object) -> None:
        self.symlink_to(other)
        raise FileExistsError

    monkeypatch.setattr(Path, "mkdir", planted)

    # Act / Assert
    refusal(
        call=lambda: configure_aocd(data_dir=target),
        source="argument",
        reason=NOT_A_DIRECTORY,
    )


@pytest.mark.unit
def test_a_folder_that_cannot_be_tightened_raises_and_redirects_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a failed tightening raises and redirects nothing."""
    # Arrange
    target = tmp_path / "data"
    target.mkdir()
    monkeypatch.delenv("AOCD_DIR", raising=False)

    def refused(path: Path) -> Path:
        message = f"cannot tighten {path}"
        raise PermissionError(message)

    monkeypatch.setattr(paths, "ensure_private_dir", refused)

    # Act / Assert
    with pytest.raises(PermissionError, match="cannot tighten"):
        configure_aocd(data_dir=target)
    assert "AOCD_DIR" not in os.environ


@pytest.mark.unit
def test_parents_that_cannot_be_made_private_raise_and_leave_no_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that failing parents raise and the folder itself is never made."""
    # Arrange
    target = tmp_path / "one" / "aoc-data"
    monkeypatch.delenv("AOCD_DIR", raising=False)

    def refused(root: Path, path: Path) -> Path:
        message = f"cannot make {path} private under {root}"
        raise PermissionError(message)

    monkeypatch.setattr(paths, "ensure_private_tree", refused)

    # Act / Assert
    with pytest.raises(PermissionError, match="cannot make"):
        configure_aocd(data_dir=target)
    assert not target.exists()
    assert "AOCD_DIR" not in os.environ


@pytest.mark.unit
def test_configure_aocd_without_create_does_not_make_the_directory(
    tmp_path: Path,
) -> None:
    """Show that configure aocd without create does not make the directory."""
    # Arrange
    target = tmp_path / "aoc-data"

    # Act
    configure_aocd(data_dir=target, create=False)

    # Assert
    assert not target.exists()
    assert os.environ["AOCD_DIR"] == str(target)


@pytest.mark.unit
def test_configure_aocd_patches_every_imported_aocd_copy_of_the_constants(
    tmp_path: Path,
) -> None:
    """Show that configure aocd patches every imported aocd copy of the constants."""
    # Act
    configure_aocd(data_dir=tmp_path)

    # Assert
    assert tmp_path == aocd.models.AOCD_DATA_DIR
    assert tmp_path == aocd.models.AOCD_CONFIG_DIR
    assert tmp_path == aocd.cookies.AOCD_CONFIG_DIR
    assert tmp_path == aocd.runner.AOCD_CONFIG_DIR


@pytest.mark.unit
def test_configure_aocd_resets_aocds_user_id_memo_when_the_folder_changes(
    tmp_path: Path,
) -> None:
    """Show that configure aocd resets aocds user id memo when the folder changes."""
    # Arrange
    setattr(aocd.models.User, "_token2id", {"stale": "github.old.9"})  # noqa: B010  # aocd's private memo, by name

    # Act
    configure_aocd(data_dir=tmp_path)

    # Assert
    assert getattr(aocd.models.User, "_token2id") is None  # noqa: B009  # aocd's private memo, by name


@pytest.mark.unit
def test_nothing_is_reset_when_aocd_already_points_at_the_folder(
    tmp_path: Path,
) -> None:
    """Show that nothing is reset when aocd already points at the folder."""
    # Arrange
    configure_aocd(data_dir=tmp_path)
    memo = {"primed": "github.me.1"}
    setattr(aocd.models.User, "_token2id", memo)  # noqa: B010  # aocd's private memo, by name

    data_dir()

    # Act
    configure_aocd(data_dir=tmp_path)

    # Assert
    assert getattr(aocd.models.User, "_token2id") is memo  # noqa: B009  # aocd's private memo, by name


@pytest.mark.unit
def test_a_difference_in_the_config_constant_alone_is_corrected(tmp_path: Path) -> None:
    """Show that a difference in the config constant alone is corrected."""
    # Arrange
    configure_aocd(data_dir=tmp_path)
    aocd.cookies.AOCD_CONFIG_DIR = tmp_path / "elsewhere"

    # Act
    data_dir()

    # Assert
    assert tmp_path == aocd.cookies.AOCD_CONFIG_DIR


@pytest.mark.unit
def test_configure_aocd_attaches_the_redaction_filter_once(tmp_path: Path) -> None:
    """Show that configure aocd attaches the redaction filter once."""
    # Arrange
    configure_aocd(data_dir=tmp_path)

    # Act
    configure_aocd(data_dir=tmp_path)

    # Assert
    assert logging.getLogger("aocd.utils").filters.count(TOKEN_FILTER) == 1
    assert logging.getLogger("aocd").filters.count(TOKEN_FILTER) == 1


@pytest.mark.unit
def test_a_second_different_explicit_folder_is_refused(tmp_path: Path) -> None:
    """Show that a second different explicit folder is refused."""
    # Arrange
    first = tmp_path / "first"
    configure_aocd(data_dir=first)

    # Act
    refusal(
        call=lambda: configure_aocd(data_dir=tmp_path / "second"),
        source="argument",
        reason=DIFFERENT_FOLDER,
    )

    # Assert
    assert data_dir() == first
    assert not (tmp_path / "second").exists()


@pytest.mark.unit
def test_only_an_explicit_configuration_sets_the_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that only an explicit configuration sets the record."""
    # Arrange
    monkeypatch.setenv(VARIABLE, str(tmp_path / "from-variable"))

    # Act
    configure_aocd(create=False)

    # Assert
    assert paths._CONFIGURED is None

    configure_aocd(data_dir=tmp_path / "explicit", create=False)

    assert tmp_path / "explicit" == paths._CONFIGURED


@pytest.mark.unit
def test_configure_without_an_argument_uses_the_record_then_the_variable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that configure without an argument uses the record then the variable."""
    # Act
    monkeypatch.setenv(VARIABLE, str(tmp_path / "from-variable"))

    # Assert
    assert configure_aocd(create=False) == tmp_path / "from-variable"

    configure_aocd(data_dir=tmp_path / "explicit", create=False)

    assert configure_aocd(create=False) == tmp_path / "explicit"


@pytest.mark.unit
def test_an_explicit_folder_after_the_variable_was_used_is_allowed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that an explicit folder after the variable was used is allowed."""
    # Act
    monkeypatch.setenv(VARIABLE, str(tmp_path / "from-variable"))

    # Assert
    assert data_dir() == tmp_path / "from-variable"

    assert configure_aocd(data_dir=tmp_path / "explicit") == tmp_path / "explicit"


# The function data_dir


@pytest.mark.unit
def test_data_dir_returns_the_explicit_record(tmp_path: Path) -> None:
    """Show that data dir returns the explicit record."""
    # Act
    configure_aocd(data_dir=tmp_path)

    # Assert
    assert data_dir() == tmp_path


@pytest.mark.unit
def test_data_dir_ignores_a_raw_aocd_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that data dir ignores a raw aocd dir."""
    # Act
    monkeypatch.setenv("AOCD_DIR", str(tmp_path))

    # Assert
    assert data_dir() == REPO_ROOT / "aoc-data"


@pytest.mark.unit
@pytest.mark.usefixtures("no_data_folder")
def test_a_raw_aocd_dir_does_not_count_as_a_choice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that a raw aocd dir does not count as a choice."""
    # Arrange
    monkeypatch.setenv("AOCD_DIR", str(tmp_path))

    # Act / Assert
    with pytest.raises(DataFolderNotFoundError):
        data_dir()


@pytest.mark.unit
def test_data_dir_follows_a_variable_set_after_import_on_every_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that data dir follows a variable set after import on every call."""
    # Arrange
    monkeypatch.setenv(VARIABLE, str(tmp_path / "one"))
    first = data_dir()

    # Act
    monkeypatch.setenv(VARIABLE, str(tmp_path / "two"))

    # Assert
    assert (first, data_dir()) == (tmp_path / "one", tmp_path / "two")
    assert tmp_path / "two" == aocd.models.AOCD_DATA_DIR


@pytest.mark.unit
def test_configure_aocd_works_before_aocd_has_been_imported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that configure aocd works before aocd has been imported."""
    # Act
    for module_name in ("aocd.models", "aocd.cookies", "aocd.runner"):
        monkeypatch.delitem(sys.modules, module_name)

    # Assert
    assert configure_aocd(data_dir=tmp_path) == tmp_path
    assert os.environ["AOCD_DIR"] == str(tmp_path)
    assert os.environ["AOCD_CONFIG_DIR"] == str(tmp_path)


# ---------------------------------------------------------------- import-time helper


@pytest.mark.unit
@pytest.mark.usefixtures("no_data_folder")
def test_the_import_time_helper_changes_nothing_when_nothing_is_chosen() -> None:
    """Show that the import time helper changes nothing when nothing is chosen."""
    # Arrange
    before = (
        os.environ.get("AOCD_DIR"),
        os.environ.get("AOCD_CONFIG_DIR"),
        aocd.models.AOCD_DATA_DIR,
    )

    # Act
    _configure_if_chosen()

    # Assert
    assert before == (
        os.environ.get("AOCD_DIR"),
        os.environ.get("AOCD_CONFIG_DIR"),
        aocd.models.AOCD_DATA_DIR,
    )
    assert paths._CONFIGURED is None


@pytest.mark.unit
def test_the_import_time_helper_ignores_a_variable_that_the_check_refuses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Show that the import time helper ignores a variable that the check refuses."""
    # Arrange
    before = (os.environ.get("AOCD_DIR"), aocd.models.AOCD_DATA_DIR)
    monkeypatch.setenv(VARIABLE, "/tmp")  # noqa: S108  # refused: not ours

    # Act
    _configure_if_chosen()

    # Assert
    assert before == (os.environ.get("AOCD_DIR"), aocd.models.AOCD_DATA_DIR)


@pytest.mark.unit
def test_the_import_time_helper_points_aocd_at_a_valid_choice_and_creates_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the import-time helper points aocd at a valid choice."""
    # Arrange
    target = tmp_path / "chosen"
    monkeypatch.setenv(VARIABLE, str(target))

    # Act
    _configure_if_chosen()

    # Assert
    assert os.environ["AOCD_DIR"] == str(target)
    assert target == aocd.models.AOCD_DATA_DIR
    assert not target.exists()
    assert paths._CONFIGURED is None


@pytest.mark.unit
def test_a_folder_chosen_by_json_markers_survives_a_json_round_trip(
    tmp_path: Path,
) -> None:
    """Show that a folder chosen by json markers survives a json round trip."""
    # Act
    (tmp_path / "config.json").write_text(json.dumps({"request_gap": 2}), "utf-8")

    # Assert
    assert resolve_data_dir(data_dir=tmp_path) == tmp_path


# ------------------------------------------------------------------- repair mode


@pytest.mark.unit
@pytest.mark.parametrize("content", [b"", b"[]", b"{broken", b"\xff\x00"])
def test_a_damaged_settings_file_is_refused_unless_the_folder_is_chosen_for_repair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: bytes
) -> None:
    """Show that a damaged settings file is refused unless repair is chosen."""
    # Arrange
    (tmp_path / "config.json").write_bytes(content)
    monkeypatch.setenv(VARIABLE, str(tmp_path))

    refusal(call=resolve_data_dir, source=VARIABLE, reason=NOT_A_DATA_FOLDER)

    # Act
    refusal(call=data_dir, source=VARIABLE, reason=NOT_A_DATA_FOLDER)

    # Assert
    assert resolve_data_dir(repairing=True) == tmp_path
    assert data_dir(repairing=True) == tmp_path


@pytest.mark.unit
def test_repair_mode_keeps_every_other_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that repair mode keeps every other check."""
    # Arrange
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    data = tmp_path / "data"
    data.mkdir()
    (data / "config.json").symlink_to(outside)  # a marker that is a symlink
    monkeypatch.setenv(VARIABLE, str(data))

    # Act / Assert
    refusal(
        call=lambda: resolve_data_dir(repairing=True),
        source=VARIABLE,
        reason=NOT_A_DATA_FOLDER,
    )

    (data / "config.json").unlink()
    (data / "notes.txt").write_text("", encoding="utf-8")  # a foreign folder
    refusal(
        call=lambda: resolve_data_dir(repairing=True),
        source=VARIABLE,
        reason=NOT_A_DATA_FOLDER,
    )


@pytest.mark.unit
def test_the_default_choice_is_not_repair_mode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Show that the default choice is not repair mode."""
    # Arrange
    (tmp_path / "config.json").write_bytes(b"[]")
    monkeypatch.setenv(VARIABLE, str(tmp_path))

    # Act / Assert
    refusal(
        call=lambda: resolve_data_dir(data_dir=None, repairing=False),
        source=VARIABLE,
        reason=NOT_A_DATA_FOLDER,
    )


@pytest.mark.unit
def test_the_rejection_of_a_foreign_folder_points_to_the_repair() -> None:
    """Show that the rejection of a foreign folder points to the repair."""
    # Act
    (_reason, fix) = REJECTION_REASONS[6]

    # Assert
    assert "If config.json is damaged, run repair_settings." in fix
