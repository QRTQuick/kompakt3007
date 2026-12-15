"""CSV flight-data logger for repeatable engineering experiments."""

import csv
from datetime import datetime, timezone
from pathlib import Path


class ExperimentLogger:
    def __init__(self, root=None):
        self.root = Path(root) if root else Path(__file__).resolve().parent / "runs"
        self.root.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.path = self.root / f"flight_{stamp}.csv"
        self._file = self.path.open("w", newline="", encoding="utf-8")
        self._writer = None

    def record(self, telemetry, controls, autopilot_mode="OFF"):
        row = dict(telemetry)
        row.update({
            "autopilot_mode": autopilot_mode,
            "throttle_command": controls.throttle,
            "elevator_command": controls.elevator,
            "aileron_command": controls.aileron,
            "rudder_command": controls.rudder,
            "flaps_command_deg": controls.flaps_deg,
            "gear_down": int(controls.gear_down),
            "brakes_command": controls.brakes,
            "left_engine_on": int(controls.left_engine_on),
            "right_engine_on": int(controls.right_engine_on),
        })
        if self._writer is None:
            self._writer = csv.DictWriter(self._file, fieldnames=list(row))
            self._writer.writeheader()
        self._writer.writerow(row)
        self._file.flush()

    def close(self):
        if not self._file.closed:
            self._file.close()
