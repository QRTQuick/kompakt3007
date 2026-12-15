"""Ursina real-time cockpit-free research simulation and pilot controls."""

import math
import subprocess
import sys
from pathlib import Path

from ursina import (
    AmbientLight, Button, DirectionalLight, Entity, Sky, Text, Ursina,
    Vec3, application, camera, color, held_keys, scene, time, window,
)

from .aircraft_model import build_test_aircraft
from .autopilot import Autopilot
from .config import AircraftDesign
from .experiment import ExperimentLogger
from .physics import FlightDynamics, PilotControls

WORLD_SCALE = 0.02  # render units per metre; physics remain in SI metres.


class FlightScene(Entity):
    def __init__(self, app):
        super().__init__()
        self.app = app
        window.title = "UUZZUU Sim AeroEngine | T-01 Digital Twin"
        window.size = (1440, 900)
        window.color = color.hex("#0B1320")
        self.design = AircraftDesign()
        self.dynamics = FlightDynamics(self.design)
        self.controls = PilotControls(throttle=0.66, gear_down=True)
        self.autopilot = Autopilot()
        self.logger = ExperimentLogger()
        self.log_clock = 0.0
        self.hud_clock = 0.0
        self.paused = False
        self.brakes_latched = False
        self.spoilers_latched = False
        self.flap_detents = [0.0, 5.0, 15.0, 30.0, 40.0]
        self.flap_index = 0

        Sky()
        self.ground = Entity(model="plane", scale=(500, 1, 500), position=(0, -0.12, 0),
                             color=color.hex("#2B4739"), texture="grass", texture_scale=(80, 80))
        self.runway = Entity(model="plane", scale=(1.15, 1, 110), position=(0, -0.035, 45),
                             color=color.hex("#3A4148"), texture="white_cube", texture_scale=(1, 30))
        self.runway_stripes = [
            Entity(model="cube", scale=(0.06, 0.012, 1.0), position=(0, -0.015, z),
                   color=color.hex("#E6E9DE")) for z in range(2, 100, 4)
        ]
        self.aircraft = build_test_aircraft()
        self.aircraft.position = (0, 0.04, 0)
        self.aircraft.scale = 0.32
        DirectionalLight(y=3, z=-2, rotation=(45, -35, 0), color=color.hex("#F0F4FF"))
        AmbientLight(color=color.hex("#697891"))
        scene.fog_color = color.hex("#94B6CC")
        scene.fog_density = (0, 250)

        self.title = Text("UUZZUU SIM AEROENGINE  /  T-01 DIGITAL TWIN",
                          position=(-0.86, 0.46), scale=1.0, color=color.hex("#4BDDE5"),
                          background=True)
        self.telemetry_text = Text("", position=(-0.86, 0.39), scale=0.78,
                                   color=color.hex("#ECF3FA"), background=True)
        self.controls_text = Text(
            "W/S pitch  ·  A/D roll  ·  Q/E yaw\n"
            "T/G throttle  ·  F flaps  ·  L gear  ·  B brakes  ·  X spoilers\n"
            "1/2 toggle engines  ·  H cruise AP  ·  O takeoff AP  ·  I landing AP  ·  P AP off\n"
            "SPACE pause  ·  R reset  ·  M Matplotlib report",
            position=(-0.86, -0.36), scale=0.66, color=color.hex("#CBD8E4"),
            background=True,
        )
        self.status_text = Text(f"CSV experiment: {self.logger.path}",
                                position=(-0.86, -0.46), scale=0.57,
                                color=color.hex("#81A4B8"), background=True)
        Button(text="PLOT DATA", position=(0.70, -0.45), scale=(0.20, 0.065),
               color=color.hex("#008294"), on_click=self.open_plot)
        Button(text="QUIT", position=(0.87, 0.46), scale=(0.12, 0.055),
               color=color.hex("#783540"), on_click=self.shutdown)
        camera.position = (0, 4, -14)
        camera.look_at(self.aircraft.position + Vec3(0, 0.5, 4))
        self._update_hud()

    def input(self, key):
        if key == "f":
            self.flap_index = (self.flap_index + 1) % len(self.flap_detents)
            self.controls.flaps_deg = self.flap_detents[self.flap_index]
        elif key == "l":
            self.controls.gear_down = not self.controls.gear_down
        elif key == "b":
            self.brakes_latched = not self.brakes_latched
            self.controls.brakes = 1.0 if self.brakes_latched else 0.0
        elif key == "x":
            self.spoilers_latched = not self.spoilers_latched
            self.controls.spoilers = 0.75 if self.spoilers_latched else 0.0
        elif key == "1":
            self.controls.left_engine_on = not self.controls.left_engine_on
        elif key == "2":
            self.controls.right_engine_on = not self.controls.right_engine_on
        elif key == "h":
            if self.autopilot.active:
                self.autopilot.disengage()
            else:
                self.autopilot.engage("CRUISE", self.dynamics.telemetry(), self.controls)
        elif key == "o":
            self.autopilot.engage("TAKEOFF", self.dynamics.telemetry(), self.controls)
        elif key == "i":
            self.autopilot.engage("LANDING", self.dynamics.telemetry(), self.controls)
        elif key == "p":
            self.autopilot.disengage()
        elif key == "space":
            self.paused = not self.paused
        elif key == "r":
            self.reset_simulation()
        elif key == "m":
            self.open_plot()
        elif key == "escape":
            self.shutdown()

    def update(self):
        dt = min(max(float(time.dt), 0.0), 0.05)
        if not self.paused and dt > 0:
            self.controls.elevator = float(held_keys["w"] - held_keys["s"]) * 0.65
            self.controls.aileron = float(held_keys["d"] - held_keys["a"]) * 0.65
            self.controls.rudder = float(held_keys["e"] - held_keys["q"]) * 0.45
            self.controls.throttle = float(max(0.0, min(1.0,
                self.controls.throttle + (held_keys["t"] - held_keys["g"]) * 0.30 * dt)))
            telemetry = self.dynamics.telemetry()
            effective_controls = self.autopilot.command(telemetry, self.controls)
            self.dynamics.advance(dt, effective_controls)
            self.log_clock += dt
            if self.log_clock >= 0.2:
                self.logger.record(self.dynamics.telemetry(), effective_controls, self.autopilot.mode)
                self.log_clock = 0.0
        self._position_aircraft()
        self.hud_clock += dt
        if self.hud_clock >= 0.1:
            self._update_hud()
            self.hud_clock = 0.0

    def _position_aircraft(self):
        state = self.dynamics.state
        north, east, _down = state[0:3]
        roll, pitch, yaw = state[6:9]
        self.aircraft.position = Vec3(east * WORLD_SCALE,
                                      self.dynamics.altitude_m * WORLD_SCALE + 0.04,
                                      north * WORLD_SCALE)
        self.aircraft.rotation = Vec3(-math.degrees(pitch), math.degrees(yaw), -math.degrees(roll))
        desired_camera = self.aircraft.position - self.aircraft.forward * 12 + Vec3(0, 4, 0)
        camera.position = camera.position + (desired_camera - camera.position) * min(1.0, time.dt * 2.4)
        camera.look_at(self.aircraft.position + self.aircraft.forward * 3 + Vec3(0, 0.5, 0))

    def _update_hud(self):
        t = self.dynamics.telemetry()
        d = self.dynamics.last
        stable = (abs(t["roll_deg"]) < 20 and t["tas_mps"] > 1
                  and d["tas_mps"] > 1 and self.dynamics.fuel_kg > 0)
        phase = "PAUSED" if self.paused else "STABLE FLIGHT" if stable else "GROUND / TRANSIENT"
        self.telemetry_text.text = (
            f"TIME  {t['time_s']:7.1f} s     PHASE  {phase}\n"
            f"TAS   {t['tas_mps']:7.1f} m/s  ({t['tas_knots']:5.0f} kt)     ALT  {t['altitude_m']:8.1f} m\n"
            f"HDG   {t['heading_deg']:07.2f}°       ROLL {t['roll_deg']:+7.2f}°  PITCH {t['pitch_deg']:+7.2f}°\n"
            f"LIFT  {d['lift_n']:9.0f} N       DRAG {d['drag_n']:9.0f} N  THRUST {d['thrust_n']:9.0f} N\n"
            f"WEIGHT {d['weight_n']:8.0f} N       LOAD {d['load_factor_g']:5.2f} g  FUEL {t['fuel_fraction'] * 100:5.1f}%\n"
            f"ENGINES L {d['engine_n1_left'] * 100:5.1f}% / {int(self.controls.left_engine_on)}   "
            f"R {d['engine_n1_right'] * 100:5.1f}% / {int(self.controls.right_engine_on)}\n"
            f"WIND  {self.dynamics.wind_speed_mps:.1f} m/s from {self.dynamics.wind_from_deg:03.0f}°   "
            f"FLAPS {self.controls.flaps_deg:.0f}°   GEAR {'DOWN' if self.controls.gear_down else 'UP'}\n"
            f"AUTOPILOT  {self.autopilot.mode}"
        )
        self.status_text.text = f"CSV experiment: {self.logger.path}"

    def open_plot(self):
        plotter = Path(__file__).with_name("plot_telemetry.py")
        subprocess.Popen([sys.executable, str(plotter), str(self.logger.path)])

    def reset_simulation(self):
        self.logger.close()
        self.dynamics = FlightDynamics(self.design)
        self.controls = PilotControls(throttle=0.66, gear_down=True)
        self.autopilot = Autopilot()
        self.logger = ExperimentLogger()
        self.flap_index = 0
        self.paused = False

    def shutdown(self):
        self.logger.close()
        self.app.userExit()


def main():
    app = Ursina(title="UUZZUU Sim AeroEngine | T-01 Digital Twin", borderless=False)
    FlightScene(app)
    app.run()
