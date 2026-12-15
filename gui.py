"""Tkinter desktop interface for the educational aircraft simulator."""

import time
import tkinter as tk
from tkinter import messagebox

from aeroplane import Airplane
from cli_audio import OutputEffects
from simulator_ui.layout import LayoutMixin
from simulator_ui.flight_view import FlightView
from simulator_ui.plots import PlotMixin
from simulator_ui.theme import AMBER, GREEN, MUTED, RED, ThemeMixin
from simulator_ui.voice import VoiceCallouts


class SimulatorGUI(ThemeMixin, LayoutMixin, PlotMixin):
    def __init__(self, root):
        self.root = root
        self.plane = Airplane()
        self.path = [(self.plane.x, self.plane.y, self.plane.altitude)]
        self.effects = OutputEffects()
        self.voice = VoiceCallouts()
        self.plot_windows = {}
        self.flight_view = None
        self.previous_engine_states = self.plane.engines.copy()
        self.alert_latches = set()
        self.sim_running = False
        self.last_tick = time.monotonic()
        self.values = {}
        self._style()
        self._build()
        self.refresh()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(250, self.tick)

    def _value(self, key):
        return float(self.values[key][0].get())

    def _quick_speed(self, value):
        try:
            self.plane.set_speed(float(value))
            self.refresh()
        except ValueError:
            pass

    def _quick_throttle(self, value):
        try:
            self.plane.set_throttle(float(value) / 100)
            self.sync_effects()
        except ValueError:
            pass

    def _quick_control(self, key, value, setter):
        try:
            number = float(value)
            self.values[key][0].set(f"{number:.1f}")
            setter(number)
            self.refresh()
        except (ValueError, tk.TclError):
            pass

    def _quick_pitch(self, value):
        self._quick_control("pitch", value, self.plane.set_pitch)

    def _quick_bank(self, value):
        self._quick_control("bank", value, self.plane.set_bank)

    def _quick_aoa(self, value):
        self._quick_control("aoa", value, self.plane.set_aoa)

    def _quick_flaps(self, value):
        self._quick_control("flaps", value, self.plane.set_flaps)

    def _quick_spoilers(self, value):
        self._quick_control("spoilers", value, self.plane.set_spoilers)

    def _quick_mass(self, value):
        self._quick_control("mass", value, self.plane.set_mass)

    def _quick_wind(self, value):
        self._quick_control("wind", value, lambda speed: self.plane.set_wind(speed, self._value("wind_dir")))

    def _quick_windshear(self, value):
        self._quick_control("windshear", value, self.plane.set_wind_shear)

    def _quick_temp(self, value):
        self._quick_control("temp", value, lambda temp: setattr(self.plane, "temperature_offset", temp))

    def _quick_pressure(self, value):
        self._quick_control("pressure", value, lambda pressure: setattr(self.plane, "pressure_altitude_offset", pressure))

    def toggle_engine(self, side):
        try:
            if self.plane.engines[side] == "off":
                self.plane.start_engine(side)
                self.sim_running = True
                self.run_button.configure(text="Ⅱ  Pause simulation")
                self.voice.say(f"{side} engine starting.")
            else:
                self.plane.stop_engine(side)
            self.sync_effects()
            self.status.configure(text=f"{side.capitalize()} engine {self.plane.engines[side]}", foreground=AMBER)
            self.refresh()
        except ValueError as error:
            messagebox.showinfo("Engine", str(error), parent=self.root)

    def apply_controls(self):
        try:
            p = self.plane
            p.set_throttle(self._value("throttle") / 100)
            p.set_speed(self._value("speed"))
            p.set_altitude(self._value("altitude"))
            p.set_heading(self._value("heading"))
            p.set_pitch(self._value("pitch"))
            p.set_bank(self._value("bank"))
            p.set_aoa(self._value("aoa"))
            p.set_flaps(self._value("flaps"))
            p.set_spoilers(self._value("spoilers"))
            p.set_mass(self._value("mass"))
            p.gear_down = self.values["gear"][0].get() == "DOWN"
            p.set_wind(self._value("wind"), self._value("wind_dir"))
            p.set_wind_shear(self._value("windshear"))
            p.temperature_offset = p._bounded(self._value("temp"), -40, 50, "temperature offset")
            p.pressure_altitude_offset = p._bounded(self._value("pressure"), -3000, 3000, "pressure altitude offset")
            self.sync_effects()
            self.status.configure(text="Controls applied", foreground=GREEN)
            self.refresh()
        except (ValueError, tk.TclError) as error:
            messagebox.showerror("Invalid control input", str(error), parent=self.root)

    def start_engine(self):
        try:
            self.plane.start_engine("both")
            self.sim_running = True
            self.run_button.configure(text="Ⅱ  Pause simulation")
            self.sync_effects()
            self.voice.say("Engines starting.")
            self.status.configure(text="Engine starting · simulation running", foreground=AMBER)
            self.refresh()
        except ValueError as error:
            messagebox.showinfo("Engine", str(error), parent=self.root)

    def stop_engine(self):
        try:
            self.plane.stop_engine("both")
            self.sync_effects()
            self.status.configure(text="Engine off", foreground=MUTED)
            self.refresh()
        except ValueError as error:
            messagebox.showinfo("Engine", str(error), parent=self.root)

    def toggle_run(self):
        self.sim_running = not self.sim_running
        self.run_button.configure(text="Ⅱ  Pause simulation" if self.sim_running else "▶  Run simulation")
        self.last_tick = time.monotonic()
        self.status.configure(text="Simulation running" if self.sim_running else "Simulation paused",
                              foreground=GREEN if self.sim_running else MUTED)

    def toggle_sound(self):
        self.effects.set_enabled(self.sound_var.get())
        self.sync_effects()

    def sync_effects(self):
        plane = self.plane
        self.effects.update(plane.engine_running, plane.engine_starting, plane.vibration,
                            plane.active_engine_count, plane.active_engine_side, plane.throttle)

    def toggle_voice(self):
        self.voice.set_enabled(self.voice_var.get())
        self.refresh()

    def test_voice(self):
        self.voice.test()
        self.refresh()
        self.root.after(1000, self.refresh)

    def toggle_autopilot(self):
        enabled = self.autopilot_var.get()
        self.plane.set_autopilot(enabled)
        self.voice.say("Autopilot engaged. Heading, altitude, and speed hold active." if enabled
                       else "Autopilot disengaged.")
        self.status.configure(text="Autopilot engaged · heading, altitude and speed hold active" if enabled
                              else "Autopilot disengaged", foreground=GREEN if enabled else MUTED)

    def tick(self):
        now = time.monotonic()
        elapsed = max(0.0, now - self.last_tick)
        if self.sim_running and elapsed >= 0.05:
            dt = min(0.5, elapsed)
            self.last_tick = now
            self.plane.advance(dt)
            self.path.append((self.plane.x, self.plane.y, self.plane.altitude))
            self.sync_effects()
            self.refresh()
        elif not self.sim_running:
            self.last_tick = now
        self.root.after(250, self.tick)

    def refresh(self):
        p, d = self.plane, self.plane.last
        self.cards["altitude"].configure(text=f"{p.altitude:,.0f} m")
        self.cards["speed"].configure(text=f"{p.speed:.1f} m/s")
        self.cards["vs"].configure(text=f"{d.get('vertical_speed', 0):+.1f} m/s")
        self.cards["heading"].configure(text=f"{p.heading:03.0f}°")
        if p.engine_starting:
            state, color = "ENGINE STARTING", AMBER
        elif p.engine_running:
            state, color = "ENGINE RUNNING", GREEN
        else:
            state, color = "ENGINE OFF", MUTED
        self.engine_label.configure(text=state, foreground=color)
        left_state = self.plane.engines["left"].upper()
        right_state = self.plane.engines["right"].upper()
        self.engine_sides_label.configure(text=f"Left {left_state} · Right {right_state}")
        self.vibration_label.configure(text=f"Vibration · {p.vibration:.0%}")
        self.vibration_bar["value"] = p.vibration * 100
        if d:
            for key in ("lift", "drag", "weight", "thrust"):
                self.force_labels[key].configure(text=f"{d[key + '_n'] / 1000:,.1f} kN")
            self.force_labels["stall"].configure(text=f"{d['stall_speed']:.1f} m/s")
            margin = p.speed - d["stall_speed"]
            warning = "STALL MARGIN LOW · estimated training cue" if p.altitude > 2 and margin < 5 else ""
            self.warning.configure(text=warning, foreground=RED)
        self._check_voice_alerts()
        self.output_label.configure(text=self.effects.status())
        self.voice_status.configure(text=self.voice.status())
        # Keep the input panel synchronized with live values without changing user's partial edits.
        if self.sim_running:
            for key, value in (("speed", p.speed), ("altitude", p.altitude), ("heading", p.heading)):
                self.values[key][0].set(f"{value:.1f}")
        self._refresh_plots()
        if self.flight_view and self.flight_view.window.winfo_exists():
            self.flight_view.render(p)

    def open_flight_view(self):
        if self.flight_view and self.flight_view.window.winfo_exists():
            self.flight_view.window.lift()
            return
        self.flight_view = FlightView(self.root, self.plane)

    def close(self):
        self.effects.stop()
        self.voice.close()
        self.root.destroy()

    def _check_voice_alerts(self):
        plane, data = self.plane, self.plane.last
        shut_down = [side for side, old_state in self.previous_engine_states.items()
                     if old_state in ("running", "starting") and plane.engines[side] == "off"]
        if plane.altitude > 2 and shut_down:
            if len(shut_down) == 2:
                self.voice.say("Both engines shut down. Glide scenario.")
            else:
                self.voice.say(f"{shut_down[0]} engine shutdown. Single engine scenario.")
        self.previous_engine_states = plane.engines.copy()

        margin = plane.speed - data.get("stall_speed", float("inf"))
        conditions = {
            "bank": abs(plane.bank) >= 30,
            "stall": plane.altitude > 2 and margin < 5,
            "sink": plane.altitude > 30 and plane.vertical_speed < -8,
            "low_altitude": 2 < plane.altitude < 120 and plane.vertical_speed < -1,
            "overspeed": plane.speed > 250,
        }
        phrases = {
            "bank": "Bank angle. Bank angle.",
            "stall": "Stall warning.",
            "sink": "Sink rate.",
            "low_altitude": "Low altitude warning.",
            "overspeed": "Overspeed warning.",
        }
        for alert, active in conditions.items():
            if active and alert not in self.alert_latches:
                self.voice.say(phrases[alert])
                self.alert_latches.add(alert)
        reset_below = {"bank": abs(plane.bank) < 25, "stall": margin > 10,
                       "sink": plane.vertical_speed > -5,
                       "low_altitude": plane.altitude >= 130 or plane.vertical_speed >= 0,
                       "overspeed": plane.speed < 235}
        self.alert_latches = {alert for alert in self.alert_latches if not reset_below.get(alert, False)}


def main():
    root = tk.Tk()
    SimulatorGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
