"""Method names that the call-site guard skips for rule C3 (FR-003).

Each entry is a method name that the framework defines and that the standard library,
aocd or the test tools also define, so that a name match alone is a false alarm.
The list is derived by running the guard on the real tree and keeping only names that
cause false hits on calls that are not framework calls. An excluded name also exempts
a framework method of the same name (an accepted limitation); rules C1 and C2 and
review cover it. This is a plain module: ``tests/repository/conftest.py`` loads it by
path.
"""

EXCLUDED_NAMES: tuple[tuple[str, str], ...] = (
    ("parse", "pytest-bdd's parsers.parse(text); the framework's parse takes owner="),
    ("get", "dict.get, mapping lookups and the driver protocol's get(url)"),
    ("write_text", "pathlib.Path.write_text(data); PrivatePath keeps its signature"),
    ("write", "file-like write(text) and stream writes; JsonStore.write(data)"),
    ("register", "the fake site's register(path, ...) in the tests; keyword-only here"),
    ("replace", "str.replace and pathlib.Path.replace, called positionally"),
    ("add", "set.add and similar; the framework's add takes keywords only"),
    ("get_cookie", "the driver protocol mirrors Selenium's get_cookie(name)"),
    ("filter", "logging.Filter.filter(record) is called with the record"),
    (
        "read",
        "file.read(size) and zipfile read(name); JsonStore.read(self) is the base call",
    ),
    (
        "_get_prose",
        "overrides aocd's method, which aocd and its tests call positionally",
    ),
    (
        "find_all",
        "mirrors BeautifulSoup's Tag.find_all(name) (the ArticleLike protocol)",
    ),
    ("refresh", "the IdentifiedHeaders refresh callback is called with the headers"),
    ("_request_puzzle_page", "overrides aocd's method, called as aocd calls it"),
)
