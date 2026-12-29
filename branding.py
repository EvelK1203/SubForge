"""Local artwork shared by the SubForge Windows launchers."""
from pathlib import Path


def window_logo(root):
    import tkinter as tk
    try:
        image = tk.PhotoImage(master=root, file=str(
            Path(__file__).with_name("assets") / "subforge-icon.png"))
        root.iconphoto(True, image)
    except (tk.TclError, OSError):
        return {}
    root.subforge_icon = image
    return dict(image=image, compound="left", padx=10)
