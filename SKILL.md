# filetree Skill

Generate directory trees in ASCII, Markdown, or JSON format.

## Quick Reference

| Command | Description |
|---------|-------------|
| `filetree [PATH]` | Generate tree for directory |
| `filetree -d N` | Limit depth to N levels |
| `filetree -D` | Directories only |
| `filetree --md` | Markdown code block output |
| `filetree --json` | JSON output with stats |
| `filetree --stats` | Show file/dir counts |

## Common Patterns

### Basic tree with depth limit
```bash
filetree . -d 3
```

### Documentation-ready markdown
```bash
filetree ~/project --md > tree.md
```

### Directories only for large projects
```bash
filetree . -D -d 2
```

### Full analysis with sizes
```bash
filetree . -a --size --stats
```

### Ignore specific patterns
```bash
filetree . -I "*.log" -I "tmp" -I "cache"
```

### Machine-readable JSON
```bash
filetree . --json
```

## JSON Output Format

```json
{
  "root": "/absolute/path",
  "tree": [
    "dirname/",
    "├── file1.txt",
    "└── subdir/",
    "    └── file2.txt"
  ],
  "stats": {
    "directories": 1,
    "files": 2,
    "total_size": 1234,
    "total_size_human": "1.2KB"
  }
}
```

## Default Ignored Patterns

These are automatically ignored (use `--no-default-ignore` to include):
- `.git`, `.svn`, `.hg` (version control)
- `__pycache__`, `*.pyc` (Python cache)
- `node_modules` (Node.js)
- `.venv`, `venv` (virtual environments)
- `dist`, `build` (build outputs)
- `.idea`, `.vscode` (IDE configs)

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Path not found or not a directory |

## Integration Tips

1. Use `--json` for programmatic parsing
2. Use `-D -d 2` for quick project overview
3. Combine `--md` with documentation generators
4. Add custom `-I` patterns for project-specific cruft

## Installation

```bash
pip install filetree-cli
```
