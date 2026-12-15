"""Optional Matplotlib plot for the aircraft's 3D ground track."""

import tkinter as tk
from tkinter import messagebox

from .theme import AMBER, BG, CYAN, MUTED, PANEL, TEXT


class PlotMixin:
    def open_plot(self, kind="path"):
        existing = self.plot_windows.get("path")
        if existing and existing["window"].winfo_exists():
            existing["window"].lift()
            return
        try:
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            from matplotlib.figure import Figure
        except ImportError as error:
            messagebox.showerror("Matplotlib required", f"Install matplotlib to open the path plot.\n{error}", parent=self.root)
            return

        window = tk.Toplevel(self.root)
        window.title("Live 3D flight path")
        window.geometry("860x680")
        window.configure(bg=BG)
        figure = Figure(figsize=(8, 5.7), dpi=100, facecolor=BG)
        axis = figure.add_subplot(111, projection="3d", facecolor=BG)
        axis.tick_params(colors=MUTED)
        axis.xaxis.label.set_color(TEXT)
        axis.yaxis.label.set_color(TEXT)
        axis.zaxis.label.set_color(TEXT)
        axis.title.set_color(TEXT)
        for pane in (axis.xaxis.pane, axis.yaxis.pane, axis.zaxis.pane):
            pane.set_facecolor((0.07, 0.12, 0.19, 1))
        axis.set_title("Aircraft ground track and altitude")
        axis.set_xlabel("East (m)")
        axis.set_ylabel("North (m)")
        axis.set_zlabel("Altitude (m)")
        track, = axis.plot([], [], [], color=CYAN, linewidth=2, label="flight path")
        marker, = axis.plot([], [], [], marker="o", color=AMBER, markersize=6, label="aircraft")
        axis.legend(facecolor=PANEL, labelcolor=TEXT)
        canvas = FigureCanvasTkAgg(figure, master=window)
        canvas.get_tk_widget().pack(fill="both", expand=True)
        self.plot_windows["path"] = {
            "window": window, "axis": axis, "canvas": canvas,
            "track": track, "marker": marker,
        }
        window.protocol("WM_DELETE_WINDOW", lambda: self._close_plot(window))
        self._refresh_plots()

    def _close_plot(self, window):
        self.plot_windows.pop("path", None)
        window.destroy()

    def _refresh_plots(self):
        data = self.plot_windows.get("path")
        if not data:
            return
        if not data["window"].winfo_exists():
            self.plot_windows.pop("path", None)
            return
        plane = self.plane
        east = [point[0] for point in self.path]
        north = [point[1] for point in self.path]
        height = [point[2] for point in self.path]
        data["track"].set_data(east, north)
        data["track"].set_3d_properties(height)
        data["marker"].set_data([plane.x], [plane.y])
        data["marker"].set_3d_properties([plane.altitude])
        data["axis"].set_xlim(min(east + [plane.x]) - 100, max(east + [plane.x]) + 100)
        data["axis"].set_ylim(min(north + [plane.y]) - 100, max(north + [plane.y]) + 100)
        data["axis"].set_zlim(0, max(100, max(height + [plane.altitude]) + 100))
        data["canvas"].draw_idle()
