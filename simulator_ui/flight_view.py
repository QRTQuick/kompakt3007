"""Dependency-free perspective 3D flight scene drawn on a Tk canvas."""

import math
import tkinter as tk

from .theme import AMBER, BG, CYAN, GREEN, MUTED, TEXT


class FlightView:
    """A simple chase-camera view that follows the simulated aircraft."""

    def __init__(self, root, plane):
        self.window = tk.Toplevel(root)
        self.window.title("3D Flight Simulator · Runway to Flight")
        self.window.geometry("1050x700")
        self.window.minsize(700, 480)
        self.canvas = tk.Canvas(self.window, bg="#101c2d", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.status = self.canvas.create_text(18, 18, anchor="nw", fill=TEXT,
                                              font=("TkDefaultFont", 12, "bold"),
                                              tags="hud")
        self.help = self.canvas.create_text(18, 43, anchor="nw", fill=MUTED,
                                            text="Chase camera · follows heading, speed, pitch and altitude",
                                            font=("TkDefaultFont", 9), tags="hud")
        heading = math.radians(plane.heading)
        self.runway_origin = (plane.x, plane.y)
        self.runway_heading = (math.sin(heading), math.cos(heading))
        self.runway_right = (math.cos(heading), -math.sin(heading))
        self.plane = plane
        self.canvas.bind("<Configure>", lambda _event: self.render(self.plane))
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.render(plane)

    def close(self):
        self.window.destroy()

    def render(self, plane):
        if not self.window.winfo_exists():
            return
        self.plane = plane
        canvas = self.canvas
        canvas.delete("scene")
        width = max(1, canvas.winfo_width())
        height = max(1, canvas.winfo_height())
        horizon = int(height * 0.48)
        canvas.create_rectangle(0, 0, width, horizon, fill="#172b44", outline="", tags="scene")
        canvas.create_rectangle(0, horizon, width, height, fill="#263b35", outline="", tags="scene")
        canvas.create_polygon((0, horizon + 38, width * .14, horizon - 5,
                               width * .3, horizon + 24, width * .49, horizon - 18,
                               width * .68, horizon + 20, width * .84, horizon - 8,
                               width, horizon + 25, width, horizon + 75, 0, horizon + 75),
                              fill="#344a4d", outline="", tags="scene")

        hdg = math.radians(plane.heading)
        forward = (math.sin(hdg), math.cos(hdg))
        right = (math.cos(hdg), -math.sin(hdg))
        camera_x = plane.x - forward[0] * 100
        camera_y = plane.y - forward[1] * 100
        camera_z = plane.altitude + 12
        look_down = math.atan2(8, 100)
        focal = min(width, height) * 0.92

        def project(x, y, z):
            dx, dy = x - camera_x, y - camera_y
            depth = dx * forward[0] + dy * forward[1]
            side = dx * right[0] + dy * right[1]
            if depth < 2:
                return None
            vertical = (z - camera_z) * math.cos(look_down) + depth * math.sin(look_down)
            return (width / 2 + side * focal / depth,
                    horizon - vertical * focal / depth)

        def runway_point(across, along):
            ox, oy = self.runway_origin
            return (ox + along * self.runway_heading[0] + across * self.runway_right[0],
                    oy + along * self.runway_heading[1] + across * self.runway_right[1], 0)

        left_near, right_near = runway_point(-22, 0), runway_point(22, 0)
        left_far, right_far = runway_point(-22, 5200), runway_point(22, 5200)
        runway = [project(*point) for point in (left_near, right_near, right_far, left_far)]
        if all(runway):
            canvas.create_polygon(*[coord for point in runway for coord in point],
                                  fill="#4a5055", outline="#9aa2a8", width=2, tags="scene")
        for along in range(0, 5000, 120):
            near = runway_point(0, along)
            far = runway_point(0, min(along + 48, 5200))
            a, b = project(*near), project(*far)
            if a and b:
                canvas.create_line(*a, *b, fill="#e1e5df", width=2, tags="scene")

        def aircraft_point(along, across, up=0):
            bank = math.radians(plane.bank)
            # The wing tip drops with bank; fuselage and tail rise through pitch.
            wing_up = -across * math.sin(bank)
            pitch_up = along * math.sin(math.radians(plane.pitch))
            return (plane.x + along * forward[0] + across * right[0],
                    plane.y + along * forward[1] + across * right[1],
                    plane.altitude + 4 + up + wing_up + pitch_up)

        def draw_shape(points, fill, outline=TEXT):
            projected = [project(*point) for point in points]
            if all(projected):
                canvas.create_polygon(*[coord for point in projected for coord in point],
                                      fill=fill, outline=outline, width=2, tags="scene")

        # Simple low-poly airliner proportions; wing planform, body, tail and engines.
        draw_shape([aircraft_point(15, 0, 0), aircraft_point(-11, -2, 1.3),
                    aircraft_point(-14, 0, 1.3), aircraft_point(-11, 2, 1.3)],
                   "#dce8ee")
        draw_shape([aircraft_point(1, -18), aircraft_point(-5, -18),
                    aircraft_point(-2, 0), aircraft_point(-5, 18), aircraft_point(1, 18),
                    aircraft_point(0, 0)], "#69d6e5")
        draw_shape([aircraft_point(-10, -6, 1), aircraft_point(-13, -6, 1),
                    aircraft_point(-12, 0, 1), aircraft_point(-13, 6, 1),
                    aircraft_point(-10, 6, 1)], "#a8c4d1")
        fin = [project(*aircraft_point(-13, 0, 1)), project(*aircraft_point(-9, 0, 1)),
               project(*aircraft_point(-12, 0, 6))]
        if all(fin):
            canvas.create_polygon(*[coord for point in fin for coord in point],
                                  fill="#52b4c7", outline=TEXT, tags="scene")
        for side in (-1, 1):
            engine = [project(*aircraft_point(-1, side * 9, -2)),
                      project(*aircraft_point(-6, side * 9, -2))]
            if all(engine):
                canvas.create_line(*engine[0], *engine[1], fill=AMBER, width=7,
                                   capstyle="round", tags="scene")

        if plane.altitude > 2:
            phase = "AIRBORNE · CLIMBING" if plane.vertical_speed >= 0 else "AIRBORNE · DESCENDING"
            phase_color = GREEN if plane.vertical_speed >= 0 else AMBER
        else:
            phase, phase_color = "RUNWAY ROLL", AMBER
        canvas.itemconfigure(self.status, text=(
            f"{phase}     ALT {plane.altitude:,.0f} m     TAS {plane.speed:.1f} m/s     "
            f"HDG {plane.heading:03.0f}°     VS {plane.vertical_speed:+.1f} m/s"), fill=phase_color)
        canvas.tag_raise("hud")
