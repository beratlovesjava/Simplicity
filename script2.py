import ctypes
import datetime
import glob
import os
import re
import sys
import tkinter as tk

BORDER = 6
MIN_W, MIN_H = 260, 180

THEMES = [
    {"name": "Yellow", "border": "#C7B854", "bar": "#DFCE68", "bg": "#FAF3AC", "fg": "#2B2B2B", "muted": "#756B2E", "tab_inactive": "#D6C55E", "hover": "#D1C05A"},
    {"name": "Mint", "border": "#5BA882", "bar": "#7BC7A1", "bg": "#C7F2DC", "fg": "#1E3328", "muted": "#3D6E55", "tab_inactive": "#6EB893", "hover": "#65AD89"},
    {"name": "Blue", "border": "#5E94B8", "bar": "#7DB6DB", "bg": "#C9E8FC", "fg": "#1B2E3B", "muted": "#3B627D", "tab_inactive": "#70A8CC", "hover": "#669EC2"},
    {"name": "Pink", "border": "#BA6C86", "bar": "#DB8AA5", "bg": "#FCD2E0", "fg": "#3B1C27", "muted": "#7D3E53", "tab_inactive": "#CC7D97", "hover": "#C2728C"},
    {"name": "Dark", "border": "#1F1F1F", "bar": "#2D2D2D", "bg": "#1E1E1E", "fg": "#E6E6E6", "muted": "#9E9E9E", "tab_inactive": "#252525", "hover": "#3A3A3A"},
]

OPACITIES = [1.0, 0.9, 0.78, 0.65]

tabs = []
active_tab = None
tab_counter = 0
theme_idx = 0
opacity_idx = 0
is_pinned = True
is_shaded = False
saved_height = 360
font_size = 11
find_visible = False


def current_theme():
    return THEMES[theme_idx]


def apply_theme():
    th = current_theme()
    root.configure(bg=th["border"])
    main_frame.configure(bg=th["bg"])
    top_bar.configure(bg=th["bar"])
    tab_bar.configure(bg=th["bar"])
    title_label.configure(bg=th["bar"], fg=th["muted"])
    status_bar.configure(bg=th["bar"])
    status_label.configure(bg=th["bar"], fg=th["muted"])
    find_bar.configure(bg=th["bar"])
    find_entry.configure(bg=th["bg"], fg=th["fg"], insertbackground=th["fg"])

    for btn in top_buttons:
        btn.configure(bg=th["bar"], fg=th["muted"])
    for btn in find_buttons:
        btn.configure(bg=th["bar"], fg=th["muted"])

    textbox.configure(
        bg=th["bg"],
        fg=th["fg"],
        insertbackground=th["fg"],
        selectbackground=th["bar"],
        selectforeground=th["fg"],
    )
    textbox.tag_configure("search_hit", background=th["bar"], foreground=th["fg"])
    textbox.tag_configure("todo_done", overstrike=True, foreground=th["muted"])
    refresh_tab_styles()


def refresh_tab_styles():
    th = current_theme()
    for t in tabs:
        is_sel = t is active_tab
        bg = th["bg"] if is_sel else th["tab_inactive"]
        fg = th["fg"] if is_sel else th["muted"]
        display_title = f"*{t['title']}" if t["dirty"] else t["title"]
        t["frame"].configure(bg=bg)
        t["label"].configure(bg=bg, fg=fg, text=display_title)
        t["close"].configure(bg=bg, fg=fg)
    if active_tab:
        prefix = "*" if active_tab["dirty"] else ""
        title_label.configure(text=f"Notes - {prefix}{active_tab['title']}")


def cycle_theme(event=None):
    global theme_idx
    theme_idx = (theme_idx + 1) % len(THEMES)
    apply_theme()


def toggle_pin(event=None):
    global is_pinned
    is_pinned = not is_pinned
    root.attributes("-topmost", is_pinned)
    pin_btn.configure(text="📌" if is_pinned else "📍")


def cycle_opacity(event=None):
    global opacity_idx
    opacity_idx = (opacity_idx + 1) % len(OPACITIES)
    val = OPACITIES[opacity_idx]
    root.attributes("-alpha", val)
    opacity_btn.configure(text=f"{int(val * 100)}%")


def toggle_shade(event=None):
    global is_shaded, saved_height
    w = root.winfo_width()
    x, y = root.winfo_x(), root.winfo_y()
    if not is_shaded:
        saved_height = root.winfo_height()
        is_shaded = True
        root.geometry(f"{w}x{28 + BORDER * 2}+{x}+{y}")
    else:
        is_shaded = False
        root.geometry(f"{w}x{saved_height}+{x}+{y}")


def update_font(delta):
    global font_size
    font_size = max(8, min(28, font_size + delta))
    textbox.configure(font=("sans-serif", font_size))


def on_mousewheel_zoom(event):
    if event.state & 0x4:
        if getattr(event, "num", None) == 4 or getattr(event, "delta", 0) > 0:
            update_font(1)
        elif getattr(event, "num", None) == 5 or getattr(event, "delta", 0) < 0:
            update_font(-1)
        return "break"


def update_status():
    content = textbox.get("1.0", "end-1c")
    chars = len(content)
    words = len(content.split())
    status_label.configure(text=f"{words} words  |  {chars} chars")


def apply_checkbox_tags():
    textbox.tag_remove("todo_done", "1.0", "end")
    lines = textbox.get("1.0", "end-1c").split("\n")
    for i, line in enumerate(lines, start=1):
        if "[✓]" in line or "[x]" in line.lower():
            textbox.tag_add("todo_done", f"{i}.0", f"{i}.end")


def on_text_click(event):
    force_keyboard()
    index = textbox.index(f"@{event.x},{event.y}")
    line_num = index.split(".")[0]
    line_text = textbox.get(f"{line_num}.0", f"{line_num}.end")
    col = int(index.split(".")[1])

    for marker, replacement in [("[ ]", "[✓]"), ("[✓]", "[ ]"), ("[x]", "[ ]"), ("[X]", "[ ]")]:
        pos = line_text.find(marker)
        if pos != -1 and pos <= col <= pos + len(marker):
            textbox.delete(f"{line_num}.{pos}", f"{line_num}.{pos + len(marker)}")
            textbox.insert(f"{line_num}.{pos}", replacement)
            mark_dirty()
            apply_checkbox_tags()
            return "break"


def insert_datetime_if_needed():
    content = textbox.get("1.0", "end-1c")
    if ".Log/DateTime" in content:
        formatted_date = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
        cursor_pos = textbox.index("insert")
        new_content = content.replace(".Log/DateTime", formatted_date)
        textbox.delete("1.0", "end")
        textbox.insert("1.0", new_content)
        textbox.mark_set("insert", cursor_pos)


def mark_dirty():
    if active_tab and not active_tab["dirty"]:
        active_tab["dirty"] = True
        refresh_tab_styles()


def on_key_release(event=None):
    if event and event.keysym in ("Control_L", "Control_R", "Shift_L", "Shift_R", "Alt_L", "Alt_R"):
        return
    insert_datetime_if_needed()
    if active_tab:
        current = textbox.get("1.0", "end-1c")
        if current != active_tab["content"]:
            mark_dirty()
    apply_checkbox_tags()
    update_status()
    if find_visible:
        run_find()


def save_tab(tab, silent=False):
    if not tab:
        return
    if tab is active_tab:
        insert_datetime_if_needed()
        tab["content"] = textbox.get("1.0", "end-1c")
    with open(tab["file"], "w", encoding="utf-8") as file:
        file.write(tab["content"])
    tab["dirty"] = False
    refresh_tab_styles()
    if not silent:
        save_btn.configure(text="Saved!")
        root.after(1000, lambda: save_btn.configure(text="Save"))


def save_active(event=None):
    save_tab(active_tab, silent=False)


def save_all_and_exit(event=None):
    for t in tabs:
        save_tab(t, silent=True)
    root.destroy()


def select_tab(tab):
    global active_tab
    if active_tab and active_tab in tabs and active_tab is not tab:
        active_tab["content"] = textbox.get("1.0", "end-1c")
        save_tab(active_tab, silent=True)

    active_tab = tab
    refresh_tab_styles()

    textbox.delete("1.0", "end")
    textbox.insert("1.0", tab["content"])
    textbox.edit_reset()
    apply_checkbox_tags()
    update_status()
    if find_visible:
        run_find()
    textbox.focus_set()


def close_tab(tab):
    save_tab(tab, silent=True)
    if len(tabs) == 1:
        tab["content"] = ""
        tab["dirty"] = False
        textbox.delete("1.0", "end")
        refresh_tab_styles()
        update_status()
        return

    idx = tabs.index(tab)
    tab["frame"].destroy()
    tabs.remove(tab)

    if active_tab is tab:
        next_tab = tabs[max(0, idx - 1)]
        select_tab(next_tab)


def start_rename_tab(tab):
    th = current_theme()
    entry = tk.Entry(
        tab["frame"],
        font=("sans-serif", 9),
        width=max(8, len(tab["title"]) + 2),
        bg=th["bg"],
        fg=th["fg"],
        insertbackground=th["fg"],
        bd=1,
        relief="solid",
    )
    entry.insert(0, tab["title"])
    entry.select_range(0, "end")
    tab["label"].pack_forget()
    tab["close"].pack_forget()
    entry.pack(side="left", padx=2)
    entry.focus_set()

    def finish_rename(event=None):
        new_title = entry.get().strip()
        entry.destroy()
        tab["label"].pack(side="left", padx=(2, 4))
        tab["close"].pack(side="left", padx=(0, 2))
        if new_title and new_title != tab["title"]:
            safe_name = re.sub(r'[\\/*?:"<>|]', "_", new_title)
            new_file = f"note_{safe_name}.txt"
            if os.path.exists(tab["file"]) and not os.path.exists(new_file):
                try:
                    os.rename(tab["file"], new_file)
                except OSError:
                    pass
            tab["title"] = new_title
            tab["file"] = new_file
            save_tab(tab, silent=True)
        refresh_tab_styles()
        textbox.focus_set()

    entry.bind("<Return>", finish_rename)
    entry.bind("<FocusOut>", finish_rename)
    entry.bind("<Escape>", lambda e: (entry.destroy(), tab["label"].pack(side="left", padx=(2, 4)), tab["close"].pack(side="left", padx=(0, 2))))


def new_tab(file_path=None, title=None):
    global tab_counter
    tab_counter += 1

    if title is None:
        title = f"Note {tab_counter}"
    if file_path is None:
        file_path = f"note_{tab_counter}.txt"

    content = ""
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as file:
            content = file.read()

    th = current_theme()
    tab_frame = tk.Frame(tab_bar, bg=th["tab_inactive"], padx=4, pady=2)
    tab_frame.pack(side="left", padx=(2, 0), pady=(2, 0))

    tab_label = tk.Label(
        tab_frame,
        text=title,
        bg=th["tab_inactive"],
        fg=th["muted"],
        font=("sans-serif", 9),
        cursor="hand2",
    )
    tab_label.pack(side="left", padx=(2, 4))

    tab_close = tk.Label(
        tab_frame,
        text="×",
        bg=th["tab_inactive"],
        fg=th["muted"],
        font=("sans-serif", 9, "bold"),
        cursor="hand2",
    )
    tab_close.pack(side="left", padx=(0, 2))

    tab_data = {
        "title": title,
        "file": file_path,
        "content": content,
        "dirty": False,
        "frame": tab_frame,
        "label": tab_label,
        "close": tab_close,
    }

    tab_frame.bind("<Button-1>", lambda e, t=tab_data: select_tab(t))
    tab_label.bind("<Button-1>", lambda e, t=tab_data: select_tab(t))
    tab_label.bind("<Double-Button-1>", lambda e, t=tab_data: start_rename_tab(t))
    tab_close.bind("<Button-1>", lambda e, t=tab_data: close_tab(t))

    tabs.append(tab_data)
    select_tab(tab_data)


def toggle_find(event=None):
    global find_visible
    if find_visible:
        find_visible = False
        textbox.tag_remove("search_hit", "1.0", "end")
        find_bar.pack_forget()
        textbox.focus_set()
    else:
        find_visible = True
        find_bar.pack(fill="x", side="bottom", before=status_bar)
        find_entry.focus_set()
        find_entry.select_range(0, "end")
        run_find()


def run_find(event=None):
    textbox.tag_remove("search_hit", "1.0", "end")
    query = find_entry.get()
    if not query:
        return
    start = "1.0"
    while True:
        pos = textbox.search(query, start, stopindex="end", nocase=True)
        if not pos:
            break
        end = f"{pos}+{len(query)}c"
        textbox.tag_add("search_hit", pos, end)
        start = end


def find_next(event=None):
    query = find_entry.get()
    if not query:
        return
    start = textbox.index("insert + 1c")
    pos = textbox.search(query, start, stopindex="end", nocase=True)
    if not pos:
        pos = textbox.search(query, "1.0", stopindex="end", nocase=True)
    if pos:
        textbox.mark_set("insert", pos)
        textbox.see(pos)


root = tk.Tk()
root.geometry("380x360")
root.overrideredirect(True)
root.attributes("-topmost", True)
root.configure(bg=current_theme()["border"])

x11 = None
display = None
if sys.platform.startswith("linux"):
    try:
        x11 = ctypes.cdll.LoadLibrary("libX11.so.6")
        display = x11.XOpenDisplay(None)
    except Exception:
        pass


def force_keyboard(event=None):
    root.focus_force()
    textbox.focus_set()
    if x11 and display:
        try:
            x11.XSetInputFocus(display, root.winfo_id(), 1, 0)
            x11.XFlush(display)
        except Exception:
            pass


resize_state = {"edge": "", "x": 0, "y": 0, "w": 0, "h": 0, "wx": 0, "wy": 0}


def detect_edge(event):
    x = event.x_root - root.winfo_rootx()
    y = event.y_root - root.winfo_rooty()
    w = root.winfo_width()
    h = root.winfo_height()

    edge = ""
    if y < BORDER:
        edge += "n"
    elif y > h - BORDER:
        edge += "s"
    if x < BORDER:
        edge += "w"
    elif x > w - BORDER:
        edge += "e"
    return edge


CURSORS = {
    "n": "top_side",
    "s": "bottom_side",
    "e": "right_side",
    "w": "left_side",
    "nw": "top_left_corner",
    "ne": "top_right_corner",
    "sw": "bottom_left_corner",
    "se": "bottom_right_corner",
}


def on_border_hover(event):
    if event.widget is root:
        edge = detect_edge(event)
        root.config(cursor=CURSORS.get(edge, ""))


def start_border_resize(event):
    if event.widget is not root or is_shaded:
        return
    edge = detect_edge(event)
    if not edge:
        return
    resize_state.update(
        {
            "edge": edge,
            "x": event.x_root,
            "y": event.y_root,
            "w": root.winfo_width(),
            "h": root.winfo_height(),
            "wx": root.winfo_x(),
            "wy": root.winfo_y(),
        }
    )


def do_border_resize(event):
    edge = resize_state["edge"]
    if not edge:
        return

    dx = event.x_root - resize_state["x"]
    dy = event.y_root - resize_state["y"]
    w, h = resize_state["w"], resize_state["h"]
    wx, wy = resize_state["wx"], resize_state["wy"]

    if "e" in edge:
        w = max(MIN_W, w + dx)
    if "s" in edge:
        h = max(MIN_H, h + dy)
    if "w" in edge:
        new_w = max(MIN_W, w - dx)
        wx += w - new_w
        w = new_w
    if "n" in edge:
        new_h = max(MIN_H, h - dy)
        wy += h - new_h
        h = new_h

    root.geometry(f"{w}x{h}+{wx}+{wy}")


def stop_border_resize(event):
    resize_state["edge"] = ""


root.bind("<Motion>", on_border_hover)
root.bind("<Button-1>", start_border_resize)
root.bind("<B1-Motion>", do_border_resize)
root.bind("<ButtonRelease-1>", stop_border_resize)


def start_move(event):
    force_keyboard()
    root.start_x = event.x_root
    root.start_y = event.y_root
    root.win_x = root.winfo_x()
    root.win_y = root.winfo_y()


def do_move(event):
    x = root.win_x + (event.x_root - root.start_x)
    y = root.win_y + (event.y_root - root.start_y)
    root.geometry(f"+{x}+{y}")


main_frame = tk.Frame(root, bg=current_theme()["bg"], bd=0, highlightthickness=0)
main_frame.pack(fill="both", expand=True, padx=BORDER, pady=BORDER)

top_bar = tk.Frame(main_frame, bg=current_theme()["bar"], height=28)
top_bar.pack(fill="x", side="top")
top_bar.pack_propagate(False)
top_bar.bind("<Button-1>", start_move)
top_bar.bind("<B1-Motion>", do_move)
top_bar.bind("<Double-Button-1>", toggle_shade)

title_label = tk.Label(
    top_bar,
    text="Notes - Note 1",
    bg=current_theme()["bar"],
    fg=current_theme()["muted"],
    font=("sans-serif", 9),
)
title_label.pack(side="left", padx=8)
title_label.bind("<Button-1>", start_move)
title_label.bind("<B1-Motion>", do_move)
title_label.bind("<Double-Button-1>", toggle_shade)

top_buttons = []


def make_flat_button(parent, text, command, group=top_buttons, padx=6):
    btn = tk.Label(
        parent,
        text=text,
        bg=current_theme()["bar"],
        fg=current_theme()["muted"],
        font=("sans-serif", 9),
        padx=padx,
        pady=4,
        cursor="hand2",
    )
    btn.bind("<Enter>", lambda e: btn.config(bg=current_theme()["hover"]))
    btn.bind("<Leave>", lambda e: btn.config(bg=current_theme()["bar"]))
    btn.bind("<Button-1>", lambda e: command())
    group.append(btn)
    return btn


close_btn = make_flat_button(top_bar, "✕", save_all_and_exit)
close_btn.pack(side="right", padx=(0, 2))

save_btn = make_flat_button(top_bar, "Save", save_active)
save_btn.pack(side="right", padx=(0, 1))

new_tab_btn = make_flat_button(top_bar, "+", new_tab)
new_tab_btn.pack(side="right", padx=(0, 1))

pin_btn = make_flat_button(top_bar, "📌", toggle_pin, padx=4)
pin_btn.pack(side="right", padx=(0, 1))

opacity_btn = make_flat_button(top_bar, "100%", cycle_opacity, padx=4)
opacity_btn.pack(side="right", padx=(0, 1))

theme_btn = make_flat_button(top_bar, "●", cycle_theme, padx=4)
theme_btn.pack(side="right", padx=(0, 1))

tab_bar = tk.Frame(main_frame, bg=current_theme()["bar"], height=24)
tab_bar.pack(fill="x", side="top")
tab_bar.pack_propagate(False)

status_bar = tk.Frame(main_frame, bg=current_theme()["bar"], height=20)
status_bar.pack(fill="x", side="bottom")
status_bar.pack_propagate(False)

status_label = tk.Label(
    status_bar,
    text="0 words  |  0 chars",
    bg=current_theme()["bar"],
    fg=current_theme()["muted"],
    font=("sans-serif", 8),
)
status_label.pack(side="right", padx=8)

find_bar = tk.Frame(main_frame, bg=current_theme()["bar"], height=26)
find_bar.pack_propagate(False)

find_entry = tk.Entry(
    find_bar,
    bg=current_theme()["bg"],
    fg=current_theme()["fg"],
    insertbackground=current_theme()["fg"],
    bd=0,
    font=("sans-serif", 9),
)
find_entry.pack(side="left", fill="x", expand=True, padx=(6, 4), pady=3)
find_entry.bind("<KeyRelease>", run_find)
find_entry.bind("<Return>", find_next)
find_entry.bind("<Escape>", toggle_find)

find_buttons = []
find_next_btn = make_flat_button(find_bar, "Next", find_next, group=find_buttons, padx=6)
find_next_btn.pack(side="left", padx=2)
find_close_btn = make_flat_button(find_bar, "✕", toggle_find, group=find_buttons, padx=6)
find_close_btn.pack(side="left", padx=(0, 4))

textbox = tk.Text(
    main_frame,
    bg=current_theme()["bg"],
    fg=current_theme()["fg"],
    insertbackground=current_theme()["fg"],
    selectbackground=current_theme()["bar"],
    selectforeground=current_theme()["fg"],
    bd=0,
    highlightthickness=0,
    font=("sans-serif", font_size),
    wrap="word",
    undo=True,
)
textbox.pack(fill="both", expand=True, padx=6, pady=6)
textbox.bind("<Button-1>", on_text_click)
textbox.bind("<KeyRelease>", on_key_release)
textbox.bind("<Control-MouseWheel>", on_mousewheel_zoom)
textbox.bind("<Control-Button-4>", on_mousewheel_zoom)
textbox.bind("<Control-Button-5>", on_mousewheel_zoom)

root.bind("<Control-s>", save_active)
root.bind("<Control-t>", lambda e: new_tab())
root.bind("<Control-f>", toggle_find)
root.bind("<Control-plus>", lambda e: update_font(1))
root.bind("<Control-equal>", lambda e: update_font(1))
root.bind("<Control-minus>", lambda e: update_font(-1))

existing_notes = sorted(glob.glob("note_*.txt"))
if os.path.exists("text.txt") and "text.txt" not in existing_notes:
    existing_notes.insert(0, "text.txt")

if existing_notes:
    for path in existing_notes:
        base = os.path.splitext(os.path.basename(path))[0]
        label_name = "Note 1" if base == "text" else base.replace("note_", "").replace("_", " ")
        new_tab(file_path=path, title=label_name)
else:
    new_tab(file_path="note_1.txt", title="Note 1")

apply_theme()
root.mainloop()