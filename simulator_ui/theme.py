"""Theme and reusable palette for the Tkinter desktop interface."""

from tkinter import ttk

BG = "#0b1220"
PANEL = "#111c2e"
PANEL_ALT = "#172438"
TEXT = "#e6edf7"
MUTED = "#91a2ba"
CYAN = "#48d9e8"
GREEN = "#55d69e"
AMBER = "#ffbd5c"
RED = "#ff6678"


class ThemeMixin:
    def _style(self):
        self.root.title("737-800 | Aerodynamics Training Simulator")
        self.root.geometry("1360x900")
        self.root.minsize(1120, 700)
        self.root.configure(bg=BG)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("Alt.TFrame", background=PANEL_ALT)
        style.configure("TLabel", background=BG, foreground=TEXT, font=("TkDefaultFont", 10))
        style.configure("Panel.TLabel", background=PANEL, foreground=TEXT)
        style.configure("Alt.TLabel", background=PANEL_ALT, foreground=TEXT)
        style.configure("Muted.TLabel", background=PANEL, foreground=MUTED)
        style.configure("Title.TLabel", background=BG, foreground=TEXT, font=("TkDefaultFont", 20, "bold"))
        style.configure("Value.TLabel", background=PANEL, foreground=CYAN, font=("TkDefaultFont", 17, "bold"))
        style.configure("TButton", padding=(12, 8), background=PANEL_ALT, foreground=TEXT)
        style.map("TButton", background=[("active", "#243954")])
        style.configure("Primary.TButton", background="#087f91", foreground="white", font=("TkDefaultFont", 10, "bold"))
        style.map("Primary.TButton", background=[("active", "#0ba4b8")])
        style.configure("TEntry", fieldbackground="#0c1727", foreground=TEXT, insertcolor=TEXT, padding=6)
        style.configure("TCombobox", fieldbackground="#0c1727", foreground=TEXT, padding=5)
        style.configure("Horizontal.TProgressbar", troughcolor="#26364b", background=CYAN, thickness=14)
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background=PANEL_ALT, foreground=TEXT, padding=(14, 8))
        style.map("TNotebook.Tab", background=[("selected", "#087f91")])

