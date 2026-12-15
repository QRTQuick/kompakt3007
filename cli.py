"""Interactive Boeing 737-800 training-model console (educational only)."""

import shlex
import sys

from aeroplane import Airplane
from avainoci import help_text, snapshot
from cli_audio import OutputEffects, vibration_meter
from cli_colors import Colors


def main():
    plane = Airplane()
    colors = Colors()
    sound_enabled = True
    effects = OutputEffects()
    print(colors.paint("=== 737-800 Aerodynamics Training Simulator ===", "1;34"))
    print(colors.paint("Educational point-mass approximation. Not an engineering, certified, or operational tool.", "33"))
    print("Type 'help' for aircraft, wind and control commands.")
    print(f"PC output: {effects.status()}")
    print(snapshot(plane, colors))
    while True:
        try:
            parts = shlex.split(input(colors.paint("\n737> ", "1;32")))
        except EOFError:
            print()
            break
        except ValueError as error:
            print(colors.paint(f"Input error: {error}", "31"))
            continue
        if not parts:
            continue
        cmd, *args = parts
        try:
            if cmd in ("quit", "exit"):
                effects.stop()
                break
            if cmd == "help":
                print(help_text())
            elif cmd == "show":
                print(snapshot(plane, colors))
            elif cmd == "throttle" and len(args) == 1:
                plane.set_throttle(float(args[0]) / 100)
                effects.update(plane.engine_running, plane.engine_starting, plane.vibration,
                               throttle=plane.throttle)
            elif cmd == "engine" and len(args) == 1 and args[0] in ("start", "stop"):
                if args[0] == "start":
                    plane.start_engine()
                    effects.update(False, True, plane.vibration, throttle=plane.throttle)
                    print(colors.paint("Engine start sequence begun (5 simulated seconds).", "33"))
                else:
                    plane.stop_engine()
                    effects.update(False, False, 0, throttle=plane.throttle)
                    print(colors.paint("Engine shut down; vibration stopped.", "90"))
            elif cmd == "sound" and len(args) == 1 and args[0] in ("on", "off"):
                sound_enabled = args[0] == "on"
                effects.set_enabled(sound_enabled)
                effects.update(plane.engine_running, plane.engine_starting, plane.vibration,
                               throttle=plane.throttle)
                print(colors.paint(f"CLI engine audio {'enabled' if sound_enabled else 'disabled'}.", "32" if sound_enabled else "90"))
                print(f"PC output: {effects.status()}")
            elif cmd == "speed" and len(args) == 1:
                plane.set_speed(float(args[0]))
            elif cmd == "altitude" and len(args) == 1:
                plane.set_altitude(float(args[0]))
            elif cmd == "heading" and len(args) == 1:
                plane.set_heading(float(args[0]))
            elif cmd == "pitch" and len(args) == 1:
                plane.set_pitch(float(args[0]))
            elif cmd == "bank" and len(args) == 1:
                plane.set_bank(float(args[0]))
            elif cmd == "aoa" and len(args) == 1:
                plane.set_aoa(float(args[0]))
            elif cmd == "flaps" and len(args) == 1:
                plane.set_flaps(float(args[0]))
            elif cmd == "gear" and len(args) == 1 and args[0] in ("up", "down"):
                plane.gear_down = args[0] == "down"
            elif cmd == "spoilers" and len(args) == 1:
                plane.set_spoilers(float(args[0]))
            elif cmd == "wind" and len(args) == 2:
                plane.set_wind(float(args[0]), float(args[1]))
            elif cmd == "windshear" and len(args) == 1:
                plane.set_wind_shear(float(args[0]))
            elif cmd == "mass" and len(args) == 1:
                plane.set_mass(float(args[0]))
            elif cmd == "atmosphere" and len(args) == 2:
                plane.temperature_offset = plane._bounded(float(args[0]), -40, 50, "temperature offset")
                plane.pressure_altitude_offset = plane._bounded(float(args[1]), -3000, 3000, "pressure altitude offset")
            elif cmd == "advance" and len(args) == 1:
                # Integrate in one-second substeps to make results less step-size sensitive.
                remaining = plane._bounded(float(args[0]), 0.05, 30, "step duration")
                while remaining > 1e-9:
                    dt = min(1.0, remaining)
                    plane.advance(dt)
                    effects.update(plane.engine_running, plane.engine_starting, plane.vibration,
                                   throttle=plane.throttle)
                    if plane.vibration > 0:
                        meter = colors.paint(vibration_meter(plane.vibration), "1;35")
                        print(f"Engine vibration {meter} {plane.vibration:.0%}")
                    remaining -= dt
                print(snapshot(plane, colors))
            else:
                raise ValueError("invalid command or arguments; type 'help'")
            if cmd != "advance" and cmd not in ("show", "help"):
                print(colors.paint("Updated. Type 'show' to inspect calculated forces and warnings.", "32"))
        except (ValueError, OverflowError) as error:
            print(colors.paint(f"Input error: {error}", "31"))


if __name__ == "__main__":
    main()
