"""Unit tests for the strict HTML well-formedness check used on cached pages."""

# Standard libraries
from collections.abc import Callable

# Third-party packages
import pytest

# Local application
# None

GOOD = (
    "<!DOCTYPE html><html lang='en-us'><head><meta charset='utf-8'/>"
    "<title>Day 1 - Advent of Code 2024</title></head>"
    "<body><main><article class='day-desc'><p>One<br/>two</p>"
    "<pre><code>1 2</code></pre></article></main></body></html>"
)


@pytest.mark.unit
def test_a_well_formed_document_passes(
    assert_valid_html: Callable[[str], None],
) -> None:
    """Show that a well formed document passes."""
    # Act / Assert
    assert_valid_html(GOOD)


@pytest.mark.unit
@pytest.mark.parametrize(
    "bad",
    [
        GOOD.replace("<!DOCTYPE html>", ""),
        GOOD.replace("</p>", ""),
        GOOD.replace("</main>", "</main></div>"),
        GOOD.replace("<pre><code>1 2</code></pre>", "<b><i>1 2</b></i>"),
        GOOD.replace("</body>", "</body><body></body>"),
        GOOD.replace("<title>Day 1 - Advent of Code 2024</title>", ""),
        GOOD.replace("<head>", "").replace("</head>", ""),
        GOOD.replace("<html lang='en-us'>", "").replace("</html>", ""),
        GOOD + "<p>after the document</p>",
        GOOD.replace("</article>", ""),
        GOOD.replace("</body></html>", ""),
    ],
    ids=[
        "no doctype",
        "unclosed paragraph",
        "stray closing tag",
        "misnested",
        "two bodies",
        "no title",
        "no head",
        "no html element",
        "content after the document",
        "unclosed article",
        "document never closed",
    ],
)
def test_a_malformed_document_is_rejected(
    assert_valid_html: Callable[[str], None], bad: str
) -> None:
    """Show that a malformed document is rejected."""
    # Act / Assert
    with pytest.raises(AssertionError):
        assert_valid_html(bad)


@pytest.mark.unit
def test_void_elements_need_no_closing_tag(
    assert_valid_html: Callable[[str], None],
) -> None:
    """Show that void elements need no closing tag."""
    # Act / Assert
    assert_valid_html(
        GOOD.replace("<br/>", "<br>").replace(
            "<meta charset='utf-8'/>", "<meta charset='utf-8'>"
        )
    )
