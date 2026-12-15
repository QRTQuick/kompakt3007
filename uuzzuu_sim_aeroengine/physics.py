"""SI-unit 6-DOF rigid-body flight dynamics for the UUZZUU T-01.

Body axes are x-forward, y-right, z-down. Earth axes use local north, east,
down. The aerodynamic coefficients are documented engineering approximations,
not manufacturer or certification data.
"""

from dataclasses import dataclass
import math

import numpy as np
from scipy.spatial.transform import Rotation

from .config import AircraftDesign

G = 9.80665
R_AIR = 287.05
RHO0 = 1.225
KNOTS_PER_MPS = 1.9438444924


def isa_atmosphere(altitude_m, temperature_offset_c=0.0):
    """Return (temperature K, pressure Pa, density kg/m^3), ISA layers."""
    altitude = max(-500.0, min(20000.0, float(altitude_m)))
    if altitude <= 11000.0:
        temperature = 288.15 - 0.0065 * altitude
        pressure = 101325.0 * (temperature / 288.15) ** 5.2558797
    else:
        temperature = 216.65
        p11 = 22632.06
        pressure = p11 * math.exp(-G * (altitude - 11000.0) / (R_AIR * temperature))
    temperature += temperature_offset_c
    density = pressure / (R_AIR * temperature)
    return temperature, pressure, density


@dataclass
class PilotControls:
    throttle: float = 0.0
    elevator: float = 0.0
    aileron: float = 0.0
    rudder: float = 0.0
    flaps_deg: float = 0.0
    spoilers: float = 0.0
    gear_down: bool = True
    brakes: float = 0.0
    left_engine_on: bool = True
    right_engine_on: bool = True

    def bounded(self):
        self.throttle = float(np.clip(self.throttle, 0.0, 1.0))
        self.elevator = float(np.clip(self.elevator, -1.0, 1.0))
        self.aileron = float(np.clip(self.aileron, -1.0, 1.0))
        self.rudder = float(np.clip(self.rudder, -1.0, 1.0))
        self.flaps_deg = float(max(0.0, self.flaps_deg))
        self.spoilers = float(np.clip(self.spoilers, 0.0, 1.0))
        self.brakes = float(np.clip(self.brakes, 0.0, 1.0))
        return self


class FlightDynamics:
    """12-state 6-DOF model with fixed-step RK4 numerical integration."""

    # State order: north/east/down, body u/v/w, roll/pitch/yaw, p/q/r.
    def __init__(self, design=None, integration_step_s=0.02):
        self.design = design or AircraftDesign()
        self.design.validate()
        self.integration_step_s = float(integration_step_s)
        self.state = np.zeros(12, dtype=float)
        self.fuel_kg = self.design.fuel_capacity_kg
        self.engine_n1 = np.zeros(2, dtype=float)
        self.time_s = 0.0
        self.temperature_offset_c = 0.0
        self.wind_speed_mps = 0.0
        self.wind_from_deg = 270.0
        self.wind_shear_mps_per_100m = 0.0
        self.wind_reference_altitude_m = 0.0
        self.last: dict = {}
        self.history: list[dict] = []
        _force, _moments, self.last = self._aerodynamic_forces(
            self.state, PilotControls()
        )

    @property
    def altitude_m(self):
        return max(0.0, -float(self.state[2]))

    @property
    def north_m(self):
        return float(self.state[0])

    @property
    def east_m(self):
        return float(self.state[1])

    @property
    def tas_mps(self):
        return float(np.linalg.norm(self.state[3:6]))

    @property
    def heading_deg(self):
        return math.degrees(self.state[8]) % 360.0

    @property
    def fuel_fraction(self):
        return max(0.0, self.fuel_kg / self.design.fuel_capacity_kg)

    @property
    def mass_kg(self):
        return self.design.empty_mass_kg + self.design.payload_mass_kg + self.fuel_kg

    def set_wind(self, speed_mps, direction_from_deg, shear_mps_per_100m=0.0):
        values = (speed_mps, direction_from_deg, shear_mps_per_100m)
        if not all(math.isfinite(float(v)) for v in values):
            raise ValueError("wind inputs must be finite")
        if not 0 <= speed_mps <= 100:
            raise ValueError("wind speed must be between 0 and 100 m/s")
        if not -30 <= shear_mps_per_100m <= 30:
            raise ValueError("wind shear must be between -30 and 30 m/s per 100 m")
        self.wind_speed_mps = float(speed_mps)
        self.wind_from_deg = float(direction_from_deg) % 360
        self.wind_shear_mps_per_100m = float(shear_mps_per_100m)
        self.wind_reference_altitude_m = self.altitude_m

    def _wind_ned(self, altitude_m):
        speed = max(0.0, min(120.0, self.wind_speed_mps + self.wind_shear_mps_per_100m *
                             (altitude_m - self.wind_reference_altitude_m) / 100.0))
        to = math.radians((self.wind_from_deg + 180.0) % 360.0)
        return np.array([speed * math.cos(to), speed * math.sin(to), 0.0])

    def _rotation(self, state):
        roll, pitch, yaw = state[6:9]
        return Rotation.from_euler("ZYX", [yaw, pitch, roll])

    def _aerodynamic_forces(self, state, controls):
        d = self.design
        altitude = max(0.0, -state[2])
        temp, pressure, rho = isa_atmosphere(altitude, self.temperature_offset_c)
        rotation = self._rotation(state)
        wind_ned = self._wind_ned(altitude)
        wind_body = rotation.inv().apply(wind_ned)
        air_body = state[3:6] - wind_body
        speed = max(float(np.linalg.norm(air_body)), 0.1)
        u_air, v_air, w_air = air_body
        alpha = math.atan2(w_air, max(abs(u_air), 0.1))
        beta = math.asin(float(np.clip(v_air / speed, -0.99, 0.99)))
        qbar = 0.5 * rho * speed * speed
        flap_ratio = float(np.clip(controls.flaps_deg / d.max_flap_deg, 0.0, 1.0))
        alpha_stall = math.radians(d.stall_alpha_deg)
        cl_linear = d.cl0 + d.cl_alpha_per_rad * alpha + 0.45 * flap_ratio + 0.34 * controls.elevator
        cl = float(np.clip(cl_linear, -0.55, d.cl_max))
        if abs(alpha) > alpha_stall:
            excess = abs(alpha) - alpha_stall
            cl = math.copysign(max(0.15, d.cl_max - 2.5 * excess), alpha)
        flap_drag = 0.012 * controls.flaps_deg + 0.0008 * controls.flaps_deg ** 2
        gear_drag = d.max_gear_drag_coefficient if controls.gear_down else 0.0
        spoiler_drag = 0.10 * controls.spoilers
        stall_drag = 0.8 * max(0.0, abs(alpha) - alpha_stall) ** 2 * 30
        cd = d.cd0 + d.induced_drag_k * cl * cl + flap_drag + gear_drag + spoiler_drag + stall_drag
        cy = d.cy_beta_per_rad * beta + 0.16 * controls.rudder + 0.035 * controls.aileron

        drag_force = -qbar * d.wing_area_m2 * cd * air_body / speed
        lift_n = qbar * d.wing_area_m2 * cl
        lift_direction = np.array([math.sin(alpha), 0.0, -math.cos(alpha)])
        side_force = np.array([0.0, qbar * d.wing_area_m2 * cy, 0.0])
        aero_force = drag_force + lift_n * lift_direction + side_force

        speed_scale = max(speed, 10.0)
        p_hat = state[9] * d.wingspan_m / (2.0 * speed_scale)
        q_hat = state[10] * d.mean_chord_m / (2.0 * speed_scale)
        r_hat = state[11] * d.wingspan_m / (2.0 * speed_scale)
        cl_roll = d.roll_moment_beta * beta + d.roll_damping * p_hat + d.roll_aileron * controls.aileron
        cm_pitch = (d.pitch_moment_alpha * (alpha - math.radians(2.0))
                    + d.pitch_damping * q_hat + d.pitch_elevator * controls.elevator
                    - 0.08 * flap_ratio)
        cn_yaw = d.yaw_moment_beta * beta + d.yaw_damping * r_hat + d.yaw_rudder * controls.rudder
        moments = qbar * d.wing_area_m2 * np.array([
            d.wingspan_m * cl_roll,
            d.mean_chord_m * cm_pitch,
            d.wingspan_m * cn_yaw,
        ])

        thrusts = np.zeros(2)
        engine_commands = (controls.left_engine_on, controls.right_engine_on)
        density_lapse = float(np.clip((rho / RHO0) ** 0.72, 0.18, 1.12))
        for index, on in enumerate(engine_commands):
            if on and self.fuel_kg > 0:
                thrusts[index] = d.max_thrust_each_n * self.engine_n1[index] * density_lapse
        engine_force = np.array([float(thrusts.sum()), 0.0, 0.0])
        # Asymmetric engine thrust produces a yawing moment about body z.
        moments[2] += d.engine_y_m * (thrusts[0] - thrusts[1])
        total_thrust = float(thrusts.sum())
        mass = self.mass_kg
        total_force = aero_force + engine_force

        on_ground = altitude < 1.0
        if on_ground and controls.gear_down:
            rolling = d.rolling_friction * mass * G + controls.brakes * mass * G * 0.85
            if abs(state[3]) > 0.5:
                total_force[0] -= math.copysign(rolling, state[3])
            else:
                total_force[0] -= float(np.clip(total_force[0], -rolling, rolling))

        return total_force, moments, {
            "temperature_k": temp, "pressure_pa": pressure, "density_kgm3": rho,
            "dynamic_pressure_pa": qbar, "tas_mps": speed, "alpha_deg": math.degrees(alpha),
            "beta_deg": math.degrees(beta), "cl": cl, "cd": cd, "cy": cy,
            "lift_n": lift_n, "drag_n": qbar * d.wing_area_m2 * cd,
            "weight_n": mass * G, "thrust_n": total_thrust,
            "left_thrust_n": float(thrusts[0]), "right_thrust_n": float(thrusts[1]),
            "fuel_kg": self.fuel_kg, "mass_kg": mass,
            "load_factor_g": lift_n / max(mass * G, 1.0),
            "engine_n1_left": self.engine_n1[0], "engine_n1_right": self.engine_n1[1],
        }

    def _derivative(self, state, controls):
        d = self.design
        rotation = self._rotation(state)
        velocity_body = state[3:6]
        omega = state[9:12]
        force_body, moment_body, data = self._aerodynamic_forces(state, controls)
        mass = self.mass_kg
        gravity_body = rotation.inv().apply(np.array([0.0, 0.0, G])) * mass
        force_body = force_body + gravity_body
        acceleration_body = force_body / mass - np.cross(omega, velocity_body)

        # Runway reaction cancels downward acceleration until the wing can lift off.
        altitude = -state[2]
        if altitude <= 0.05:
            acceleration_ned = rotation.apply(force_body / mass)
            if acceleration_ned[2] > 0:
                acceleration_ned[2] = 0.0
                acceleration_body = rotation.inv().apply(acceleration_ned) - np.cross(omega, velocity_body)

        inertia = np.diag([d.inertia_x_kgm2, d.inertia_y_kgm2, d.inertia_z_kgm2])
        angular_acceleration = np.linalg.solve(inertia, moment_body - np.cross(omega, inertia @ omega))
        roll, pitch, _yaw = state[6:9]
        cp = math.cos(pitch)
        if abs(cp) < 0.05:
            cp = math.copysign(0.05, cp)
        sr, cr = math.sin(roll), math.cos(roll)
        euler_rate = np.array([
            omega[0] + sr * math.tan(pitch) * omega[1] + cr * math.tan(pitch) * omega[2],
            cr * omega[1] - sr * omega[2],
            (sr * omega[1] + cr * omega[2]) / cp,
        ])
        position_rate = rotation.apply(velocity_body)
        derivative = np.concatenate((position_rate, acceleration_body, euler_rate, angular_acceleration))
        self.last = data
        return derivative

    def advance(self, elapsed_s, controls):
        if not math.isfinite(float(elapsed_s)) or elapsed_s < 0:
            raise ValueError("elapsed time must be a finite non-negative number")
        controls.bounded()
        remaining = min(float(elapsed_s), 0.25)
        while remaining > 1e-9:
            dt = min(self.integration_step_s, remaining)
            targets = np.array([float(controls.left_engine_on), float(controls.right_engine_on)])
            tau = np.where(targets > self.engine_n1, 2.5, 1.4)
            self.engine_n1 += (targets * controls.throttle - self.engine_n1) * (1.0 - np.exp(-dt / tau))
            self.engine_n1 = np.clip(self.engine_n1, 0.0, 1.0)
            fuel_flow = 0.74 * float(self.engine_n1.sum()) * max(0.08, controls.throttle ** 1.15)
            self.fuel_kg = max(0.0, self.fuel_kg - fuel_flow * dt)

            y = self.state
            k1 = self._derivative(y, controls)
            k2 = self._derivative(y + 0.5 * dt * k1, controls)
            k3 = self._derivative(y + 0.5 * dt * k2, controls)
            k4 = self._derivative(y + dt * k3, controls)
            self.state = y + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)
            # Contact clamp: no negative altitude or downward velocity through runway.
            if self.state[2] > 0:
                self.state[2] = 0.0
                rotation = self._rotation(self.state)
                velocity_ned = rotation.apply(self.state[3:6])
                velocity_ned[2] = max(0.0, velocity_ned[2])
                self.state[3:6] = rotation.inv().apply(velocity_ned)
            self.state[6:9] = (self.state[6:9] + math.pi) % (2 * math.pi) - math.pi
            self.time_s += dt
            remaining -= dt
        _force, _moments, data = self._aerodynamic_forces(self.state, controls)
        self.last = data
        return data

    def telemetry(self):
        rotation = self._rotation(self.state)
        velocity_ned = rotation.apply(self.state[3:6])
        _temperature, _pressure, density = isa_atmosphere(
            self.altitude_m, self.temperature_offset_c
        )
        takeoff_flap_ratio = min(10.0, self.design.max_flap_deg) / self.design.max_flap_deg
        takeoff_cl = min(
            self.design.cl_max,
            self.design.cl0
            + self.design.cl_alpha_per_rad * math.radians(8.0)
            + 0.45 * takeoff_flap_ratio,
        )
        rotation_speed = 1.1 * math.sqrt(
            2.0 * self.mass_kg * G
            / (density * self.design.wing_area_m2 * max(takeoff_cl, 0.1))
        )
        return {
            "time_s": self.time_s,
            "north_m": self.north_m,
            "east_m": self.east_m,
            "altitude_m": self.altitude_m,
            "tas_mps": self.tas_mps,
            "tas_knots": self.tas_mps * KNOTS_PER_MPS,
            "heading_deg": self.heading_deg,
            "roll_deg": math.degrees(self.state[6]),
            "pitch_deg": math.degrees(self.state[7]),
            "roll_rate_dps": math.degrees(self.state[9]),
            "pitch_rate_dps": math.degrees(self.state[10]),
            "yaw_rate_dps": math.degrees(self.state[11]),
            "vertical_speed_mps": -float(velocity_ned[2]),
            "rotation_speed_mps": rotation_speed,
            "fuel_kg": self.fuel_kg,
            "fuel_fraction": self.fuel_fraction,
            **self.last,
        }
