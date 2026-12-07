
# FileOrganizer

A Python utility for organizing files into categories based on their extensions.

## Features

- Automatic file sorting by extension.
- Customizable categories through `categories.json`.
- Preview of file sorting before execution.
- Automatic renaming when files with the same name already exist.
- Sorting history stored separately for each directory.
- Ability to view individual sorting sessions.
- Undo the latest sorting or a specific sorting session.
- Protection against overwriting existing files during restoration.
- Basic error handling for damaged or unavailable history files.

## Requirements

- Windows
- Python 3.10 or newer

No external Python packages are currently required.

## Installation

1. Download or clone this repository.
2. Make sure Python is installed.
3. Run `FileOrganizer.py`.

## Usage

1. Start the program.
2. Enter the path to the directory you want to organize.
3. Review the sorting preview.
4. Choose one of the available actions:

| Option | Action |
|---|---|
| 1 | Sort files |
| 2 | Preview only |
| 3 | Undo the latest sorting |
| 4 | View sorting history and undo a selected session |

## Custom Categories

Categories are configured in `categories.json`.

Example:

```json
{
    "Images": [".jpg", ".jpeg", ".png", ".webp", ".gif"],
    "Documents": [".pdf", ".docx", ".txt", ".xlsx", ".csv"],
    "Archives": [".zip", ".rar", ".7z"],
    "Audio": [".mp3", ".wav", ".flac"],
    "Video": [".mp4", ".avi", ".mkv"],
    "Code": [".py", ".cs", ".js", ".html", ".css"],
    "Other": []
}
```

Files with unrecognized extensions are placed in the `Other` category.

## Data Storage

Application data is stored separately from the directories being organized.

On Windows, the application uses:

`%LOCALAPPDATA%/FileOrganizer/`

The storage contains sorting history, backups and other application data.

## Project Status

This project is under development.

## License

Not specified yet.
