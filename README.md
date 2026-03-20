# Bookmarker

Bookmarker is a small desktop app for opening a PDF, reviewing its outline tree, adding or editing bookmarks, and saving the updated outline back into the file.

## Requirements

- `uv`
- Python 3.11

## Setup

```bash
uv venv
uv sync
```

## Run

```bash
uv run python bookmarker.py
```

## Dependencies

- `PyQt5` for the desktop UI
- `PyMuPDF` for PDF loading, rendering, and outline updates
