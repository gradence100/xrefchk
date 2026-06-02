# xrefchk — 跨文件锚点引用检查工具

检查 Markdown 文件中 `[text](other.md#section)` 这类跨文件锚点引用是否有效。

与 linkchk 互补：linkchk 检查的是 HTTP 链接可达性和文件是否存在，xrefchk 专门检查跨文件引用中的锚点（`#section`）是否在目标文件中存在对应的标题。

## 用法

```bash
# 检查指定文件或目录
python3 xrefchk.py README.md docs/

# 递归扫描当前目录下所有 .md 文件
python3 xrefchk.py --all

# JSON 输出
python3 xrefchk.py docs/ --json
```

## 输出示例

```
Found 2 broken cross-reference(s):

  docs/guide.md
    setup.md#configuration  (查看配置)
    -> Anchor not found in setup.md: #configuration

  docs/api.md
    ../examples/nonexistent.md#usage  (用法示例)
    -> Target file not found: ../examples/nonexistent.md

---
Total cross-file anchors checked: 15
OK: 13
Broken: 2
Errors: 0
```

JSON 输出包含 `tool`、`results` 和 `summary` 字段，方便管道工具集成。

## 与 linkchk 的分工

| 链接类型 | linkchk | xrefchk |
|----------|---------|---------|
| `https://...` | ✅ HTTP 可达性 | — |
| `#anchor`（同文件） | ✅ 检查锚点 | — |
| `file.md`（无锚点） | ✅ 检查文件存在 | — |
| `file.md#anchor`（跨文件） | ✅ 仅检查文件存在 | ✅ 检查锚点是否匹配 |

## 安装

零外部依赖，纯 Python 3.8+ 标准库。

```bash
pip install .
# 之后可直接用:
xrefchk README.md
```

## 许可

MIT
