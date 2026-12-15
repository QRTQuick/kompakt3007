import math

from uuzzuu_sim_aeroengine.autopilot import Autopilot
from uuzzuu_sim_aeroengine.physics import FlightDynamics, PilotControls


def test_flight_dynamics_initializes_with_force_telemetry():
    simulation = FlightDynamics()

    assert simulation.time_s == 0.0
    assert simulation.telemetry()["density_kgm3"] > 0.0
    assert simulation.telemetry()["weight_n"] > 0.0
    assert simulation.telemetry()["rotation_speed_mps"] > 0.0
    assert all(math.isfinite(value) for value in simulation.state)


def test_flight_dynamics_advances_and_updates_telemetry():
    simulation = FlightDynamics()

    simulation.advance(0.1, PilotControls(throttle=0.5))
    telemetry = simulation.telemetry()

    assert math.isclose(simulation.time_s, 0.1)
    assert telemetry["fuel_kg"] < simulation.design.fuel_capacity_kg
    assert all(math.isfinite(value) for value in simulation.state)


def test_takeoff_autopilot_uses_aircraft_rotation_speed():
    simulation = FlightDynamics()
    controls = PilotControls()
    telemetry = simulation.telemetry()
    autopilot = Autopilot()

    autopilot.engage("TAKEOFF", telemetry, controls)
    controls = autopilot.command(telemetry, controls)

    assert autopilot.target_speed_mps == telemetry["rotation_speed_mps"]
    assert controls.throttle == 1.0
    assert controls.flaps_deg >= 10.0
