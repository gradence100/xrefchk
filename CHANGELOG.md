# Changelog

## [0.1.0] - 2025-06-02

### Added

- Initial release: cross-file anchor reference checker for markdown.
- Scan mode: specify files/directories or `--all` for recursive scan.
- Detects broken anchors in `[text](file.md#section)` references.
- Detects missing target files.
- Skips same-file anchors, plain file refs, and HTTP links (delegated to linkchk).
- Human-readable text output and JSON output (`--json`).
- Zero external dependencies, pure Python 3.8+.
- 24 tests covering slugify, heading extraction, link parsing, and end-to-end.
