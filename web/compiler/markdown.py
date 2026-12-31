"""Build-time Markdown processor: MkDocs admonitions + AST-safe EntryLink injection."""
from collections import Counter
from html import escape
import re

ADMONITION_MAP = {
    'note': 'info',
    'info': 'info',
    'abstract': 'info',
    'summary': 'info',
    'tip': 'tip',
    'hint': 'tip',
    'success': 'tip',
    'warning': 'warning',
    'caution': 'warning',
    'attention': 'warning',
    'danger': 'danger',
    'failure': 'danger',
    'bug': 'danger',
    'important': 'warning',
    'example': 'tip',
    'quote': 'info',
}

# Inline segments that MUST NEVER be touched by autolinking:
# code spans, markdown links/images, display/inline LaTeX math, HTML/Vue tags, bare URLs.
PROTECTED_INLINE_RE = re.compile(
    r'(`+[^`]*`+'
    r'|!?\[[^\]]*\]\([^)]*\)'
    r'|\$\$[\s\S]*?\$\$'
    r'|\$(?!\s)[^$\n]+?(?<!\s)\$'
    r'|<[^>]+>'
    r'|https?://[^\s<>()]+)'
)
HW_UNIT_GUARD_RE = re.compile(r'^\s*\d+\s*Gi?B\b', re.I)


def norm_term(text: str) -> str:
    return re.sub(r'[-\s]+', ' ', text.strip().lower())


def convert_mkdocs_admonitions(md: str) -> str:
    """Translate MkDocs `!!! type "Title"` / `??? type "Title"` into VitePress containers."""
    lines = md.splitlines()
    out = []
    i = 0
    in_fence = False
    fence_marker = None
    while i < len(lines):
        line = lines[i]
        fm = re.match(r'^\s*(`{3,}|~{3,})', line)
        if fm:
            if not in_fence:
                in_fence = True
                fence_marker = fm.group(1)[0]
            elif fm.group(1)[0] == fence_marker:
                in_fence = False
                fence_marker = None
            out.append(line)
            i += 1
            continue
        if not in_fence:
            m = re.match(r'^(\!{3}|\?{3}\+?)\s+([A-Za-z0-9_-]+)(?:\s+"([^"]*)")?\s*$', line)
            if m:
                marker, kind, title = m.group(1), m.group(2).lower(), m.group(3)
                vp_kind = 'details' if marker.startswith('?') else ADMONITION_MAP.get(kind, 'info')
                header = f'::: {vp_kind}' + (f' {title}' if title else '')
                body = []
                i += 1
                while i < len(lines):
                    nxt = lines[i]
                    if nxt.startswith('    '):
                        body.append(nxt[4:])
                        i += 1
                    elif nxt.startswith('\t'):
                        body.append(nxt[1:])
                        i += 1
                    elif not nxt.strip():
                        if i + 1 < len(lines) and (lines[i + 1].startswith('    ') or lines[i + 1].startswith('\t')):
                            body.append('')
                            i += 1
                        else:
                            break
                    else:
                        break
                out.append(header)
                out.extend(body)
                out.append(':::')
                continue
        out.append(line)
        i += 1
    return '\n'.join(out)


def scan_plain_text(
    text: str,
    symbol_table: dict,
    regex,
    self_id: str,
    entries: dict,
    once_per_target: bool = True,
):
    """Tokenize plain text (summary / infobox value) into pre-linked segments + mention counts."""
    raw = str(text or '')
    counts = Counter()
    if not raw or regex is None:
        return ([{'t': 'text', 'v': raw}] if raw else []), counts

    segments = []
    seen = set()
    last = 0
    for m in regex.finditer(raw):
        matched = m.group(0)
        term_key = norm_term(matched)
        target_id = symbol_table.get(term_key)
        if not target_id or target_id == self_id:
            continue
        if entries[target_id]['type'] == 'hardware' and HW_UNIT_GUARD_RE.match(raw[m.end():]):
            continue
        counts[target_id] += 1
        if once_per_target and term_key in seen:
            continue
        seen.add(term_key)
        if m.start() > last:
            segments.append({'t': 'text', 'v': raw[last:m.start()]})
        segments.append({'t': 'link', 'id': target_id, 'v': matched})
        last = m.end()
    if last < len(raw):
        segments.append({'t': 'text', 'v': raw[last:]})
    return segments, counts


BOLD_INLINE_RE = re.compile(r'\*\*([^\*\n]+?)\*\*')


def _convert_bold_safe(text: str) -> str:
    """Convert **bold** -> <strong>bold</strong> outside code spans / math / links so
    CommonMark flanking rules never leave literal ** adjacent to <EntryLink> or CJK punctuation."""
    if '**' not in text:
        return text
    # Protect code spans, math, and bare URLs (keep HTML tags like <EntryLink> inside bold convertible!)
    code_or_math = re.compile(r'(`+[^`]*`+|\$\$[\s\S]*?\$\$|\$(?!\s)[^$\n]+?(?<!\s)\$|https?://[^\s<>()]+)')
    tokens = []

    def stash(m):
        tokens.append(m.group(0))
        return f'\x00TOK{len(tokens) - 1}\x00'

    masked = code_or_math.sub(stash, text)
    masked = BOLD_INLINE_RE.sub(r'<strong>\1</strong>', masked)
    for i, tok in enumerate(tokens):
        masked = masked.replace(f'\x00TOK{i}\x00', tok)
    return masked


def _guard_leading_entrylink(line: str) -> str:
    """Prevent VitePress's PascalCase SFC block rule from treating a paragraph starting
    with <EntryLink ...> as a raw HTML block (which disables Markdown parsing for the whole paragraph)."""
    if not line.startswith('<EntryLink'):
        return line
    m = re.match(r'^(<EntryLink\b[^>]*>.*?</EntryLink>)', line)
    if not m:
        return line
    return f'<span class="iw-el-lead">{m.group(1)}</span>{line[m.end():]}'


def _link_inline_md(
    text: str,
    symbol_table: dict,
    regex,
    self_id: str,
    entries: dict,
    seen_in_block: set,
    counts: Counter,
) -> str:
    if not text or regex is None:
        return text
    parts = PROTECTED_INLINE_RE.split(text)
    out = []
    for idx, chunk in enumerate(parts):
        if not chunk:
            continue
        if idx % 2 == 1:
            # Protected inline span (code / link / math / tag / URL)
            out.append(chunk)
            continue
        last = 0
        buf = []
        for m in regex.finditer(chunk):
            matched = m.group(0)
            term_key = norm_term(matched)
            target_id = symbol_table.get(term_key)
            if not target_id or target_id == self_id:
                continue
            if entries[target_id]['type'] == 'hardware' and HW_UNIT_GUARD_RE.match(chunk[m.end():]):
                continue
            counts[target_id] += 1
            if term_key in seen_in_block:
                continue
            seen_in_block.add(term_key)
            if m.start() > last:
                buf.append(chunk[last:m.start()])
            label = escape(matched, quote=False)
            buf.append(f'<EntryLink id="{target_id}">{label}</EntryLink>')
            last = m.end()
        if last < len(chunk):
            buf.append(chunk[last:])
        out.append(''.join(buf))
    return ''.join(out)


def annotate_markdown(
    md: str,
    symbol_table: dict,
    regex,
    self_id: str,
    entries: dict,
):
    """Single-pass build-time Markdown transformer: admonitions + AST-safe EntryLink injection."""
    converted = convert_mkdocs_admonitions(md)
    counts = Counter()
    if not converted:
        return '', counts

    lines = converted.splitlines()
    out = []
    in_fence = False
    fence_char = None
    in_math_block = False
    seen_in_para: set[str] = set()

    for line in lines:
        stripped = line.strip()

        # Fenced code blocks (``` or ~~~)
        fm = re.match(r'^\s*(`{3,}|~{3,})', line)
        if fm:
            if not in_fence:
                in_fence = True
                fence_char = fm.group(1)[0]
            elif fm.group(1)[0] == fence_char:
                in_fence = False
                fence_char = None
            seen_in_para = set()
            out.append(line)
            continue
        if in_fence:
            out.append(line)
            continue

        # Display math blocks ($$ ... $$)
        if stripped.startswith('$$'):
            if stripped == '$$' or (stripped.count('$$') == 1):
                in_math_block = not in_math_block
            out.append(line)
            continue
        if in_math_block:
            out.append(line)
            continue

        # Blank lines reset per-paragraph dedup set
        if not stripped:
            seen_in_para = set()
            out.append(line)
            continue

        # Skip headings, VitePress container delimiters, horizontal rules, table divider rows
        if (
            re.match(r'^#{1,6}\s', stripped)
            or stripped.startswith(':::')
            or re.fullmatch(r'[-*_]{3,}', stripped)
            or (stripped.startswith('|') and re.fullmatch(r'[\s|:\-]+', stripped))
        ):
            seen_in_para = set()
            out.append(line)
            continue

        # Table rows deduplicate per-cell by surface term so col 1 aliases never suppress col 4 links
        # and slash-separated sibling aliases (e.g. FP8 / MXFP8, FP4 / NVFP4 / MXFP4) stay visually uniform.
        if stripped.startswith('|'):
            cells = line.split('|')
            linked_cells = []
            for ci, cell in enumerate(cells):
                if ci == 0 or ci == len(cells) - 1:
                    linked_cells.append(cell)
                else:
                    seen_in_cell: set[str] = set()
                    linked_cells.append(
                        _convert_bold_safe(
                            _link_inline_md(cell, symbol_table, regex, self_id, entries, seen_in_cell, counts)
                        )
                    )
            out.append('|'.join(linked_cells))
            continue

        # List items get a fresh per-item dedup set
        if re.match(r'^(\s*(?:[-*+]|\d+\.)\s+)', line):
            seen_in_para = set()

        linked_line = _link_inline_md(line, symbol_table, regex, self_id, entries, seen_in_para, counts)
        linked_line = _convert_bold_safe(linked_line)
        linked_line = _guard_leading_entrylink(linked_line)
        out.append(linked_line)

    return '\n'.join(out), counts
