"""Simple experimental heading, altitude, speed and phase autopilot."""

from dataclasses import replace
import math

import numpy as np


class Autopilot:
    MODES = ("OFF", "CRUISE", "TAKEOFF", "LANDING")

    def __init__(self):
        self.mode = "OFF"
        self.target_heading_deg = 0.0
        self.target_altitude_m = 0.0
        self.target_speed_mps = 0.0
        self.base_throttle = 0.0

    @property
    def active(self):
        return self.mode != "OFF"

    def engage(self, mode, telemetry, controls):
        mode = mode.upper()
        if mode not in self.MODES[1:]:
            raise ValueError(f"unknown autopilot mode: {mode}")
        self.mode = mode
        self.target_heading_deg = telemetry["heading_deg"]
        self.target_altitude_m = telemetry["altitude_m"]
        self.target_speed_mps = max(telemetry["tas_mps"], 0.0)
        self.base_throttle = controls.throttle
        if mode == "TAKEOFF":
            self.target_altitude_m += 1500.0
            self.target_speed_mps = telemetry.get("rotation_speed_mps", 75.0)
        elif mode == "LANDING":
            self.target_altitude_m = 0.0
            self.target_speed_mps = 72.0

    def disengage(self):
        self.mode = "OFF"

    def command(self, telemetry, controls):
        """Return a controlled copy, leaving the manual pilot inputs intact."""
        if not self.active:
            return controls
        result = replace(controls)
        heading_error = (self.target_heading_deg - telemetry["heading_deg"] + 180.0) % 360.0 - 180.0
        roll_target = float(np.clip(heading_error * 0.45 - telemetry["roll_deg"] * 0.15,
                                    -25.0, 25.0))
        result.aileron = float(np.clip((roll_target - telemetry["roll_deg"]) * 0.055,
                                       -0.75, 0.75))
        result.rudder = float(np.clip(-telemetry["yaw_rate_dps"] * 0.025, -0.35, 0.35))

        altitude_error = self.target_altitude_m - telemetry["altitude_m"]
        vertical_speed = telemetry["vertical_speed_mps"]
        if self.mode == "TAKEOFF":
            result.throttle = 1.0
            result.flaps_deg = max(result.flaps_deg, 10.0)
            result.gear_down = telemetry["altitude_m"] < 30.0
            desired_pitch = (
                0.0
                if telemetry["tas_mps"] < self.target_speed_mps * 0.95
                else 8.0
            )
        elif self.mode == "LANDING":
            result.gear_down = True
            result.flaps_deg = max(result.flaps_deg, 30.0)
            desired_vertical_speed = -3.0 if telemetry["altitude_m"] > 15 else -0.8
            desired_pitch = float(np.clip(-2.0 + (desired_vertical_speed - vertical_speed) * 1.3,
                                          -8.0, 8.0))
        else:
            desired_pitch = float(np.clip(altitude_error * 0.0025 - vertical_speed * 0.8,
                                          -8.0, 8.0))

        pitch_error = desired_pitch - telemetry["pitch_deg"]
        result.elevator = float(np.clip(pitch_error * 0.07 - telemetry["pitch_rate_dps"] * 0.025,
                                        -0.75, 0.75))
        if self.mode != "TAKEOFF":
            speed_error = self.target_speed_mps - telemetry["tas_mps"]
            result.throttle = float(np.clip(self.base_throttle + speed_error * 0.018, 0.08, 1.0))
        if self.mode == "TAKEOFF" and telemetry["altitude_m"] > 300.0:
            result.flaps_deg = max(0.0, result.flaps_deg - 2.0)
        return result
