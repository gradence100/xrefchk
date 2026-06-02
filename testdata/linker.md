# Linker Document

This file has various cross-references:

- Valid: [go to features](target.md#features)
- Valid: [quick start](target.md#quick-start)
- Valid: [source intro](source.md#introduction)
- Valid: [sub section](source.md#sub-section)
- Broken anchor: [nonexistent](target.md#nonexistent-section)
- Broken file: [missing file](nonexistent.md#section)
- Same-file anchor (xrefchk should skip): [local](#local-section)
- Plain file ref (no anchor, xrefchk should skip): [plain](target.md)
- HTTP link (should skip): [example](https://example.com)

## Local Section

This is local.
