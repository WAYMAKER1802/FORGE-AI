"""Small, UI-independent helpers for safe uploads and persisted results."""
import json
from pathlib import Path, PurePosixPath

DOCUMENT_TYPES = ("pdf", "txt", "md", "csv", "docx")


def save_uploads(files, destination):
    """Preserve relative folder names, rejecting traversal and duplicate paths."""
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    written = []
    seen = set()
    entries = []
    for file in files:
        name = file.name.replace('\\', '/')
        rel = PurePosixPath(name)
        if rel.is_absolute() or not rel.parts or '..' in rel.parts or ':' in name or '\x00' in name:
            raise ValueError(f'Unsafe upload filename: {file.name!r}')
        if rel.suffix.lower().lstrip('.') not in DOCUMENT_TYPES:
            raise ValueError(f'Unsupported upload: {file.name!r}')
        entries.append((file, rel))
    # Streamlit directory uploads include the selected root folder in each name.
    strip_root = bool(entries) and all(len(rel.parts)>1 for _,rel in entries) and len({rel.parts[0] for _,rel in entries})==1
    for file, rel in entries:
        parts = rel.parts[1:] if strip_root else rel.parts
        target = destination.joinpath(*parts).resolve()
        if not target.is_relative_to(destination) or target in seen or target.exists():
            raise ValueError(f'Duplicate or unsafe upload: {file.name!r}')
        seen.add(target)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(file.getvalue())
        written.append(target)
    if not written:
        raise ValueError('Select at least one supported document.')
    return written


def read_json(folder, name, default=None):
    path = Path(folder) / name
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else default


def available_runs(root):
    root = Path(root)
    return sorted((p for p in root.iterdir() if p.is_dir() and (p / 'state.json').is_file()),
                  key=lambda p: (p.stat().st_mtime, p.name), reverse=True) if root.is_dir() else []
