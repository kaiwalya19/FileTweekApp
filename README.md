# FileTweek — Smart File Compare & Replace

A free offline desktop utility built in Python for comparing folder contents and applying safe one-way file replacement rules.

## Run

Requires Python 3.10+ and Tkinter:

```bash
python main.py
```

## Supported rules

- **Newer**: replace only when source modification time is newer than destination by more than the specified tolerance.
- **Larger**: replace if source size is greater.
- **Different**: replace when size or timestamp differs. Enable SHA-256 for precise byte-content comparison.
- **Missing**: copy files that are absent from destination.
- **Always**: replace every matching file.
- **Custom**: combine checked newer, larger and different requirements using AND.

Missing destination files are copied under every rule. Match by relative path or unique filename. Duplicate filename destinations are marked as conflicts.

## Other features

Recursive folder comparison, extension filtering, minimum byte size, timestamp tolerance, preview table with both timestamps and file sizes, selectable rows for applying only specific actions, CSV/JSON report export, separate backup directory, temporary files followed by atomic replacement.

## Safety

Source and destination must be different non-nested folders. Symlinks are skipped and blocked. Apply requires confirmation. Previously scanned file metadata is rechecked to detect stale plans. Backups of overwritten destination files are enabled by default and stored in a sibling folder named `<destination>_filetweek_backups`. No files are deleted.

This is **not** a transactional synchronization engine. Already-completed operations are not automatically rolled back if a later file fails; size/time metadata rechecks cannot detect all concurrent changes. Use independent backups for high-value data.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Create a Windows EXE

On Windows:

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name FileTweek main.py
```

The executable will be available under `dist/`.

## KAIWALYAAI website integration

The standalone `site/filetweek.html` is ready to copy into the apps/tools section of [kaiwalyaai.com](https://kaiwalyaai.com). A static website cannot directly compare or overwrite arbitrary folders on a visitor's computer. The local Python desktop app performs these operations.
