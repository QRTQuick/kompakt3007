"""Widget construction for the simulator window."""

import tkinter as tk
from tkinter import ttk

from .theme import AMBER, BG, CYAN, GREEN, MUTED, PANEL


class LayoutMixin:
    def _build(self):
        shell = ttk.Frame(self.root, padding=18)
        shell.pack(fill="both", expand=True)
        header = ttk.Frame(shell)
        header.pack(fill="x", pady=(0, 14))
        ttk.Label(header, text="FLIGHT DYNAMICS LAB", foreground=CYAN).pack(anchor="w")
        ttk.Label(header, text="Boeing 737-800 · Training approximation", style="Title.TLabel").pack(anchor="w", pady=(3, 2))
        ttk.Label(header, text="Educational point-mass model · Not validated for engineering or real-world flight", foreground=AMBER).pack(anchor="w")

        dashboard = ttk.Frame(shell)
        dashboard.pack(fill="x", pady=(0, 12))
        self.cards = {}
        for title, key in (("ALTITUDE", "altitude"), ("TRUE AIRSPEED", "speed"),
                           ("VERTICAL SPEED", "vs"), ("HEADING", "heading")):
            card = ttk.Frame(dashboard, style="Panel.TFrame", padding=13)
            card.pack(side="left", fill="x", expand=True, padx=(0, 8))
            ttk.Label(card, text=title, style="Muted.TLabel").pack(anchor="w")
            value = ttk.Label(card, text="—", style="Value.TLabel")
            value.pack(anchor="w", pady=(7, 0))
            self.cards[key] = value

        body = ttk.Frame(shell)
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body, style="Panel.TFrame", padding=14)
        left.pack(side="left", fill="y", padx=(0, 12))
        left.configure(width=390)
        left.pack_propagate(False)
        ttk.Label(left, text="ENGINE & SIMULATION", style="Panel.TLabel", font=("TkDefaultFont", 11, "bold")).pack(anchor="w")
        self.engine_label = ttk.Label(left, text="ENGINE OFF", style="Panel.TLabel", foreground=MUTED, font=("TkDefaultFont", 16, "bold"))
        self.engine_label.pack(anchor="w", pady=(13, 4))
        self.vibration_label = ttk.Label(left, text="Vibration · 0%", style="Panel.TLabel")
        self.vibration_label.pack(anchor="w", pady=(7, 4))
        self.vibration_bar = ttk.Progressbar(left, maximum=100, style="Horizontal.TProgressbar")
        self.vibration_bar.pack(fill="x", pady=(0, 11))
        buttons = ttk.Frame(left, style="Panel.TFrame")
        buttons.pack(fill="x", pady=(0, 8))
        ttk.Button(buttons, text="Start engine", style="Primary.TButton", command=self.start_engine).pack(fill="x", pady=3)
        ttk.Button(buttons, text="Stop engine", command=self.stop_engine).pack(fill="x", pady=3)
        side_engines = ttk.Frame(left, style="Panel.TFrame")
        side_engines.pack(fill="x", pady=(0, 3))
        ttk.Button(side_engines, text="Left engine", command=lambda: self.toggle_engine("left")).pack(side="left", fill="x", expand=True, padx=(0, 3))
        ttk.Button(side_engines, text="Right engine", command=lambda: self.toggle_engine("right")).pack(side="left", fill="x", expand=True, padx=(3, 0))
        self.engine_sides_label = ttk.Label(left, text="Left OFF · Right OFF", style="Muted.TLabel")
        self.engine_sides_label.pack(anchor="w", pady=(0, 4))
        self.run_button = ttk.Button(buttons, text="▶  Run simulation", command=self.toggle_run)
        self.run_button.pack(fill="x", pady=3)
        self.sound_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(left, text="Engine audio", variable=self.sound_var, command=self.toggle_sound).pack(anchor="w", pady=(5, 2))
        self.output_label = ttk.Label(left, text=self.effects.status(), style="Muted.TLabel", wraplength=345)
        self.output_label.pack(anchor="w", pady=(2, 12))
        self.voice_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(left, text="Spoken callouts", variable=self.voice_var, command=self.toggle_voice).pack(anchor="w", pady=(0, 3))
        voice_row = ttk.Frame(left, style="Panel.TFrame")
        voice_row.pack(fill="x", pady=(0, 4))
        self.voice_status = ttk.Label(voice_row, text=self.voice.status(), style="Muted.TLabel", wraplength=265)
        self.voice_status.pack(side="left", fill="x", expand=True)
        ttk.Button(voice_row, text="Test voice", command=self.test_voice).pack(side="right", padx=(4, 0))
        self.autopilot_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(left, text="Autopilot · heading, altitude and speed hold",
                        variable=self.autopilot_var, command=self.toggle_autopilot).pack(anchor="w", pady=(2, 5))
        ttk.Separator(left).pack(fill="x", pady=7)
        ttk.Label(left, text="FLIGHT FORCES", style="Panel.TLabel", font=("TkDefaultFont", 11, "bold")).pack(anchor="w", pady=(5, 7))
        self.force_labels = {}
        for key, title in (("lift", "Lift"), ("drag", "Drag"), ("weight", "Weight"), ("thrust", "Thrust"), ("stall", "Stall reference")):
            row = ttk.Frame(left, style="Panel.TFrame")
            row.pack(fill="x", pady=3)
            ttk.Label(row, text=title, style="Muted.TLabel").pack(side="left")
            label = ttk.Label(row, text="—", style="Panel.TLabel")
            label.pack(side="right")
            self.force_labels[key] = label
        self.warning = ttk.Label(left, text="", style="Panel.TLabel", wraplength=345)
        self.warning.pack(anchor="w", pady=(10, 0))

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True)
        self.notebook = ttk.Notebook(right)
        self.notebook.pack(fill="both", expand=True)
        flight = ttk.Frame(self.notebook, padding=15)
        config = ttk.Frame(self.notebook, padding=15)
        environment = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(flight, text="Flight controls")
        self.notebook.add(config, text="Configuration")
        self.notebook.add(environment, text="Environment")
        self._fields(flight, [("Throttle (%)", "throttle", "55"), ("Airspeed (m/s)", "speed", "0"),
                              ("Altitude (m)", "altitude", "0"), ("Heading (deg)", "heading", "0"),
                              ("Pitch (deg)", "pitch", "2"), ("Bank (deg)", "bank", "0"),
                              ("Angle of attack (deg)", "aoa", "4")], 2)
        ttk.Button(flight, text="Apply flight controls", style="Primary.TButton", command=self.apply_controls).grid(row=4, column=0, columnspan=4, sticky="ew", pady=(16, 8))
        ttk.Label(flight, text="QUICK ADJUST", foreground=CYAN).grid(row=5, column=0, columnspan=4, sticky="w", pady=(10, 1))
        ttk.Label(flight, text="Throttle", foreground=MUTED).grid(row=6, column=0, sticky="w", pady=3)
        ttk.Scale(flight, from_=0, to=100, variable=self.values["throttle"][0], command=self._quick_throttle).grid(row=6, column=1, columnspan=3, sticky="ew", padx=(5, 12))
        ttk.Label(flight, text="Airspeed (m/s)", foreground=MUTED).grid(row=7, column=0, sticky="w", pady=3)
        ttk.Scale(flight, from_=0, to=260, variable=self.values["speed"][0], command=self._quick_speed).grid(row=7, column=1, columnspan=3, sticky="ew", padx=(5, 12))
        for row, label, key, low, high, callback in (
            (8, "Pitch (deg)", "pitch", -15, 20, self._quick_pitch),
            (9, "Bank (deg)", "bank", -45, 45, self._quick_bank),
            (10, "AoA (deg)", "aoa", -5, 25, self._quick_aoa),
        ):
            ttk.Label(flight, text=label, foreground=MUTED).grid(row=row, column=0, sticky="w", pady=3)
            ttk.Scale(flight, from_=low, to=high, variable=self.values[key][0], command=callback).grid(row=row, column=1, columnspan=3, sticky="ew", padx=(5, 12))
        self._fields(config, [("Flaps (deg)", "flaps", "0"), ("Spoilers (%)", "spoilers", "0"),
                              ("Mass (kg)", "mass", "65000"), ("Landing gear", "gear", "UP")], 2)
        ttk.Button(config, text="Apply configuration", style="Primary.TButton", command=self.apply_controls).grid(row=2, column=0, columnspan=4, sticky="ew", pady=(16, 8))
        # Replace gear input with a constrained selector.
        gear_entry = self.values["gear"][1]
        gear_entry.destroy()
        gear = ttk.Combobox(config, textvariable=self.values["gear"][0], values=("UP", "DOWN"), state="readonly", width=16)
        gear.grid(row=1, column=3, sticky="ew", padx=(5, 12), pady=6)
        self.values["gear"] = (self.values["gear"][0], gear)
        ttk.Label(config, text="QUICK ADJUST", foreground=CYAN).grid(row=3, column=0, columnspan=4, sticky="w", pady=(10, 1))
        for row, label, key, low, high, callback in (
            (4, "Flaps (deg)", "flaps", 0, 40, self._quick_flaps),
            (5, "Spoilers (%)", "spoilers", 0, 100, self._quick_spoilers),
            (6, "Mass (kg)", "mass", 30000, 85000, self._quick_mass),
        ):
            ttk.Label(config, text=label, foreground=MUTED).grid(row=row, column=0, sticky="w", pady=3)
            ttk.Scale(config, from_=low, to=high, variable=self.values[key][0], command=callback).grid(row=row, column=1, columnspan=3, sticky="ew", padx=(5, 12))
        self._fields(environment, [("Wind speed (m/s)", "wind", "0"), ("Wind from (deg)", "wind_dir", "0"),
                                  ("Wind shear (m/s per 100 m)", "windshear", "0"), ("Temperature offset (°C)", "temp", "0"),
                                  ("Pressure altitude offset (m)", "pressure", "0")], 2)
        ttk.Button(environment, text="Apply environment", style="Primary.TButton", command=self.apply_controls).grid(row=3, column=0, columnspan=4, sticky="ew", pady=(16, 8))
        ttk.Label(environment, text="QUICK ADJUST", foreground=CYAN).grid(row=4, column=0, columnspan=4, sticky="w", pady=(10, 1))
        for row, label, key, low, high, callback in (
            (5, "Wind speed (m/s)", "wind", 0, 80, self._quick_wind),
            (6, "Wind shear", "windshear", -20, 20, self._quick_windshear),
            (7, "Temperature offset (°C)", "temp", -40, 50, self._quick_temp),
            (8, "Pressure altitude offset (m)", "pressure", -3000, 3000, self._quick_pressure),
        ):
            ttk.Label(environment, text=label, foreground=MUTED).grid(row=row, column=0, sticky="w", pady=3)
            ttk.Scale(environment, from_=low, to=high, variable=self.values[key][0], command=callback).grid(row=row, column=1, columnspan=3, sticky="ew", padx=(5, 12))

        footer = ttk.Frame(shell)
        footer.pack(fill="x", pady=(10, 0))
        self.status = ttk.Label(footer, text="Paused · set controls, then run the simulation", foreground=MUTED)
        self.status.pack(side="left")
        ttk.Button(footer, text="3D flight path", command=lambda: self.open_plot("path")).pack(side="right", padx=(6, 0))
        ttk.Button(footer, text="3D flight simulator", command=self.open_flight_view).pack(side="right", padx=(6, 0))
        ttk.Label(footer, text="SI units", foreground=MUTED).pack(side="right")

    def _fields(self, parent, fields, columns):
        for index, (label, key, default) in enumerate(fields):
            row, col = divmod(index, columns)
            base = col * 2
            ttk.Label(parent, text=label).grid(row=row, column=base, sticky="w", padx=(0, 7), pady=7)
            var = tk.StringVar(value=default)
            entry = ttk.Entry(parent, textvariable=var, width=15)
            entry.grid(row=row, column=base + 1, sticky="ew", padx=(0, 15), pady=7)
            parent.columnconfigure(base + 1, weight=1)
            self.values[key] = (var, entry)

