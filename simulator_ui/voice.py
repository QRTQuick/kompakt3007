"""Queued spoken callouts for simulated aircraft conditions."""

import queue
import shutil
import subprocess
import threading


class VoiceCallouts:
    def __init__(self):
        self.command = shutil.which("spd-say") or shutil.which("espeak-ng") or shutil.which("espeak")
        self.enabled = True
        self.error = None
        self._queue = queue.Queue()
        self._process = None
        self._lock = threading.Lock()
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    @property
    def available(self):
        return self.command is not None

    def status(self):
        if not self.enabled:
            return "Voice callouts muted"
        if not self.command:
            return "Voice unavailable (install speech-dispatcher or eSpeak)"
        if self.error:
            return f"Voice error: {self.error}"
        return f"Voice callouts ready ({self.command.rsplit('/', 1)[-1]})"

    def say(self, text):
        if self.enabled and self.command and text:
            self._queue.put(str(text))

    def set_enabled(self, enabled):
        self.enabled = bool(enabled)
        if not self.enabled:
            with self._lock:
                if self._process and self._process.poll() is None:
                    self._process.terminate()

    def test(self):
        self.say("Voice callouts enabled. This is a simulator announcement.")

    def _args(self, text):
        binary = self.command.rsplit("/", 1)[-1]
        if binary == "spd-say":
            return [self.command, "-r", "-8", "-p", "-5", "-i", "100",
                    "-t", "female2", "-P", "important", "--", text]
        return [self.command, "-s", "145", "-p", "48", text]

    def _worker(self):
        while True:
            text = self._queue.get()
            if text is None:
                return
            if not self.enabled or not self.command:
                continue
            try:
                with self._lock:
                    self._process = subprocess.Popen(
                        self._args(text), stdout=subprocess.DEVNULL,
                        stderr=subprocess.PIPE, text=True,
                    )
                    process = self._process
                _stdout, stderr = process.communicate(timeout=20)
                if process.returncode and stderr:
                    self.error = stderr.strip()[:180]
            except (OSError, subprocess.TimeoutExpired) as error:
                self.error = str(error)
                with self._lock:
                    if self._process and self._process.poll() is None:
                        self._process.terminate()
            finally:
                with self._lock:
                    self._process = None

    def close(self):
        self.set_enabled(False)
        self._queue.put(None)
