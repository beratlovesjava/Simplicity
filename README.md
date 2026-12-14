# Notes

A lightweight, customizable desktop note-taking application built with Python and Tkinter.

Designed to stay out of your way while giving you quick access to your notes through a compact, floating window.

## Features

- **Tabbed Notes** – Create, switch between, rename, and close multiple notes.
- **Auto-Save** – Automatically saves notes when switching tabs and closing the application.
- **Custom Themes** – Choose between five themes:
  - Yellow
  - Mint
  - Blue
  - Pink
  - Dark
- **Window Controls**
  - Always-on-top mode
  - Adjustable opacity (100%, 90%, 78%, 65%)
  - Window resizing
  - Double-click the title bar to minimize the window into a compact bar.
- **Text Search** – Find and highlight matching text with next-result navigation.
- **Font Scaling** – Adjust text size using keyboard shortcuts or Ctrl + Mouse Wheel.
- **To-Do Lists** – Click `[ ]` to mark tasks as completed.
- **Word & Character Counter** – Displays live writing statistics.
- **Date & Time Insertion** – Automatically replaces `.Log/DateTime` with the current date and time.

## Requirements

- Python 3.x
- Tkinter
- Linux with X11 (for additional keyboard-focus handling)

Tkinter is included with most Python installations. On Debian-based systems, you can install it with:

```bash
sudo apt install python3-tk
```

## Installation

Clone the repository:

```bash
git clone https://github.com/USERNAME/REPOSITORY.git
```

Navigate into the project directory:

```bash
cd REPOSITORY
```

Run the application:

```bash
python3 script2.py
```

## Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| `Ctrl + S` | Save current note |
| `Ctrl + T` | Create a new tab |
| `Ctrl + F` | Open search |
| `Ctrl + +` | Increase font size |
| `Ctrl + -` | Decrease font size |
| `Ctrl + Mouse Wheel` | Adjust font size |
| `Enter` | Navigate to next search result |
| `Esc` | Close search |

## Note Storage

Notes are stored locally as `.txt` files in the application's working directory.

- `note_1.txt`
- `note_2.txt`
- `note_My_Note.txt`

Existing notes are automatically detected and loaded when the application starts.

## Built With

- Python
- Tkinter
- ctypes
- X11 (Linux keyboard-focus support)

## License

No license specified yet.
