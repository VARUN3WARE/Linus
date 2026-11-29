"""Pure Markdown helpers for README checks: headings, sections, fenced code, the
intro paragraph, and relative links and whether they name files the repo has.

No I/O, stdlib only. Not a CommonMark parser: it covers what real READMEs use
(ATX, setext and HTML headings, fences, badges, front matter) and, when unsure,
ignores a line rather than guess."""

import html
import posixpath
import re
from collections.abc import Iterable
from urllib.parse import unquote

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
ATX = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$")
H2 = re.compile(r"^ {0,3}##(?:[ \t]|$)")
SETEXT = re.compile(r"^ {0,3}(=+|-+)[ \t]*$")
HTML_OPEN = re.compile(r"<h([1-6])\b[^>]*>", re.I)
NOT_SETEXT_TEXT = re.compile(r"^(?:\s*[<>|]| {4}|\s*(?:[-*+]|\d+[.)])(?:\s|$))")  # html, quote, table, code, list
LIST_ITEM = re.compile(r"^(?:[-*+]|\d+[.)])(?:\s|$)")
QUOTE = re.compile(r"^\s*(?:>\s?)+")
TAG = re.compile(r"<[^>]+>")
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
LINK = re.compile(r"\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])")
ALERT = re.compile(r"\[!\w+\]")  # GitHub's > [!NOTE] markers
BACKTICKS = re.compile(r"`+")


def strip_code_spans(line: str) -> str:
    """The line without inline code spans, in linear time (a regex with a lazy body and
    a backreference was cubic on a line of backticks)."""
    from bisect import bisect_right

    out, i = [], 0
    runs = [(m.start(), m.end()) for m in BACKTICKS.finditer(line)]
    by_width: dict[int, list[int]] = {}
    for index, (a, b) in enumerate(runs):
        by_width.setdefault(b - a, []).append(index)
    k = 0
    while k < len(runs):
        start, end = runs[k]
        same = by_width[end - start]
        nxt = bisect_right(same, k)
        close = same[nxt] if nxt < len(same) else None
        if close is None:
            k += 1
            continue
        out.append(line[i:start])
        i = runs[close][1]
        k = close + 1
    out.append(line[i:])
    return "".join(out)
INLINE_TARGET = re.compile(r"\]\(\s*(<[^>]*>|[^)\s]+)")  # every `](target`, so nested badges yield both
REF_DEF = re.compile(r"^ {0,3}\[(?!\^)[^\]]+\]:\s*(<[^>]*>|\S+)")  # (?!\^): footnotes aren't links
HTML_TARGET = re.compile(r"""<(?:img|a)\b[^>]*?\s(?:src|href)\s*=\s*["']([^"']*)["']""", re.I)
SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*:", re.I)
HTML_HEADING_SPAN = 12  # lines an HTML heading may wrap across (logo, <br>, name)


def _fences(lines: list[str]) -> list[tuple[int, int, str]]:
    """(opening index, closing index, info) per fenced block; an unclosed one runs to the end."""
    found, i = [], 0
    while i < len(lines):
        m = FENCE.match(lines[i])
        if not m or (m.group(1)[0] == "`" and "`" in m.group(2)):  # ```x``` is inline code
            i += 1
            continue
        fence, j = m.group(1), i + 1
        while j < len(lines):
            c = FENCE.match(lines[j])
            if c and c.group(1)[0] == fence[0] and len(c.group(1)) >= len(fence) and not c.group(2).strip():
                break
            j += 1
        found.append((i, j, m.group(2).strip()))
        i = j + 1
    return found


def _skipped(lines: list[str]) -> list[bool]:
    """Per line: True for front matter and fenced code (fence lines included)."""
    skip = [False] * len(lines)
    if lines and lines[0].rstrip() in ("---", "+++"):
        close = {lines[0].rstrip(), "..."}
        end = next((k for k in range(1, len(lines)) if lines[k].rstrip() in close), 0)
        skip[: end + 1] = [bool(end)] * (end + 1)  # unclosed (end 0), it's just a rule
    for i, j, _ in _fences(lines):
        skip[i : j + 1] = [True] * len(skip[i : j + 1])
    return skip


def _plain(title: str) -> str:
    """Heading text without tags or entities; an image-only heading falls back to its alt text."""
    text = " ".join(html.unescape(TAG.sub(" ", title)).split())
    if not text and (alt := re.search(r"""\balt\s*=\s*["']([^"']*)""", title, re.I)):
        text = alt.group(1).strip()
    return text


def _heads(lines: list[str], skip: list[bool]) -> list[tuple[int, str, int, int]]:
    """(level, title, line index, index where its body starts) per heading."""
    found, i, n = [], 0, len(lines)
    while i < n:
        line, head = lines[i], None  # head: (level, raw title, index after the heading)
        html_open = HTML_OPEN.search(line) if line.lstrip().startswith("<") else None
        under = SETEXT.match(lines[i + 1]) if i + 1 < n and not skip[i + 1] else None
        if skip[i] or not line.strip():
            pass
        elif m := ATX.match(line):
            head = (len(m[1]), re.sub(r"(?:^|[ \t]+)#+$", "", m[2] or ""), i + 1)  # drop a closing ###
        elif html_open:
            level, window = html_open[1], "\n".join(lines[i : i + HTML_HEADING_SPAN])
            if c := re.search(rf"<h{level}\b[^>]*>(.*?)</h{level}\s*>", window, re.I | re.S):
                head = (int(level), c[1], i + 1 + window[: c.end()].count("\n"))
        elif under and not SETEXT.match(line) and not NOT_SETEXT_TEXT.match(line):
            head = (1 if under[1][0] == "=" else 2, line, i + 2)
        if head:
            found.append((head[0], _plain(head[1]), i, head[2]))
        i = head[2] if head else i + 1
    return found


def headings(text: str) -> list[tuple[int, str, int]]:
    """(level, title, 1-based line) for each ATX, setext and <h1>..<h6> heading outside code."""
    lines = text.splitlines()
    return [(level, title, i + 1) for level, title, i, _ in _heads(lines, _skipped(lines))]


def sections(text: str) -> dict[str, str]:
    """Lower-cased heading title -> its body up to the next heading of the same or
    higher level, subsections included. A repeated title keeps its first body."""
    lines = text.splitlines()
    heads = _heads(lines, _skipped(lines))
    found: dict[str, str] = {}
    for k, (level, title, _, start) in enumerate(heads):
        end = next((h[2] for h in heads[k + 1 :] if h[0] <= level), len(lines))
        key = title.strip().lower()
        if key and key not in found:
            found[key] = "\n".join(lines[start:end]).strip()
    return found


def fenced_blocks(text: str) -> list[tuple[str, str, int]]:
    """(lang, body, 1-based line of the opening fence) per ``` or ~~~ block."""
    lines = text.splitlines()
    return [(info.split()[0].lower() if info else "", "\n".join(lines[i + 1 : j]), i + 1)
            for i, j, info in _fences(lines)]


def has_h1(text: str) -> bool:
    return any(level == 1 for level, _, _ in headings(text))


def _link_only(line: str) -> bool:
    """Badges, images, links and separators with no prose of their own."""
    rest = ALERT.sub("", LINK.sub("", TAG.sub("", IMAGE.sub("", line))))
    return not re.search(r"\w", rest)


def intro_paragraph(text: str, min_words: int = 8) -> str | None:
    """The first prose paragraph of `min_words`+ words before the first `## `, on one line; shorter
    ones are passed over. Headings, code, HTML blocks (a `<` line to the next blank),
    link-only lines, list items and table rows are never prose; `> ` quotes are."""
    lines = text.splitlines()
    skip = _skipped(lines)
    stop = next((i for i, line in enumerate(lines) if not skip[i] and H2.match(line)), len(lines))
    for _, _, i, start in _heads(lines, skip):
        skip[i:start] = [True] * (start - i)
    para, in_html = [], False
    for i, raw in enumerate(lines[:stop] + [""]):  # the extra blank line flushes the last paragraph
        line = QUOTE.sub("", raw).strip()
        in_html = bool(line) and (in_html or line.startswith("<"))
        if not line or in_html or (i < stop and skip[i]) or _link_only(line) \
                or LIST_ITEM.match(line) or line.startswith("|"):
            if len(re.findall(r"\S*\w\S*", " ".join(para))) >= min_words:  # words, not bare punctuation
                return " ".join(para)
            para = []
        else:
            para.append(line)
    return None


def _target(raw: str) -> str:
    """A link target as a repo path, or '' if it isn't a relative link."""
    t = raw.strip().strip("<>").strip()
    if not t or SCHEME.match(t) or t.startswith(("//", "#")):
        return ""
    return re.sub(r"^(?:\./)+", "", re.split(r"[?#]", t, maxsplit=1)[0])


def relative_links(text: str) -> list[str]:
    """Relative targets of links, images, [id]: definitions and <img src>/<a href>, in
    order, de-duplicated, without ./, ?query or #fragment. Code is ignored."""
    lines = text.splitlines()
    found: list[str] = []
    for line, skipped in zip(lines, _skipped(lines)):
        line = "" if skipped else strip_code_spans(line)
        hits = [(m.start(), m[1]) for p in (INLINE_TARGET, HTML_TARGET, REF_DEF) for m in p.finditer(line)]
        for _, raw in sorted(hits):
            if (t := _target(raw)) and t not in found:
                found.append(t)
    return found


def resolve(base_dir: str, link: str, paths: Iterable[str]) -> bool:
    """Whether `link`, written in a file under `base_dir` ('' for the root), names a
    file or directory among the repo's blob `paths`. A leading / is the repo root;
    a link that climbs out of the repo is False."""
    link = unquote(re.split(r"[?#]", link, maxsplit=1)[0])
    joined = link.lstrip("/") if link.startswith("/") else posixpath.join(base_dir.strip("/"), link)
    target = posixpath.normpath(joined)
    if target == ".":
        return True  # the repo root
    if target == ".." or target.startswith(("../", "/")):
        return False
    return any(p == target or p.startswith(target + "/") for p in paths)
