"""Python-synthesized engine audio with ALSA playback and optional haptics."""

import math
import os
import shutil
import struct
import subprocess
import threading
import time
import warnings

warnings.filterwarnings("ignore", message=r"Your system is avx2 capable.*", category=RuntimeWarning)


class OutputEffects:
    def __init__(self):
        self.enabled = True
        self.audio_error = None
        self._audio_mode = None
        self._channel = None
        self._sound = None
        self._audio_stop = threading.Event()
        self._audio_thread = None
        self._audio_proc = None
        self._joysticks = []
        self._haptic = None
        self._haptic_state = (False, False, 0.0)
        self._haptic_lock = threading.Lock()
        self._haptic_thread = None
        self._loop_key = (2, None, 0.55)
        self._loop = self._make_loop(*self._loop_key)

        # Prefer direct ALSA playback on Linux; pygame's SDL audio backend can
        # initialize successfully while routing to a silent/incorrect device.
        if shutil.which("aplay"):
            self._audio_mode = "ALSA/aplay"
        else:
            try:
                os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
                import pygame
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
                self._channel = pygame.mixer.Channel(0)
                self._sound = pygame.mixer.Sound(buffer=self._loop)
                self._audio_mode = "pygame"
            except Exception as error:
                self.audio_error = str(error)

        # Haptics are possible only on a rumble-capable game controller.
        try:
            os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
            import pygame
            pygame.joystick.init()
            for index in range(pygame.joystick.get_count()):
                joystick = pygame.joystick.Joystick(index)
                joystick.init()
                self._joysticks.append(joystick)
                if self._haptic is None and hasattr(joystick, "rumble"):
                    self._haptic = joystick
            if self._haptic:
                self._haptic_thread = threading.Thread(target=self._haptic_loop, daemon=True)
                self._haptic_thread.start()
        except Exception:
            pass

    @staticmethod
    def _make_loop(engine_count=2, active_side=None, throttle=0.55):
        rate, count = 22050, 5512
        data = bytearray()
        throttle = max(0.0, min(1.0, float(throttle)))
        for i in range(count):
            t = i / rate
            single = engine_count == 1
            idle = (63 if active_side == "left" else 69) if single else 82
            # Turbofan spool rises with throttle; richer harmonics add the bright,
            # responsive edge heard as the lever advances.
            base = idle + (145 if single else 175) * throttle ** 0.82
            pulse = 1.0 + (0.18 + 0.06 * throttle) * math.sin(2 * math.pi * (3.2 if single else 1.7) * t)
            phase = 2 * math.pi * base * t
            sound = pulse * (0.42 * math.sin(phase)
                             + (0.24 + 0.05 * throttle) * math.sin(phase * 2)
                             + (0.16 + 0.06 * throttle) * math.sin(phase * 4)
                             + (0.08 + 0.05 * throttle) * math.sin(phase * 8))
            if single and active_side == "left":
                left, right = sound, sound * 0.12
            elif single and active_side == "right":
                left, right = sound * 0.12, sound
            else:
                left, right = sound, sound * (0.92 if engine_count == 2 else 1.0)
            data.extend(struct.pack("<hh", int(max(-1, min(1, left)) * 25000),
                                    int(max(-1, min(1, right)) * 25000)))
        return bytes(data)

    def set_enabled(self, enabled):
        self.enabled = bool(enabled)
        if not self.enabled:
            self._stop_audio()

    def update(self, running, starting, level, engine_count=2, active_side=None, throttle=0.55):
        active = self.enabled and (running or starting)
        loop_key = (max(1, min(2, int(engine_count))), active_side,
                    round(max(0.0, min(1.0, float(throttle))), 2))
        if active and loop_key != self._loop_key:
            self._loop_key = loop_key
            self._loop = self._make_loop(*loop_key)
            if self._audio_mode in ("pygame", "pygame fallback"):
                import pygame
                self._channel.stop()
                self._sound = pygame.mixer.Sound(buffer=self._loop)
                self._channel.play(self._sound, loops=-1)
        if active and self._audio_mode == "ALSA/aplay":
            if not self._audio_thread or not self._audio_thread.is_alive():
                self._audio_stop.clear()
                self._audio_thread = threading.Thread(target=self._alsa_loop, daemon=True)
                self._audio_thread.start()
        elif active and self._audio_mode in ("pygame", "pygame fallback"):
            if not self._channel.get_busy():
                self._channel.play(self._sound, loops=-1)
            self._channel.set_volume(0.75)
        else:
            self._stop_audio()
        with self._haptic_lock:
            self._haptic_state = (bool(running), bool(starting), float(level))

    def _alsa_loop(self):
        process = None
        try:
            process = subprocess.Popen(
                ["aplay", "-q", "-t", "raw", "-f", "S16_LE", "-r", "22050", "-c", "2"],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            )
            self._audio_proc = process
            time.sleep(0.12)
            if process.poll() is not None:
                error_text = process.stderr.read().decode(errors="replace").strip()
                self.audio_error = error_text or f"aplay exited with code {process.returncode}"
                self._pygame_fallback()
                return
            while not self._audio_stop.is_set() and process.poll() is None:
                process.stdin.write(self._loop)
                process.stdin.flush()
            if process.poll() is None:
                process.terminate()
        except (OSError, BrokenPipeError) as error:
            self.audio_error = str(error)
            if process and process.poll() is None:
                process.terminate()
            self._pygame_fallback()
        finally:
            if process and process.stdin:
                try:
                    process.stdin.close()
                except OSError:
                    pass
            if self._audio_proc is process:
                self._audio_proc = None

    def _pygame_fallback(self):
        try:
            os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
            import pygame
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
            self._channel = pygame.mixer.Channel(0)
            self._sound = pygame.mixer.Sound(buffer=self._loop)
            self._channel.play(self._sound, loops=-1)
            self._channel.set_volume(0.80)
            self._audio_mode = "pygame fallback"
        except Exception as error:
            self.audio_error = f"ALSA playback failed; pygame fallback failed: {error}"
            self._audio_mode = None

    def _stop_audio(self):
        self._audio_stop.set()
        if self._channel:
            self._channel.stop()
        if self._audio_proc and self._audio_proc.poll() is None:
            self._audio_proc.terminate()
        if self._audio_thread and self._audio_thread is not threading.current_thread():
            self._audio_thread.join(timeout=0.3)

    def _haptic_loop(self):
        while True:
            time.sleep(0.45)
            joystick = self._haptic
            if not joystick:
                return
            with self._haptic_lock:
                running, starting, level = self._haptic_state
            try:
                if running or starting:
                    joystick.rumble(min(0.65, max(0.12, level)), 0.08 if starting else 0.32, 700)
                else:
                    joystick.stop_rumble()
            except Exception:
                self._haptic = None
                return

    def stop(self):
        self._stop_audio()
        with self._haptic_lock:
            self._haptic_state = (False, False, 0.0)
        if self._haptic:
            try:
                self._haptic.stop_rumble()
            except Exception:
                pass

    def status(self):
        if self._audio_mode:
            audio = f"Engine audio ready via {self._audio_mode}"
        else:
            audio = f"Audio unavailable: {self.audio_error or 'no playback backend found'}"
        if self._haptic:
            return audio + " · controller rumble ready"
        return audio + " · rumble needs a compatible controller"


def vibration_meter(level):
    bars = round(max(0.0, min(1.0, level)) * 12)
    return "[" + "#" * bars + "." * (12 - bars) + "]"
