#!/usr/bin/env python3
"""xrefchk — check cross-file anchor references in markdown.

Finds links like [text](other.md#section) and verifies the anchor
actually exists (as a heading) in the target file.

Complementary to linkchk: linkchk checks file existence and HTTP
links; xrefchk checks that cross-file anchor targets are valid.

Usage:
  python3 xrefchk.py README.md docs/
  python3 xrefchk.py --all
  python3 xrefchk.py --json
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path


RE_INLINE = re.compile(r'\[(?P<text>[^\]]*)\]\((?P<url>[^\s\)]+)(?:\s+"[^"]*")?\)')
RE_HEADING = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)
RE_HTML_ANCHOR = re.compile(r'<a\s+(?:name|id)="([^"]+)"', re.IGNORECASE)


def slugify(text: str) -> str:
    """GitHub-style heading slug: lowercase, keep CJK, replace non-alnum with hyphens."""
    s = text.lower().strip()
    s = re.sub(r'[^a-zA-Z0-9\u4e00-\u9fff_-]', '-', s)
    s = re.sub(r'-+', '-', s)
    s = s.strip('-')
    return s


def extract_headings(path: Path) -> set:
    """Return set of all anchor targets (slugified headings + HTML anchors) in a markdown file."""
    try:
        content = path.read_text(encoding='utf-8', errors='replace')
    except Exception:
        return set()

    anchors = set()
    for m in RE_HEADING.finditer(content):
        heading_text = m.group(2).strip()
        anchors.add(slugify(heading_text))
    for m in RE_HTML_ANCHOR.finditer(content):
        anchors.add(m.group(1))
    return anchors


def extract_links(content: str) -> list[dict]:
    """Extract all inline links from markdown content."""
    # Strip fenced code blocks before parsing
    clean = re.sub(r'```.*?```', '', content, flags=re.DOTALL)
    clean = re.sub(r'`[^`]+`', '', clean)

    links = []
    for m in RE_INLINE.finditer(clean):
        url = m.group('url')
        text = m.group('text')
        links.append({'url': url, 'text': text})
    return links


def is_cross_file_anchor(url: str) -> bool:
    """Check if a URL is a cross-file anchor reference like file.md#section."""
    if '#' not in url:
        return False
    if url.startswith('#'):
        return False  # same-file anchor
    # Must have a non-anchor part before #
    parts = url.split('#', 1)
    return bool(parts[0]) and bool(parts[1])


def resolve_target_path(url: str, source_dir: Path) -> Path | None:
    """Resolve a file reference to an absolute path. Returns None if unresolvable."""
    target_file = url.split('#')[0]
    if not target_file:
        return None
    candidate = (source_dir / target_file).resolve()
    if candidate.exists():
        return candidate
    return None


def check_file(filepath: Path, base_dir: Path | None = None) -> list[dict]:
    """Check all cross-file anchor references in a single markdown file."""
    base_dir = base_dir or filepath.parent
    try:
        content = filepath.read_text(encoding='utf-8', errors='replace')
    except Exception as e:
        return [{'file': str(filepath), 'url': '', 'status': 'error', 'error': f'Cannot read: {e}'}]

    links = extract_links(content)
    results = []
    for link in links:
        url = link['url']
        if not is_cross_file_anchor(url):
            continue

        target_path = resolve_target_path(url, filepath.parent)
        if target_path is None:
            results.append({
                'source_file': str(filepath),
                'url': url,
                'link_text': link['text'],
                'status': 'broken',
                'error': f'Target file not found: {url.split("#")[0]}',
            })
            continue

        anchor = url.split('#', 1)[1]
        with_slug = anchor  # use as-is first, try slug
        headings = extract_headings(target_path)

        if anchor in headings or slugify(anchor) in headings:
            results.append({
                'source_file': str(filepath),
                'url': url,
                'link_text': link['text'],
                'status': 'ok',
            })
        else:
            results.append({
                'source_file': str(filepath),
                'url': url,
                'link_text': link['text'],
                'status': 'broken',
                'target_file': str(target_path),
                'error': f'Anchor not found in {target_path.name}: #{anchor}',
            })

    return results


def find_markdown_files(paths: list[str]) -> list[Path]:
    """Resolve file paths: if a directory, scan for .md files recursively."""
    result = []
    for p in paths:
        pp = Path(p)
        if pp.is_file() and pp.suffix == '.md':
            result.append(pp.resolve())
        elif pp.is_dir():
            for m in sorted(pp.glob('**/*.md')):
                result.append(m.resolve())
        elif pp.suffix == '.md':
            result.append(pp.resolve())
    return result


def format_text(results: list[dict]) -> str:
    """Format results as human-readable text."""
    broken = [r for r in results if r['status'] == 'broken']
    ok_count = sum(1 for r in results if r['status'] == 'ok')
    error_count = sum(1 for r in results if r['status'] == 'error')

    lines = []
    if broken:
        lines.append(f'Found {len(broken)} broken cross-reference(s):\n')
        for r in broken:
            lines.append(f'  {r["source_file"]}')
            lines.append(f'    {r["url"]}  ({r["link_text"]})')
            lines.append(f'    -> {r.get("error", "Unknown")}')
            lines.append('')
    else:
        lines.append('All cross-file anchor references are valid.')

    total = len(results)
    lines.append(f'---')
    lines.append(f'Total cross-file anchors checked: {total}')
    lines.append(f'OK: {ok_count}')
    lines.append(f'Broken: {len(broken)}')
    lines.append(f'Errors: {error_count}')
    return '\n'.join(lines)


def format_json(results: list[dict]) -> str:
    """Format results as JSON."""
    summary = {
        'total': len(results),
        'ok': sum(1 for r in results if r['status'] == 'ok'),
        'broken': sum(1 for r in results if r['status'] == 'broken'),
        'errors': sum(1 for r in results if r['status'] == 'error'),
    }
    return json.dumps({'tool': 'xrefchk', 'results': results, 'summary': summary}, indent=2, ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(
        description='Check cross-file anchor references in markdown files.')
    parser.add_argument('paths', nargs='*', default=[],
                        help='Files or directories to scan')
    parser.add_argument('--all', action='store_true',
                        help='Scan all .md files recursively from current directory')
    parser.add_argument('--json', action='store_true',
                        help='Output JSON')
    args = parser.parse_args()

    if args.all:
        paths = [os.getcwd()]
    elif args.paths:
        paths = args.paths
    else:
        paths = [os.getcwd()]

    files = find_markdown_files(paths)
    if not files:
        print('No markdown files found.', file=sys.stderr)
        sys.exit(0)

    all_results = []
    for f in files:
        all_results.extend(check_file(f))

    if args.json:
        print(format_json(all_results))
    else:
        print(format_text(all_results))

    broken = sum(1 for r in all_results if r['status'] == 'broken')
    sys.exit(1 if broken > 0 else 0)


if __name__ == '__main__':
    main()
