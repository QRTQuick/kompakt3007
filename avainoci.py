"""Avionics-style command and status helpers for the training simulator."""


def help_text():
    return """Aircraft and environment commands:
  show                         Full state, forces and warnings
  throttle PERCENT             Set thrust lever (0-100)
  engine start|stop            Start or shut down the engine
  sound on|off                 Enable/disable engine audio
  speed MPS                     Set true airspeed (0-260 m/s)
  altitude METERS               Set pressure altitude
  heading DEGREES               Heading clockwise from north
  pitch DEGREES                 Flight-path command (-15 to 20)
  bank DEGREES                  Bank angle (-45 to 45)
  aoa DEGREES                    Angle of attack (-5 to 25)
  flaps DEGREES                 Flap setting (0-40)
  gear up|down                  Landing gear configuration
  spoilers PERCENT              Spoiler deployment (0-100)
  wind SPEED_MPS DIRECTION_FROM Wind speed and direction wind comes from
  windshear MPS_PER_100M      Wind speed change with altitude (-20 to 20)
  mass KG                       Aircraft mass (30000-85000)
  atmosphere TEMP_OFFSET_C PA_OFFSET_M  Weather/pressure scenario offsets
  advance SECONDS               Run real-time physics in steps, max 30 seconds
  help | quit

Units are SI unless stated. This educational point-mass model is not validated
for aircraft design, certification, operational decisions, or real flight.
"""


def snapshot(plane, colors=None):
    color = colors.paint if colors else lambda value, code: str(value)
    engine_status = colors.engine(plane.engine_running, plane.engine_starting) if colors else (
        "STARTING" if plane.engine_starting else "RUNNING" if plane.engine_running else "OFF")
    d = plane.last
    lines = [
        color(f"Aircraft: {plane.model}", "1;36"),
        f"Sim time: {plane.time_s:.1f} s | Position: east {plane.x:.0f} m, north {plane.y:.0f} m",
        f"Altitude: {plane.altitude:.0f} m | TAS: {plane.speed:.1f} m/s | Heading: {plane.heading:.1f} deg",
        f"Pitch: {plane.pitch:.1f} deg | Bank: {plane.bank:.1f} deg | AoA: {plane.aoa:.1f} deg",
        f"Throttle: {plane.throttle * 100:.0f}% | Flaps: {plane.flaps:.0f} deg | Gear: {'DOWN' if plane.gear_down else 'UP'} | Spoilers: {plane.spoilers:.0f}%",
        f"Engine: {engine_status} | Vibration level: {colors.level(plane.vibration) if colors else f'{plane.vibration:.2f}' }",
        f"Wind: {plane.wind_speed:.1f} m/s from {plane.wind_direction:.0f} deg | shear {plane.wind_shear:+.1f} m/s per 100 m",
    ]
    if d:
        lines += [
            color(f"Forces: lift {d['lift_n'] / 1000:.1f} kN | drag {d['drag_n'] / 1000:.1f} kN | weight {d['weight_n'] / 1000:.1f} kN | thrust {d['thrust_n'] / 1000:.1f} kN", "36"),
            f"Air data: density {d['density']:.3f} kg/m3 | q {d['dynamic_pressure'] / 1000:.2f} kPa | CL {d['cl']:.2f} | CD {d['cd']:.3f} | load {d['load_factor']:.2f} g | VS {d['vertical_speed']:.1f} m/s",
            f"Local wind used for ground track: {d['local_wind']:.1f} m/s",
        ]
        margin = plane.speed - d['stall_speed']
        lines.append(f"Approx. stall cue: reference {d['stall_speed']:.1f} m/s, margin {margin:+.1f} m/s")
        if margin < 5:
            lines.append(color("WARNING: Near/below estimated stall reference in this simplified model.", "1;31"))
    return "\n".join(lines)
