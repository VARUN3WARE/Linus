"""Pure Markdown helpers for README checks: headings, sections, intro, links."""

import pytest

from linus.mdscan import fenced_blocks, has_h1, headings, intro_paragraph, relative_links, resolve, sections

README = """\
[![CI](https://x/badge.svg)](https://x) [![PyPI](https://x/pypi.svg)](https://pypi.org/x)

# Linus

Linus closes out open-source bounties at month end
and pays only for work it can prove.

## Installation

```bash
uv sync
```

## Usage

Run `linus close` once a month.
"""


# -- headings and the intro ------------------------------------------------------

def test_atx_h1_and_intro_paragraph_are_found_past_the_badges():
    assert headings(README) == [(1, "Linus", 3), (2, "Installation", 8), (2, "Usage", 14)]
    assert has_h1(README)
    assert intro_paragraph(README) == (
        "Linus closes out open-source bounties at month end and pays only for work it can prove.")


@pytest.mark.parametrize("text", [
    "[![CI](https://x/badge.svg)](https://x)\n",
    "[![CI](https://x/badge.svg)](https://x) | [docs](https://x/docs) · [blog](https://x/blog)\n\nTiny.\n",
    "![logo](logo.png)\n\n- a list item is not an intro paragraph even when it runs long\n",
])
def test_badge_link_and_list_lines_are_not_an_intro(text):
    assert intro_paragraph(text) is None


def test_badge_line_glued_to_prose_is_dropped_from_the_intro():
    text = "[![CI](https://x/badge.svg)](https://x)\nA small tool that does one useful thing for maintainers.\n"
    assert intro_paragraph(text) == "A small tool that does one useful thing for maintainers."


def test_intro_under_eight_words_is_none_and_prose_after_h2_does_not_count():
    text = "# Foo\n\nA tiny tool.\n\n## Usage\n\nThis paragraph is long enough but sits under the first section.\n"
    assert intro_paragraph(text) is None


def test_intro_skips_html_blocks_and_reads_blockquotes():
    text = ('<p align="center">\n  Centered tagline that is long enough to count as words\n</p>\n\n'
            "> Linus is a month-end close for open-source bounty programs.\n")
    assert intro_paragraph(text) == "Linus is a month-end close for open-source bounty programs."


@pytest.mark.parametrize("text, title", [
    ("Linus\n=====\n\nSome text.\n", "Linus"),
    ('<h1 align="center">Name</h1>\n', "Name"),
    ('<h1 align="center">\n  <img src="logo.png" width="80"><br>\n  Name\n</h1>\n', "Name"),
    ('<h1><img src="logo.png" alt="Name"></h1>\n', "Name"),
    ("# Name #\n", "Name"),
])
def test_setext_html_and_closed_atx_headings_are_h1(text, title):
    assert has_h1(text)
    assert headings(text)[0][:2] == (1, title)


def test_rules_front_matter_and_code_are_not_headings():
    text = "---\ntitle: x\n---\n\nIntro.\n\n---\n\n```md\n# Fake\nAlso fake\n===\n```\n\n## Real\n"
    assert headings(text) == [(2, "Real", 15)]
    assert not has_h1(text)
    assert headings("Text\n---\n") == [(2, "Text", 1)]


# -- sections and fenced blocks --------------------------------------------------

def test_installation_section_has_a_fenced_block_and_usage_has_none():
    found = sections(README)
    assert fenced_blocks(found["installation"]) == [("bash", "uv sync", 1)]
    assert fenced_blocks(found["usage"]) == []
    assert found["usage"] == "Run `linus close` once a month."


def test_sections_include_subsections_and_keep_the_first_of_a_repeated_title():
    text = "## A\nx\n### B\ny\n## C\nz\n## a\nlater\n"
    found = sections(text)
    assert found["a"] == "x\n### B\ny"
    assert found["b"] == "y"
    assert found["c"] == "z"


def test_fenced_blocks_report_lang_body_and_line():
    text = "# T\n\n```Python title=x.py\nprint(1)\n```\n\n~~~\nplain\n~~~\n\n````md\n```\nnested\n```\n````\n"
    assert fenced_blocks(text) == [("python", "print(1)", 3), ("", "plain", 7), ("md", "```\nnested\n```", 11)]


# -- relative links ----------------------------------------------------------------

LINKS = """\
See [the guide](./docs/x.md#a) and ![logo](img/logo.png "Logo").
<img src="assets/a.png" width="80"> [all docs](docs/)
[site](https://example.com) [top](#x) [mail](mailto:a@b.c) [cdn](//cdn.example.com/x.js)
[![CI](https://x/badge.svg)](https://x) and again [the guide](docs/x.md)
Inline `[not a link](code.md)` is code.

```md
[also not](fenced.md)
```

[x](a.png "title")
[ref]: ./ref/target.md?raw=1
[^1]: A footnote, not a link.
[gone](missing.md)
"""

PATHS = {"docs/x.md", "img/logo.png", "assets/a.png", "a.png", "my file.md"}


def test_relative_links_in_order_without_urls_anchors_or_code():
    assert relative_links(LINKS) == [
        "docs/x.md", "img/logo.png", "assets/a.png", "docs/", "a.png", "ref/target.md", "missing.md"]


@pytest.mark.parametrize("base, link, ok", [
    ("", "docs/x.md", True),
    ("", "img/logo.png", True),
    ("", "assets/a.png", True),
    ("", "docs/", True),
    ("", "docs", True),
    ("pkg", "../docs/x.md", True),
    ("pkg", "/docs/x.md", True),
    ("", "my%20file.md", True),
    ("", "missing.md", False),
    ("", "doc", False),
    ("pkg", "docs/x.md", False),
    ("pkg", "../../docs/x.md", False),
])
def test_resolve_against_repo_paths(base, link, ok):
    assert resolve(base, link, PATHS) is ok


def test_every_link_in_the_sample_resolves_except_the_broken_one():
    broken = [link for link in relative_links(LINKS) if not resolve("", link, PATHS)]
    assert broken == ["ref/target.md", "missing.md"]
