"""Copy a published version's registry files for a GitHub Release, and check it.

Run from the project root, by hand, after the manual ``publish`` job and the install
check of a version (never from CI)::

    uv run python -m tools.release_files prepare --version X.Y.Z --index URL
        [--repo DIR] [--out DIR] [--remote NAME]
    uv run python -m tools.release_files verify --version X.Y.Z
        [--repo DIR] [--out DIR] [--github-api URL]

``prepare`` reads the registry's simple index (``URL`` is the index the README's
registry route names), picks exactly one wheel and one source distribution of the
version, downloads them to ``DIR`` (default ``local/release-files/X.Y.Z``), checks each
sha256 against the index and the version inside the wheel, requires the tag
``vX.Y.Z`` on ``origin``, writes the change-log entry of the version as ``notes.md`` and
prints the upload command. It uploads, tags and pushes nothing: the printed
``gh release create … --verify-tag`` is run by hand after the owner approves it.

``verify`` reads GitHub's public answer for the release of the tag and checks that it
holds exactly the two files, with the same names and sha256 as the local copies.

Both read anonymously: no token is read, sent or printed. The GitHub owner and
repository come from the ``Repository`` address of ``pyproject.toml``. The script uses
the standard library only. The contract is
``specs/012-rename-project/contracts/github-release.md``.

Exit status: 0 on success, 1 on a refusal or a mismatch (one line names each problem),
2 on a bad argument.
"""

# Standard libraries
import argparse
import email
import hashlib
import json
import re
import shlex
import subprocess
import sys
import tomllib
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path

# Third-party packages
# None

# Local application
# None

TIMEOUT = 30.0
GITHUB_HOST = "github.com"
GITHUB_API = "https://api.github.com"
USER_AGENT = "release-files (advent-of-code-framework repository tool)"
VERSION_TEXT = re.compile(r"\d+\.\d+\.\d+")
NEXT_ENTRY = re.compile(r"^## \[", re.MULTILINE)
PREFIX = "release_files: "


class ReleaseFilesError(Exception):
    """A problem that stops the tool (exit status 1); the text names it."""


@dataclass(frozen=True)
class Link:
    """One file of the simple index: its name, absolute address and sha256."""

    name: str
    url: str
    sha256: str


class _AnchorParser(HTMLParser):
    """Collect the ``href`` and the text of every anchor of a page."""

    # Initialization
    def __init__(self) -> None:
        super().__init__()
        self.anchors: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    # Public methods
    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href:
            self.anchors.append((self._href, "".join(self._text).strip()))
        if tag == "a":
            self._href = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []


def file_stem(*, name: str) -> str:
    """Return the distribution name as file names spell it (``a_b_c``)."""
    return re.sub(r"[-_.]+", "_", name).lower()


def page_name(*, name: str) -> str:
    """Return the distribution name as the simple index spells it (``a-b-c``)."""
    return re.sub(r"[-_.]+", "-", name).lower()


def parse_index(*, html: str, page_url: str) -> list[Link]:
    """Return the links of a simple index page, addresses made absolute."""
    parser = _AnchorParser()
    parser.feed(html)
    links = []
    for href, text in parser.anchors:
        address, _, fragment = href.partition("#")
        digest = (
            fragment.removeprefix("sha256=") if fragment.startswith("sha256=") else ""
        )
        links.append(
            Link(name=text, url=urllib.parse.urljoin(page_url, address), sha256=digest)
        )
    return links


def select_files(
    *, links: Sequence[Link], name: str, version: str
) -> tuple[Link, Link]:
    """Return the one wheel and the one source distribution of ``version``.

    Raises:
        ReleaseFilesError: If the index does not list exactly one wheel and one source
            distribution of ``version``, or one of them has no sha256.
    """
    stem = f"{file_stem(name=name)}-{version}"
    wheels = [
        k for k in links if k.name.startswith(f"{stem}-") and k.name.endswith(".whl")
    ]
    sdists = [k for k in links if k.name == f"{stem}.tar.gz"]
    if len(wheels) != 1:
        message = f"found {len(wheels)} wheels of {version} on the index, not 1"
        raise ReleaseFilesError(message)
    if len(sdists) != 1:
        message = f"found {len(sdists)} source distributions of {version}, not 1"
        raise ReleaseFilesError(message)
    for link in (wheels[0], sdists[0]):
        if not link.sha256:
            message = f"{link.name}: no sha256 on the index"
            raise ReleaseFilesError(message)
    return wheels[0], sdists[0]


def wheel_version(*, data: bytes) -> str:
    """Return the version that the wheel's ``METADATA`` names.

    Raises:
        ReleaseFilesError: If the data is not a zip archive or has no single
            ``METADATA`` file.
    """
    try:
        with zipfile.ZipFile(BytesIO(data)) as archive:
            names = [n for n in archive.namelist() if n.endswith(".dist-info/METADATA")]
            if len(names) != 1:
                message = "the wheel has no single METADATA file"
                raise ReleaseFilesError(message)
            metadata = email.message_from_bytes(archive.read(names[0]))
    except zipfile.BadZipFile as error:
        message = "the wheel is not a zip archive"
        raise ReleaseFilesError(message) from error
    return str(metadata["Version"])


def changelog_entry(*, text: str, version: str) -> str:
    """Return the body of the ``## [version]`` entry of the change log.

    Raises:
        ReleaseFilesError: If the change log has no entry for ``version``.
    """
    heading = re.compile(
        rf"^## \[{re.escape(version)}\] - \d{{4}}-\d{{2}}-\d{{2}}\n", re.MULTILINE
    )
    match = heading.search(text)
    if match is None:
        message = f"CHANGELOG.md has no entry [{version}]"
        raise ReleaseFilesError(message)
    rest = text[match.end() :]
    following = NEXT_ENTRY.search(rest)
    body = rest if following is None else rest[: following.start()]
    return body.strip("\n") + "\n"


def repository_slug(*, url: str) -> str:
    """Return ``owner/name`` of a GitHub repository address.

    Raises:
        ReleaseFilesError: If the address is not an https GitHub repository address.
    """
    parsed = urllib.parse.urlparse(url)
    parts = parsed.path.strip("/").removesuffix(".git").split("/")
    if parsed.scheme != "https" or parsed.netloc != GITHUB_HOST or len(parts) != 2:  # noqa: PLR2004  # owner and name
        message = f"{url!r} is not a GitHub repository address"
        raise ReleaseFilesError(message)
    return "/".join(parts)


def upload_command(
    *, version: str, slug: str, notes: str, files: Sequence[str]
) -> list[str]:
    """Return the upload command: an existing tag only, nothing replaced."""
    tag = f"v{version}"
    return [
        "gh",
        "release",
        "create",
        tag,
        "--repo",
        slug,
        "--verify-tag",
        "--title",
        tag,
        "--notes-file",
        notes,
        *files,
    ]


def release_problems(
    *,
    release: Mapping[str, object],
    local: Mapping[str, str],
    fetch: Callable[[str], bytes],
) -> list[str]:
    """Return one line per difference between the release and the local files."""
    raw = release.get("assets")
    assets = [a for a in raw if isinstance(a, dict)] if isinstance(raw, list) else []
    remote = {str(a.get("name")): str(a.get("browser_download_url")) for a in assets}
    problems = []
    for name, digest in local.items():
        if name not in remote:
            problems.append(f"{name}: missing on the release")
        elif hashlib.sha256(fetch(remote[name])).hexdigest() != digest:
            problems.append(f"{name}: sha256 differs from the registry file")
    problems += [f"{name}: not a release file" for name in remote if name not in local]
    return problems


def fetch(url: str) -> bytes:
    """Return the body of an anonymous GET of ``url`` (http or https only).

    Raises:
        ReleaseFilesError: If the address is not http or https, or the request fails
            or times out.
    """
    parsed = urllib.parse.urlparse(url)
    shown = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
    if parsed.scheme not in {"http", "https"}:
        message = f"cannot read {shown}: not an http address"
        raise ReleaseFilesError(message)
    request = urllib.request.Request(  # noqa: S310  # scheme checked above
        url, headers={"User-Agent": USER_AGENT}, method="GET"
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:  # noqa: S310  # scheme checked above
            return response.read()
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        message = f"cannot read {shown} ({type(error).__name__})"
        raise ReleaseFilesError(message) from error


def read_project(*, repo: Path) -> tuple[str, str]:
    """Return the distribution name and the GitHub ``owner/name`` of the project."""
    project = tomllib.loads((repo / "pyproject.toml").read_text(encoding="utf-8"))[
        "project"
    ]
    url = str(project.get("urls", {}).get("Repository", ""))
    return str(project["name"]), repository_slug(url=url)


def tag_on_remote(*, repo: Path, remote: str, tag: str) -> bool:
    """Tell whether ``remote`` lists the tag (read-only ``git ls-remote``).

    A remote that does not answer within ``TIMEOUT`` seconds counts as not listing it.
    """
    try:
        done = subprocess.run(  # noqa: S603  # fixed command, no shell
            [  # noqa: S607  # git is found on PATH, as everywhere
                "git",
                "-C",
                str(repo),
                "ls-remote",
                "--tags",
                remote,
                f"refs/tags/{tag}",
            ],
            capture_output=True,
            text=True,
            check=False,
            timeout=TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        return False
    return done.returncode == 0 and bool(done.stdout.strip())


def out_dir(*, arguments: argparse.Namespace) -> Path:
    """Return the folder of the version's files."""
    if arguments.out is not None:
        return Path(arguments.out)
    return Path(arguments.repo) / "local" / "release-files" / arguments.version


def prepare(*, arguments: argparse.Namespace) -> int:
    """Download and check the two files, write the notes, print the command.

    Raises:
        ReleaseFilesError: If the index, a download, the tag, a sha256, the wheel's
            version or
            the change log does not match what a release needs.
    """
    repo = Path(arguments.repo)
    version = arguments.version
    name, slug = read_project(repo=repo)
    page_url = f"{arguments.index.rstrip('/')}/{page_name(name=name)}/"
    links = parse_index(html=fetch(page_url).decode("utf-8"), page_url=page_url)
    wheel, sdist = select_files(links=links, name=name, version=version)
    if not tag_on_remote(repo=repo, remote=arguments.remote, tag=f"v{version}"):
        message = f"the tag v{version} is not on {arguments.remote}"
        raise ReleaseFilesError(message)
    files = {}
    for link in (wheel, sdist):
        data = fetch(link.url)
        if hashlib.sha256(data).hexdigest() != link.sha256:
            message = f"{link.name}: sha256 differs from the index"
            raise ReleaseFilesError(message)
        files[link.name] = data
    found = wheel_version(data=files[wheel.name])
    if found != version:
        message = f"the wheel names version {found}, not {version}"
        raise ReleaseFilesError(message)
    notes = changelog_entry(
        text=(repo / "CHANGELOG.md").read_text(encoding="utf-8"), version=version
    )
    folder = out_dir(arguments=arguments)
    folder.mkdir(parents=True, exist_ok=True)
    for file_name, data in files.items():
        (folder / file_name).write_bytes(data)
    (folder / "notes.md").write_text(notes, encoding="utf-8")
    command = upload_command(
        version=version,
        slug=slug,
        notes=str(folder / "notes.md"),
        files=[str(folder / n) for n in files],
    )
    sys.stdout.write(
        f"{PREFIX}{wheel.name} and {sdist.name} match the index; notes written\n"
        f"{PREFIX}upload after approval with:\n{shlex.join(command)}\n"
    )
    return 0


def local_files(*, folder: Path, name: str, version: str) -> dict[str, str]:
    """Return ``{file name: sha256}`` of the wheel and sdist that ``prepare`` left.

    Raises:
        ReleaseFilesError: If the folder does not hold exactly one wheel and one sdist.
    """
    stem = f"{file_stem(name=name)}-{version}"
    wheels = sorted(folder.glob(f"{stem}-*.whl"))
    sdists = sorted(folder.glob(f"{stem}.tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1:
        message = f"no files of prepare in {folder}; run prepare first"
        raise ReleaseFilesError(message)
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (*wheels, *sdists)
    }


def verify(*, arguments: argparse.Namespace) -> int:
    """Compare the GitHub Release of the tag with the local files.

    Raises:
        ReleaseFilesError: If the local files are missing, the request fails, or
            GitHub's answer
            is not JSON or not a release.
    """
    repo = Path(arguments.repo)
    version = arguments.version
    name, slug = read_project(repo=repo)
    local = local_files(folder=out_dir(arguments=arguments), name=name, version=version)
    answer = fetch(
        f"{arguments.github_api.rstrip('/')}/repos/{slug}/releases/tags/v{version}"
    )
    try:
        release = json.loads(answer)
    except json.JSONDecodeError as error:
        message = "GitHub's answer is not JSON"
        raise ReleaseFilesError(message) from error
    if not isinstance(release, dict):
        message = "GitHub's answer is not a release"
        raise ReleaseFilesError(message)
    problems = release_problems(release=release, local=local, fetch=fetch)
    if problems:
        sys.stderr.write("".join(f"{PREFIX}{p}\n" for p in problems))
        return 1
    sys.stdout.write(f"{PREFIX}v{version} on {slug} holds the two registry files\n")
    return 0


def version_argument(text: str) -> str:
    """Accept only a version of the form ``X.Y.Z``.

    Raises:
        argparse.ArgumentTypeError: If ``text`` is not a version of the form ``X.Y.Z``.
    """
    if not VERSION_TEXT.fullmatch(text):
        message = f"{text!r} is not a version X.Y.Z"
        raise argparse.ArgumentTypeError(message)
    return text


def parse_arguments(*, argv: Sequence[str] | None) -> argparse.Namespace:
    """Parse the command line (exit status 2 on a bad argument)."""
    parser = argparse.ArgumentParser(
        prog="release_files", description=__doc__.splitlines()[0]
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("prepare", "verify"):
        sub = commands.add_parser(command)
        sub.add_argument("--version", required=True, type=version_argument)
        sub.add_argument("--repo", default=".")
        sub.add_argument("--out", default=None)
        if command == "prepare":
            sub.add_argument("--index", required=True)
            sub.add_argument("--remote", default="origin")
        else:
            sub.add_argument("--github-api", default=GITHUB_API)
    return parser.parse_args(argv)


def main(*, argv: Sequence[str] | None = None) -> int:
    """Run ``prepare`` or ``verify``; return the exit status (0, 1 or 2)."""
    try:
        arguments = parse_arguments(argv=argv)
    except SystemExit as error:
        return error.code if isinstance(error.code, int) else 2
    try:
        if arguments.command == "prepare":
            return prepare(arguments=arguments)
        return verify(arguments=arguments)
    except ReleaseFilesError as error:
        suffix = "; nothing to upload" if arguments.command == "prepare" else ""
        sys.stderr.write(f"{PREFIX}{error}{suffix}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main(argv=None))
