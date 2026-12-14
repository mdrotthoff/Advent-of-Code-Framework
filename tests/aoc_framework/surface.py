"""Introspection of the public surface of ``aoc_framework`` (feature 006, FR-002).

The public surface of a package (``users``, ``site``, ``cache``) is what its ``__all__``
exports: functions, the constructors of classes, and the public methods of those
classes. The pin tests compare the ordered parameter names of every entry with a
table; the recipe tests call every entry once by keyword and once positionally; the
docstring check compares the Args (or Attributes) section with the signature order.

This is a plain module: ``tests/aoc_framework/conftest.py`` loads it by path (tests run
with ``--import-mode=importlib``, so siblings cannot be imported). Signatures are read
in the default format: every annotation of the public API resolves at run time
(feature 006, FR-006), so a regression shows.
"""

# Standard libraries
import dataclasses
import enum
import importlib
import inspect
import re
import shutil
import textwrap
import typing
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

# Third-party packages
# None

# Local application
# None

SELF_NAMES = ("self", "cls")


@dataclass(frozen=True)
class Entry:
    """One callable of the public surface."""

    key: str  # ``module.qualname`` of the function, method or class
    kind: str  # ``function``, ``constructor`` or ``method``
    target: Callable[..., object]  # what is called (a class for a constructor)
    parameters: tuple[str, ...]  # ordered names without ``self`` or ``cls``
    owner: type | None  # the class of a constructor or a method


def signature_of(*, target: Callable[..., object]) -> inspect.Signature:
    """Return the signature of ``target`` (annotations are resolved at run time)."""
    return inspect.signature(target)


def parameter_names(*, target: Callable[..., object]) -> tuple[str, ...] | None:
    """Return the ordered names of the named parameters, or ``None`` if unreadable."""
    try:
        signature = signature_of(target=target)
    except (ValueError, TypeError):
        return None
    return tuple(
        parameter.name
        for parameter in signature.parameters.values()
        if parameter.name not in SELF_NAMES
        and parameter.kind
        in {
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY,
            inspect.Parameter.POSITIONAL_ONLY,
        }
    )


def _methods(*, owner: type) -> list[Entry]:
    """Return the public methods that ``owner`` defines itself."""
    found: list[Entry] = []
    for name, raw in vars(owner).items():
        if name.startswith("_"):
            continue
        function = raw.__func__ if isinstance(raw, classmethod | staticmethod) else raw
        if not inspect.isfunction(function):
            continue
        bound = getattr(owner, name)  # a classmethod comes back bound to the class
        names = parameter_names(
            target=bound if not inspect.isfunction(bound) else function
        )
        if names is None:
            continue
        found.append(
            Entry(
                key=f"{function.__module__}.{function.__qualname__}",
                kind="method",
                target=bound,
                parameters=names,
                owner=owner,
            )
        )
    return found


def public_entries(*, package: str) -> list[Entry]:
    """Return every function, constructor and public method that ``package`` exports."""
    module = importlib.import_module(f"aoc_framework.{package}")
    found: list[Entry] = []
    for name in module.__all__:
        item = getattr(module, name)
        if inspect.isfunction(item):
            names = parameter_names(target=item)
            if names is not None:
                found.append(
                    Entry(
                        key=f"{item.__module__}.{item.__qualname__}",
                        kind="function",
                        target=item,
                        parameters=names,
                        owner=None,
                    )
                )
        elif inspect.isclass(item) and not issubclass(item, enum.Enum):
            names = parameter_names(target=item)
            if names is not None:
                found.append(
                    Entry(
                        key=f"{item.__module__}.{item.__qualname__}",
                        kind="constructor",
                        target=item,
                        parameters=names,
                        owner=item,
                    )
                )
            found += [entry for entry in _methods(owner=item) if entry.owner is item]
    return sorted(found, key=lambda entry: entry.key)


def compare_tables(
    *, expected: Mapping[str, tuple[str, ...]], entries: list[Entry]
) -> list[str]:
    """Return one message per difference between a pin table and the real surface."""
    actual = {entry.key: entry.parameters for entry in entries}
    problems = [
        f"{key}: no entry in the table (a new public name needs one)"
        for key in sorted(set(actual) - set(expected))
    ]
    problems += [
        f"{key}: stale table entry, there is no such public callable"
        for key in sorted(set(expected) - set(actual))
    ]
    problems += [
        f"{key}: expected {list(expected[key])}, found {list(actual[key])}"
        for key in sorted(set(actual) & set(expected))
        if tuple(expected[key]) != actual[key]
    ]
    return problems


def section_names(*, doc: str, section: str) -> list[str]:
    """Return the names listed in the Google-style ``section`` of ``doc``."""
    lines = textwrap.dedent(doc).splitlines()
    names: list[str] = []
    inside = False
    indent: int | None = None
    for line in lines:
        if line.strip() == f"{section}:" and not line.startswith(" "):
            inside = True
            continue
        if not inside or not line.strip():
            continue
        if not line.startswith(" "):
            break  # the next section
        width = len(line) - len(line.lstrip())
        indent = width if indent is None else indent
        if width != indent:
            continue
        match = re.match(r"\s*([A-Za-z_][\w, ]*?)(?: \([^)]*\))?:(?:\s|$)", line)
        if match:
            names += [part.strip() for part in match.group(1).split(",")]
    return names


def _defining_init(*, cls: type) -> Callable[..., object] | None:
    """Return the ``__init__`` that is written in source (not generated), if any."""
    for klass in cls.__mro__:
        init = vars(klass).get("__init__")
        if inspect.isfunction(init) and not init.__code__.co_filename.startswith("<"):
            return init
    return None


def order_problem(*, entry: Entry) -> str | None:
    """Tell where the documented parameter order differs from the signature."""
    if not entry.parameters:
        return None
    if entry.kind == "constructor":
        assert entry.owner is not None
        init = _defining_init(cls=entry.owner)
        if init is not None:
            doc, section = inspect.getdoc(init) or "", "Args"
        else:
            doc, section = inspect.getdoc(entry.owner) or "", "Attributes"
    else:
        doc, section = inspect.getdoc(entry.target) or "", "Args"
    documented = section_names(doc=doc, section=section)
    if documented == list(entry.parameters):
        return None
    return (
        f"{entry.key}: the {section} section lists {documented}, "
        f"the signature has {list(entry.parameters)}"
    )


def positional_call(
    *, target: Callable[..., object], kwargs: Mapping[str, object]
) -> object:
    """Call ``target`` with the arguments of ``kwargs`` passed by position."""
    bound = signature_of(target=target).bind(**kwargs)
    bound.apply_defaults()
    build = target  # an alias: positional use is deliberate here
    return build(*bound.args, **bound.kwargs)


def is_generated_init(*, cls: type) -> bool:
    """Tell whether ``cls`` has a generated ``__init__`` (a dataclass field list)."""
    return dataclasses.is_dataclass(cls) and _defining_init(cls=cls) is None


def normalise(*, value: object) -> object:
    """Reduce a result to something two runs can be compared by.

    An exception becomes its type name and message, a callable its qualified name; a
    value with its own equality (numbers, strings, dataclasses, paths) stays as it is.
    """
    if isinstance(value, BaseException):
        return ("error", type(value).__name__, str(value))
    if callable(value) and not dataclasses.is_dataclass(value):
        return ("callable", getattr(value, "__qualname__", type(value).__name__))
    return value


def clear_folder(*, folder: Path) -> None:
    """Remove everything inside ``folder`` and keep the folder itself."""
    for child in folder.iterdir():
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
        else:
            child.unlink()


def caller(*, style: str) -> Callable[..., object]:
    """Return ``call(target, **kwargs)`` that calls ``target`` in the given ``style``.

    ``keyword`` passes the arguments by name; ``positional`` passes them by position in
    signature order (through an alias, the documented deliberate form).
    """

    def call(target: Callable[..., object], **kwargs: object) -> object:
        if style == "keyword":
            return target(**kwargs)
        return positional_call(target=target, kwargs=kwargs)

    return call


def annotation_problem(*, entry: Entry) -> str | None:
    """Tell which annotation of ``entry`` cannot be resolved at run time, if any.

    Both ``inspect.signature`` and ``typing.get_type_hints`` are called with the
    default format (a name that is only imported for type checking raises
    ``NameError``). A constructor is checked through the ``__init__`` written in source,
    or through the class when its fields are generated (a data class).
    """
    target = entry.target
    if entry.kind == "constructor":
        assert entry.owner is not None
        target = _defining_init(cls=entry.owner) or entry.owner
    target = getattr(target, "__func__", target)
    try:
        inspect.signature(entry.target)
        typing.get_type_hints(target)
    except Exception as error:  # noqa: BLE001  # any failure is the finding
        return f"{entry.key}: {type(error).__name__}: {error}"
    return None
