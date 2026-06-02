"""Tests for xrefchk - cross-file anchor reference checker."""

import sys
import os
import json
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from xrefchk import (
    slugify,
    extract_headings,
    extract_links,
    is_cross_file_anchor,
    resolve_target_path,
    check_file,
    find_markdown_files,
    format_text,
    format_json,
)

HERE = Path(__file__).parent
TESTDATA = HERE / 'testdata'


def test_slugify_basic():
    assert slugify('Hello World') == 'hello-world'
    assert slugify('Introduction') == 'introduction'


def test_slugify_special_chars():
    assert slugify('Quick Start Guide!') == 'quick-start-guide'
    assert slugify('API Reference (v2)') == 'api-reference-v2'


def test_slugify_cjk():
    # CJK characters are preserved
    result = slugify('你好世界')
    assert '你好世界' in result


def test_slugify_mixed():
    result = slugify('第1章 Introduction')
    assert '第1章' in result
    assert 'introduction' in result


def test_slugify_multi_hyphen():
    assert slugify('a  b   c') == 'a-b-c'


def test_slugify_leading_trailing():
    assert slugify('  --hello--  ') == 'hello'


def test_extract_headings():
    target_file = TESTDATA / 'target.md'
    headings = extract_headings(target_file)
    assert 'features' in headings
    assert 'installation' in headings
    assert 'quick-start' in headings
    assert 'api-reference' in headings
    assert 'target-document' in headings


def test_extract_headings_from_source():
    source_file = TESTDATA / 'source.md'
    headings = extract_headings(source_file)
    assert 'introduction' in headings
    assert 'details' in headings
    assert 'sub-section' in headings
    assert 'source-document' in headings


def test_extract_links():
    linker_file = TESTDATA / 'linker.md'
    content = linker_file.read_text(encoding='utf-8')
    links = extract_links(content)
    # Should find all inline links
    urls = [l['url'] for l in links]
    assert 'target.md#features' in urls
    assert 'target.md#quick-start' in urls
    assert 'source.md#introduction' in urls
    assert 'target.md#nonexistent-section' in urls
    assert 'nonexistent.md#section' in urls
    assert '#local-section' in urls
    assert 'target.md' in urls
    assert 'https://example.com' in urls


def test_is_cross_file_anchor():
    assert is_cross_file_anchor('target.md#features') is True
    assert is_cross_file_anchor('source.md#intro') is True
    assert is_cross_file_anchor('#local-anchor') is False
    assert is_cross_file_anchor('target.md') is False
    assert is_cross_file_anchor('https://example.com') is False
    assert is_cross_file_anchor('') is False


def test_resolve_target_path_found():
    result = resolve_target_path('target.md#features', TESTDATA)
    assert result is not None
    assert result.name == 'target.md'


def test_resolve_target_path_not_found():
    result = resolve_target_path('nonexistent.md#section', TESTDATA)
    assert result is None


def test_check_file_valid_anchors():
    linker_file = TESTDATA / 'linker.md'
    results = check_file(linker_file)
    # Should find 6 cross-file anchors (5 valid refs + 2 broken = 7 total... let me count)
    # From linker.md:
    # - target.md#features -> OK
    # - target.md#quick-start -> OK
    # - source.md#introduction -> OK
    # - source.md#sub-section -> OK
    # - target.md#nonexistent-section -> BROKEN
    # - nonexistent.md#section -> BROKEN (file not found)
    # That's 4 ok + 2 broken = 6
    assert len(results) == 6

    ok_results = [r for r in results if r['status'] == 'ok']
    broken_results = [r for r in results if r['status'] == 'broken']
    assert len(ok_results) == 4
    assert len(broken_results) == 2

    # Verify specific results
    broken_urls = [r['url'] for r in broken_results]
    assert 'target.md#nonexistent-section' in broken_urls
    assert 'nonexistent.md#section' in broken_urls


def test_check_file_excludes_same_file_anchors():
    """xrefchk should skip same-file anchors (#local)."""
    linker_file = TESTDATA / 'linker.md'
    results = check_file(linker_file)
    for r in results:
        assert r['url'] != '#local-section'


def test_check_file_excludes_plain_file_refs():
    """xrefchk should skip links without anchors."""
    linker_file = TESTDATA / 'linker.md'
    results = check_file(linker_file)
    for r in results:
        assert r['url'] != 'target.md'


def test_check_file_invalid_path():
    """Non-existent file should return error."""
    fake = TESTDATA / 'does_not_exist.md'
    results = check_file(fake)
    assert len(results) >= 1
    assert results[0]['status'] == 'error'


def test_find_markdown_files():
    # Find all .md files in testdata
    files = find_markdown_files([str(TESTDATA)])
    assert len(files) == 3
    names = sorted(f.name for f in files)
    assert names == ['linker.md', 'source.md', 'target.md']


def test_format_text_with_broken():
    results = [
        {'source_file': 'a.md', 'url': 'b.md#x', 'link_text': 'link', 'status': 'broken', 'error': 'not found'},
        {'source_file': 'a.md', 'url': 'c.md#y', 'link_text': 'other', 'status': 'ok'},
    ]
    output = format_text(results)
    assert '1 broken cross-reference' in output
    assert 'b.md#x' in output


def test_format_text_all_ok():
    results = [
        {'source_file': 'a.md', 'url': 'b.md#x', 'link_text': 'link', 'status': 'ok'},
    ]
    output = format_text(results)
    assert 'All cross-file anchor references are valid' in output


def test_format_json():
    results = [
        {'source_file': 'a.md', 'url': 'b.md#x', 'link_text': 'link', 'status': 'ok'},
        {'source_file': 'a.md', 'url': 'c.md#y', 'link_text': 'bad', 'status': 'broken', 'error': 'not found'},
    ]
    output = format_json(results)
    data = json.loads(output)
    assert data['tool'] == 'xrefchk'
    assert data['summary']['total'] == 2
    assert data['summary']['ok'] == 1
    assert data['summary']['broken'] == 1


def test_inline_link_with_title():
    """Links with title text `[text](url "title")` should be parsed."""
    content = '[example](target.md#features "Feature Docs")'
    links = extract_links(content)
    assert len(links) == 1
    assert links[0]['url'] == 'target.md#features'
    assert links[0]['text'] == 'example'


def test_code_block_links_ignored():
    """Links inside fenced code blocks should not be extracted."""
    content = '''# Docs

```markdown
[hidden](target.md#secret)
```

Real [link](target.md#features).
'''
    links = extract_links(content)
    urls = [l['url'] for l in links]
    assert 'target.md#secret' not in urls
    assert 'target.md#features' in urls


def test_inline_code_links_ignored():
    """Links inside inline code should not be extracted."""
    content = 'Use `see [here](target.md#x)` to check.'
    links = extract_links(content)
    assert len(links) == 0


def test_real_world_scan():
    """Run xrefchk on the xrefchk project's own testdata."""
    files = find_markdown_files([str(TESTDATA)])
    all_results = []
    for f in files:
        all_results.extend(check_file(f))
    assert len(all_results) >= 6  # at least the 6 from linker.md


if __name__ == '__main__':
    import pytest
    pytest.main([__file__])
