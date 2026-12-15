"""Editable configuration for the generic twin-engine narrow-body test aircraft.

The baseline is intentionally generic and is not a representation of certified
Boeing performance data. Units throughout the model are SI.
"""

from dataclasses import dataclass
import math


@dataclass
class AircraftDesign:
    name: str = "UUZZUU T-01 Research Twin"
    wing_area_m2: float = 124.6
    wingspan_m: float = 35.8
    mean_chord_m: float = 4.0
    empty_mass_kg: float = 42000.0
    payload_mass_kg: float = 10000.0
    fuel_capacity_kg: float = 20000.0
    max_thrust_each_n: float = 121000.0
    cd0: float = 0.022
    induced_drag_k: float = 0.045
    cl0: float = 0.20
    cl_alpha_per_rad: float = 5.2
    cl_max: float = 1.50
    stall_alpha_deg: float = 15.0
    cy_beta_per_rad: float = -0.72
    roll_moment_beta: float = -0.08
    roll_damping: float = -0.48
    roll_aileron: float = 0.12
    pitch_moment_alpha: float = -0.72
    pitch_damping: float = -8.0
    pitch_elevator: float = 1.10
    yaw_moment_beta: float = 0.16
    yaw_damping: float = -0.24
    yaw_rudder: float = 0.14
    inertia_x_kgm2: float = 5.0e6
    inertia_y_kgm2: float = 9.0e6
    inertia_z_kgm2: float = 1.3e7
    engine_y_m: float = 8.0
    max_flap_deg: float = 40.0
    max_gear_drag_coefficient: float = 0.025
    rolling_friction: float = 0.018

    def validate(self):
        positive = (
            self.wing_area_m2, self.wingspan_m, self.mean_chord_m,
            self.empty_mass_kg, self.fuel_capacity_kg,
            self.max_thrust_each_n, self.cl_max,
            self.inertia_x_kgm2, self.inertia_y_kgm2, self.inertia_z_kgm2,
        )
        if not all(math.isfinite(value) and value > 0 for value in positive):
            raise ValueError("aircraft geometry, mass, thrust and inertia values must be positive and finite")
        if self.payload_mass_kg < 0 or not math.isfinite(self.payload_mass_kg):
            raise ValueError("payload mass must be non-negative and finite")
        if not 0 < self.max_flap_deg <= 60:
            raise ValueError("maximum flap deflection must be between 0 and 60 degrees")
