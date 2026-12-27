# FileTweek — smart file comparison and safe replacement

[![CI](https://github.com/kaiwalya19/FileTweekApp/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kaiwalya19/FileTweekApp/actions/workflows/ci.yml)
[![PyPI version](https://img.shields.io/pypi/v/filetweek)](https://pypi.org/project/filetweek/)
[![Python versions](https://img.shields.io/pypi/pyversions/filetweek)](https://pypi.org/project/filetweek/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://github.com/kaiwalya19/FileTweekApp/blob/main/LICENSE)

FileTweek is a free, offline Python utility to compare folders by filename, modification timestamp, byte size, and optionally SHA-256 content hash. It supports a desktop GUI and command-line tool, with configurable copy/replace policies and a preview-first workflow.

## Installation

Install the published package from [PyPI](https://pypi.org/project/filetweek/). Requires Python 3.10 or later; no third-party runtime dependencies. On Linux, the optional desktop GUI may require an OS-specific Tkinter package.

```bash
python -m pip install filetweek
```

Upgrade an existing installation:

```bash
python -m pip install --upgrade filetweek
```

For development directly from GitHub:

```bash
git clone https://github.com/kaiwalya19/FileTweekApp.git
cd FileTweekApp
python -m pip install -e .
```

Launch the desktop GUI (requires Tkinter available on your system):

```bash
filetweek-gui
```

Start the CLI in **dry-run mode**:

```bash
filetweek ./incoming ./existing --policy newer
```

Apply changes after reviewing them:

```bash
filetweek ./incoming ./existing --policy newer --apply --yes
```

Other examples:

```bash
# Replace when actual content differs; write JSON report
filetweek ./incoming ./existing --policy different --hash --report results.json

# Replace matching files only if both newer and larger
filetweek ./incoming ./existing --policy custom --require-newer --require-larger

# Match filenames and scan .pdf and .txt only
filetweek ./incoming ./existing --match-by filename --extensions .pdf,.txt
```

CLI help: `filetweek --help`. Python module: `python -m filetweek --help`.

## Comparison policies

| Policy | Replaces matching files when |
| --- | --- |
| `newer` | Source modification time is newer than destination by the configured tolerance |
| `larger` | Source byte size is greater |
| `different` | Source size or modification time differs; with `--hash`, SHA-256 differs |
| `missing` | Only copies absent files |
| `always` | Always replaces a matching destination |
| `custom` | All selected `--require-*` conditions are true |

Files absent from the destination are copied under any policy. For matching by filename, ambiguous duplicates in the destination are marked as conflicts. Use `--match-by relative_path` (default) for predictable folder layouts.

## Safety and limitations

- **Dry-run is the CLI default.** File replacement requires **both** `--apply` and `--yes`.
- Backups of overwritten originals are enabled by default. They go into a sibling directory named `<destination>_filetweek_backups/`.
- Files are copied to a temporary file next to the destination before atomic replacement.
- Source and destination must be distinct and non-nested; symlinks at file level are skipped or blocked.
- Existing file metadata is rechecked between preview and apply; no files are deleted.
- **Important:** Not a transactional synchronizer. If one operation fails, earlier completed changes are not automatically rolled back. Race conditions, directory symlinks, and concurrent external file changes may not always be detected. Avoid using it on critical folders without a separate backup.
- Tkinter is included with many Python installations, but may need an OS-specific package on Linux. CLI does not require a graphical environment.

## Development

```bash
python -m pip install -e . pytest build twine
python -m pytest -q
python -m build
python -m twine check dist/*
```

## PyPI trusted publishing (maintainers)

This repository uses GitHub Actions OIDC Trusted Publishing (no stored PyPI API token). The published project uses the following Trusted Publisher configuration:

| Field | Value |
|---|---|
| PyPI Project Name | `filetweek` |
| Owner | `kaiwalya19` |
| Repository name | `FileTweekApp` |
| Workflow name | `publish.yml` |
| Environment name | `pypi` |

Create a GitHub Environment named `pypi` under **Settings → Environments**. Recommended: restrict deployments to trusted releases and configure required reviewers as appropriate to your security needs.

For future releases, update the version in `pyproject.toml`, run the tests and build checks, then publish a GitHub release whose tag matches the version (for example, `v0.1.1` for version `0.1.1`). The `publish.yml` workflow validates the tag, builds and checks both distributions, and publishes with OIDC. The existing Trusted Publisher must remain active on PyPI. Published versions cannot be overwritten.

## Windows executable

On Windows, to bundle the desktop app as a standalone executable:

```bash
python -m pip install pyinstaller
pyinstaller --onefile --windowed --name FileTweek main.py
```

Output is in `dist/`; building an EXE is separate from publishing Python packages to PyPI.

Homepage: [kaiwalyaai.com/filetweek](https://kaiwalyaai.com/filetweek/) · [PyPI](https://pypi.org/project/filetweek/) · [Issues](https://github.com/kaiwalya19/FileTweekApp/issues)

