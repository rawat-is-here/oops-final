import threading
import queue
import time
import win32com.client
from jarvis.config.settings import TTS_RATE, TTS_VOLUME

class VoiceOutput:
    def __init__(self):
        self._speech_queue = queue.Queue()
        self._stop_event = threading.Event()
        self._is_speaking = False
        self._listeners = []
        self._worker_thread = threading.Thread(target=self._speech_worker, daemon=True)
        self._worker_thread.start()

    def add_state_listener(self, callback):
        self._listeners.append(callback)

    def _notify(self, speaking: bool):
        self._is_speaking = speaking
        for l in self._listeners:
            try:
                l(speaking)
            except Exception:
                pass

    def _speech_worker(self):
        import pythoncom
        pythoncom.CoInitialize()
        try:
            speaker = win32com.client.Dispatch("SAPI.SpVoice")
            speaker.Rate = TTS_RATE
            speaker.Volume = TTS_VOLUME

            try:
                for v in speaker.GetVoices():
                    desc = v.GetDescription().lower()
                    if "david" in desc or ("english" in desc and "male" in desc):
                        speaker.Voice = v
                        break
            except Exception:
                pass

            while True:
                text = self._speech_queue.get()
                if text is None:
                    break

                if self._stop_event.is_set():
                    self._speech_queue.task_done()
                    continue

                self._stop_event.clear()
                self._notify(True)

                speaker.Speak(text, 1)

                while True:
                    if self._stop_event.is_set():
                        speaker.Speak("", 2)
                        break
                    if speaker.Status.RunningState == 1:
                        break
                    time.sleep(0.05)

                self._notify(False)
                self._speech_queue.task_done()
        finally:
            pythoncom.CoUninitialize()

    def speak(self, text: str, interrupt_previous: bool = True):
        if not text or not text.strip():
            return
        if interrupt_previous:
            self.stop()
        self._stop_event.clear()
        self._speech_queue.put(text.strip())

    def stop(self):
        self._stop_event.set()
        while not self._speech_queue.empty():
            try:
                self._speech_queue.get_nowait()
                self._speech_queue.task_done()
            except queue.Empty:
                break
        self._notify(False)

    def is_speaking(self) -> bool:
        return self._is_speaking

voice_output = VoiceOutput()
