# alarma.py
import threading, time, os
try:
    from playsound import playsound
    _HAS_PLAYSOUND = True
except Exception:
    _HAS_PLAYSOUND = False
    import platform
    _PLATFORM = platform.system()

from config import ALARMA_PATH

class AlarmPlayer:
    def __init__(self, alarm_path=ALARMA_PATH):
        self.alarm_path = alarm_path
        self._stop_event = threading.Event()
        self._thread = None

    def _loop(self):
        if _HAS_PLAYSOUND and self.alarm_path and os.path.isfile(self.alarm_path):
            while not self._stop_event.is_set():
                try:
                    playsound(self.alarm_path)
                except Exception:
                    break
        else:
            if _PLATFORM == "Windows":
                import winsound
                while not self._stop_event.is_set():
                    winsound.Beep(2000, 700)
                    time.sleep(0.3)
            else:
                while not self._stop_event.is_set():
                    print("ALERTA: Somnolencia detectada!")
                    time.sleep(0.7)

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=1.0)
            self._thread = None
