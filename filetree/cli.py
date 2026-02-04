"""CLI for filetree - directory tree generator."""

import json
import os
import sys
from fnmatch import fnmatch
from pathlib import Path
from typing import List, Optional, Set, Tuple

import click

from . import __version__

# Default patterns to ignore
DEFAULT_IGNORES = [
    ".git",
    ".svn",
    ".hg",
    "__pycache__",
    "*.pyc",
    ".DS_Store",
    "node_modules",
    ".venv",
    "venv",
    ".env",
    "*.egg-info",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    "dist",
    "build",
    ".idea",
    ".vscode",
]

# Tree characters
TREE_BRANCH = "├── "
TREE_LAST = "└── "
TREE_PIPE = "│   "
TREE_SPACE = "    "


def should_ignore(name: str, path: Path, patterns: List[str]) -> bool:
    """Check if a file/dir should be ignored based on patterns."""
    for pattern in patterns:
        if fnmatch(name, pattern):
            return True
        # Also check full path for patterns with /
        if "/" in pattern and fnmatch(str(path), pattern):
            return True
    return True if name.startswith(".") and ".*" in patterns else False


def get_size(path: Path) -> int:
    """Get file size, 0 for directories."""
    try:
        if path.is_file():
            return path.stat().st_size
        return 0
    except (OSError, PermissionError):
        return 0


def format_size(size: int) -> str:
    """Format bytes to human readable."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size < 1024:
            return f"{size:.1f}{unit}" if unit != "B" else f"{size}{unit}"
        size /= 1024
    return f"{size:.1f}PB"


def generate_tree(
    root: Path,
    prefix: str = "",
    depth: int = -1,
    current_depth: int = 0,
    ignore_patterns: List[str] = None,
    dirs_only: bool = False,
    show_hidden: bool = False,
    show_size: bool = False,
    stats: dict = None,
) -> List[str]:
    """Generate tree lines for a directory."""
    if ignore_patterns is None:
        ignore_patterns = []
    
    if stats is None:
        stats = {"dirs": 0, "files": 0, "size": 0}
    
    lines = []
    
    # Check depth limit
    if depth >= 0 and current_depth >= depth:
        return lines
    
    try:
        entries = sorted(root.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except PermissionError:
        return lines
    
    # Filter entries
    filtered = []
    for entry in entries:
        name = entry.name
        
        # Skip hidden unless requested
        if not show_hidden and name.startswith("."):
            continue
        
        # Skip ignored patterns
        skip = False
        for pattern in ignore_patterns:
            if fnmatch(name, pattern):
                skip = True
                break
        if skip:
            continue
        
        # Skip files if dirs_only
        if dirs_only and entry.is_file():
            continue
        
        filtered.append(entry)
    
    # Generate tree lines
    for i, entry in enumerate(filtered):
        is_last = i == len(filtered) - 1
        connector = TREE_LAST if is_last else TREE_BRANCH
        
        # Build the line
        line = prefix + connector + entry.name
        
        if entry.is_dir():
            line += "/"
            stats["dirs"] += 1
        else:
            stats["files"] += 1
            size = get_size(entry)
            stats["size"] += size
            if show_size:
                line += f" ({format_size(size)})"
        
        lines.append(line)
        
        # Recurse into directories
        if entry.is_dir():
            extension = TREE_SPACE if is_last else TREE_PIPE
            lines.extend(
                generate_tree(
                    entry,
                    prefix=prefix + extension,
                    depth=depth,
                    current_depth=current_depth + 1,
                    ignore_patterns=ignore_patterns,
                    dirs_only=dirs_only,
                    show_hidden=show_hidden,
                    show_size=show_size,
                    stats=stats,
                )
            )
    
    return lines


def tree_to_markdown(root_name: str, lines: List[str]) -> str:
    """Convert tree lines to markdown code block."""
    output = f"```\n{root_name}/\n"
    output += "\n".join(lines)
    output += "\n```"
    return output


def tree_to_json(root: Path, lines: List[str], stats: dict) -> dict:
    """Convert tree to JSON structure."""
    return {
        "root": str(root.absolute()),
        "tree": [root.name + "/"] + lines,
        "stats": {
            "directories": stats["dirs"],
            "files": stats["files"],
            "total_size": stats["size"],
            "total_size_human": format_size(stats["size"]),
        },
    }


@click.command()
@click.argument("path", default=".", type=click.Path(exists=True))
@click.option("-d", "--depth", default=-1, type=int, help="Maximum depth (-1 for unlimited)")
@click.option("-I", "--ignore", "ignores", multiple=True, help="Patterns to ignore (can repeat)")
@click.option("--no-default-ignore", is_flag=True, help="Don't use default ignore patterns")
@click.option("-a", "--all", "show_hidden", is_flag=True, help="Show hidden files/dirs")
@click.option("-D", "--dirs-only", is_flag=True, help="Show only directories")
@click.option("-s", "--size", "show_size", is_flag=True, help="Show file sizes")
@click.option("--stats", "show_stats", is_flag=True, help="Show summary statistics")
@click.option("--md", "--markdown", "markdown", is_flag=True, help="Output as markdown code block")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
@click.option("--version", is_flag=True, help="Show version")
def main(
    path: str,
    depth: int,
    ignores: Tuple[str, ...],
    no_default_ignore: bool,
    show_hidden: bool,
    dirs_only: bool,
    show_size: bool,
    show_stats: bool,
    markdown: bool,
    as_json: bool,
    version: bool,
):
    """Generate directory tree for PATH.
    
    Examples:
    
      filetree                      # Current directory
      filetree ~/projects -d 2      # Max depth 2
      filetree . --md               # Markdown output
      filetree . -I "*.log" -I tmp  # Ignore patterns
      filetree . -D                 # Directories only
      filetree . -a --size --stats  # Show all with sizes and stats
    """
    if version:
        click.echo(f"filetree {__version__}")
        return
    
    root = Path(path).resolve()
    
    if not root.is_dir():
        click.echo(f"Error: {path} is not a directory", err=True)
        sys.exit(1)
    
    # Build ignore patterns
    ignore_patterns = []
    if not no_default_ignore:
        ignore_patterns.extend(DEFAULT_IGNORES)
    ignore_patterns.extend(ignores)
    
    # Generate tree
    stats = {"dirs": 0, "files": 0, "size": 0}
    lines = generate_tree(
        root,
        depth=depth,
        ignore_patterns=ignore_patterns,
        dirs_only=dirs_only,
        show_hidden=show_hidden,
        show_size=show_size,
        stats=stats,
    )
    
    # Output
    if as_json:
        output = tree_to_json(root, lines, stats)
        click.echo(json.dumps(output, indent=2))
    elif markdown:
        click.echo(tree_to_markdown(root.name, lines))
    else:
        click.echo(f"{root.name}/")
        click.echo("\n".join(lines))
        
        if show_stats:
            click.echo()
            click.echo(f"{stats['dirs']} directories, {stats['files']} files")
            if stats["size"] > 0:
                click.echo(f"Total size: {format_size(stats['size'])}")


if __name__ == "__main__":
    main()
