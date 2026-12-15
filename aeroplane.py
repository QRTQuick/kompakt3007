"""Educational, point-mass aircraft model for the 737-800 training scenario.

This is a transparent approximation, not a Boeing performance model or flight
training device. Aircraft parameters are representative and user-editable.
"""

from dataclasses import dataclass
from math import atan2, cos, degrees, isfinite, radians, sin, sqrt

G = 9.80665
R_AIR = 287.05


def atmosphere(altitude_m):
    """ISA troposphere approximation: temperature K, density kg/m^3, pressure Pa."""
    h = max(-500.0, min(11000.0, altitude_m))
    temp = 288.15 - 0.0065 * h
    pressure = 101325.0 * (temp / 288.15) ** 5.25588
    return temp, pressure / (R_AIR * temp), pressure


@dataclass
class AircraftConfig:
    model: str = "Boeing 737-800 (training approximation)"
    mass_kg: float = 65000.0
    wing_area_m2: float = 124.6
    span_m: float = 35.8
    max_thrust_n: float = 240000.0
    cd0: float = 0.022
    induced_drag_k: float = 0.045
    cl_max: float = 1.5
    max_flap_deg: float = 40.0


class Airplane:
    def __init__(self, model=None, capacity=189):
        self.config = AircraftConfig()
        if model:
            self.config.model = model
        self.model = self.config.model
        self.capacity = capacity
        self.x = self.y = 0.0
        self.altitude = 0.0
        self.speed = 0.0  # start on the runway
        self.heading = 0.0  # degrees clockwise from north
        self.pitch = 2.0    # degrees, used as a simple flight-path command
        self.vertical_speed = 0.0
        self.bank = 0.0
        self.throttle = 0.55
        self.engines = {"left": "off", "right": "off"}
        self.engine_start_elapsed = {"left": 0.0, "right": 0.0}
        self.autopilot = False
        self.autopilot_heading = self.heading
        self.autopilot_altitude = self.altitude
        self.autopilot_speed = self.speed
        self.vibration = 0.0
        self.flaps = 0.0
        self.gear_down = False
        self.spoilers = 0.0
        self.wind_speed = 0.0
        self.wind_direction = 0.0  # direction wind is coming FROM
        self.wind_shear = 0.0  # m/s wind-speed change per 100 m altitude
        self.wind_reference_altitude = self.altitude
        self.temperature_offset = 0.0
        self.pressure_altitude_offset = 0.0
        self.aoa = 4.0
        self.time_s = 0.0
        self.last = {}

    def set_throttle(self, value):
        self.throttle = self._bounded(value, 0, 1, "throttle")

    @property
    def engine_running(self):
        return any(state == "running" for state in self.engines.values())

    @property
    def engine_starting(self):
        return any(state == "starting" for state in self.engines.values())

    @property
    def active_engine_count(self):
        return sum(state != "off" for state in self.engines.values())

    @property
    def active_engine_side(self):
        sides = [side for side, state in self.engines.items() if state != "off"]
        return sides[0] if len(sides) == 1 else None

    def set_autopilot(self, enabled):
        self.autopilot = bool(enabled)
        if self.autopilot:
            self.autopilot_heading = self.heading
            self.autopilot_altitude = self.altitude
            _, density, _ = atmosphere(self.altitude + self.pressure_altitude_offset)
            stall_speed = sqrt(2 * self.config.mass_kg * G /
                               (density * self.config.wing_area_m2 * self.config.cl_max))
            # Once airborne, protect a low speed by commanding a modest margin
            # above the estimated stall speed. On the runway, hold current speed.
            self.autopilot_speed = (max(self.speed, stall_speed * 1.3)
                                    if self.altitude > 2 or self.speed > 25 else self.speed)

    def start_engine(self, side="both"):
        sides = ("left", "right") if side == "both" else (side,)
        if any(s not in self.engines for s in sides):
            raise ValueError("engine must be left, right, or both")
        if all(self.engines[s] != "off" for s in sides):
            raise ValueError(f"{side} engine is already running or starting")
        for s in sides:
            if self.engines[s] == "off":
                self.engines[s] = "starting"
                self.engine_start_elapsed[s] = 0.0

    def stop_engine(self, side="both"):
        sides = ("left", "right") if side == "both" else (side,)
        if any(s not in self.engines for s in sides):
            raise ValueError("engine must be left, right, or both")
        if all(self.engines[s] == "off" for s in sides):
            raise ValueError(f"{side} engine is already off")
        for s in sides:
            self.engines[s] = "off"
            self.engine_start_elapsed[s] = 0.0
        if not self.engine_running and not self.engine_starting:
            self.vibration = 0.0

    def set_heading(self, value):
        self.heading = self._finite(value, "heading") % 360

    def set_pitch(self, value):
        self.pitch = self._bounded(value, -15, 20, "pitch")

    def set_bank(self, value):
        self.bank = self._bounded(value, -45, 45, "bank")

    def set_speed(self, value):
        self.speed = self._bounded(value, 0, 260, "airspeed")

    def set_altitude(self, value):
        self.altitude = self._bounded(value, -100, 15000, "altitude")

    def set_wind(self, speed, direction):
        self.wind_speed = self._bounded(speed, 0, 80, "wind speed")
        self.wind_direction = self._finite(direction, "wind direction") % 360

    def set_wind_shear(self, value):
        self.wind_shear = self._bounded(value, -20, 20, "wind shear")

    def set_flaps(self, value):
        self.flaps = self._bounded(value, 0, self.config.max_flap_deg, "flaps")

    def set_spoilers(self, value):
        self.spoilers = self._bounded(value, 0, 100, "spoilers")

    def set_mass(self, value):
        self.config.mass_kg = self._bounded(value, 30000, 85000, "mass")

    def set_aoa(self, value):
        self.aoa = self._bounded(value, -5, 25, "angle of attack")

    @staticmethod
    def _finite(value, name):
        value = float(value)
        if not isfinite(value):
            raise ValueError(f"{name} must be finite")
        return value

    @classmethod
    def _bounded(cls, value, low, high, name):
        value = cls._finite(value, name)
        if not low <= value <= high:
            raise ValueError(f"{name} must be between {low:g} and {high:g}")
        return value

    def advance(self, seconds):
        seconds = self._bounded(seconds, 0.000001, 30, "step duration")
        cfg = self.config
        if self.autopilot:
            heading_error = (self.autopilot_heading - self.heading + 180) % 360 - 180
            bank_target = max(-25.0, min(25.0, heading_error * 0.45))
            altitude_error = self.autopilot_altitude - self.altitude
            pitch_target = max(-8.0, min(10.0,
                altitude_error * 0.012 - self.vertical_speed * 0.12))
            self.bank += max(-8.0 * seconds, min(8.0 * seconds, bank_target - self.bank))
            self.pitch += max(-3.0 * seconds, min(3.0 * seconds, pitch_target - self.pitch))
            speed_error = self.autopilot_speed - self.speed
            throttle_target = max(0.0, min(1.0, self.throttle + speed_error * 0.006))
            self.throttle += max(-0.25 * seconds, min(0.25 * seconds,
                                                        throttle_target - self.throttle))
        for side in self.engines:
            if self.engines[side] == "starting":
                self.engine_start_elapsed[side] += seconds
                if self.engine_start_elapsed[side] >= 5.0:
                    self.engines[side] = "running"
        startup_levels = [0.18 + 0.62 * min(1.0, t / 5.0)
                          for side, t in self.engine_start_elapsed.items()
                          if self.engines[side] == "starting"]
        self.vibration = max(startup_levels, default=(0.12 + 0.38 * self.throttle if self.engine_running else 0.0))
        _, rho, _ = atmosphere(self.altitude + self.pressure_altitude_offset)
        rho *= max(0.5, min(1.5, 288.15 / (288.15 + self.temperature_offset)))
        q = 0.5 * rho * self.speed ** 2
        flap_fraction = self.flaps / cfg.max_flap_deg
        weight = cfg.mass_kg * G
        running_fraction = sum(0.5 for state in self.engines.values() if state == "running")
        thrust = cfg.max_thrust_n * running_fraction * self.throttle * max(0.45, rho / 1.225)
        gamma = atan2(self.vertical_speed, max(self.speed, 1.0))
        effective_aoa = self.aoa + self.pitch - degrees(gamma)
        cl = max(-0.3, min(cfg.cl_max, 0.22 + 0.095 * effective_aoa + 0.45 * flap_fraction))
        cd = cfg.cd0 + cfg.induced_drag_k * cl * cl + 0.012 * flap_fraction
        cd += 0.08 * (self.gear_down) + 0.06 * self.spoilers / 100
        lift = q * cfg.wing_area_m2 * cl
        drag = q * cfg.wing_area_m2 * cd
        net = thrust - drag
        accel = max(-5.0, min(3.0, net / cfg.mass_kg - G * sin(gamma)))
        self.speed = max(0.0, min(260.0, self.speed + accel * seconds))
        # Coordinated-turn approximation: bank controls heading rate.
        turn_rate = G * __import__('math').tan(radians(self.bank)) / max(self.speed, 30)
        self.heading = (self.heading + turn_rate * seconds * 180 / __import__('math').pi) % 360
        # Lift, bank and gravity determine vertical acceleration; pitch changes
        # AoA, while the integrated vertical speed determines the flight path.
        vertical_accel = max(-5.0, min(5.0, (lift * cos(radians(self.bank)) - weight) / cfg.mass_kg))
        if self.altitude <= 0 and vertical_accel < 0:
            self.vertical_speed = 0.0
        else:
            self.vertical_speed = max(-45.0, min(45.0, self.vertical_speed + vertical_accel * seconds))
        self.altitude = max(0.0, self.altitude + self.vertical_speed * seconds)
        if self.altitude == 0.0 and self.vertical_speed < 0:
            self.vertical_speed = 0.0
        vs = self.vertical_speed
        # Wind vector: from-direction converted to downwind ground velocity.
        wind_to = radians((self.wind_direction + 180) % 360)
        local_wind = max(0.0, min(100.0, self.wind_speed + self.wind_shear *
                                  (self.altitude - self.wind_reference_altitude) / 100))
        heading = radians(self.heading)
        self.x += (self.speed * sin(heading) + local_wind * sin(wind_to)) * seconds
        self.y += (self.speed * cos(heading) + local_wind * cos(wind_to)) * seconds
        self.time_s += seconds
        stall_speed = sqrt(max(1, 2 * weight / (rho * cfg.wing_area_m2 * cfg.cl_max)))
        self.last = dict(density=rho, dynamic_pressure=q, lift_n=lift, drag_n=drag,
                         weight_n=weight, thrust_n=thrust, cl=cl, cd=cd,
                         vertical_speed=vs, acceleration=accel,
                         stall_speed=stall_speed, load_factor=lift / weight,
                         local_wind=local_wind, effective_aoa=effective_aoa,
                         vertical_acceleration=vertical_accel)
        return self.last

    def get_model(self):
        return self.model

    def get_capacity(self):
        return self.capacity
