"""
JARVIS Voice Input: Low-Latency Sounddevice Stream with Energy-Based Silence Detection
and SpeechRecognition transcription.
"""
import threading
import time
import numpy as np
import sounddevice as sd
import speech_recognition as sr
from jarvis.config.settings import (
    AUDIO_SAMPLE_RATE,
    AUDIO_CHANNELS,
    SILENCE_THRESHOLD,
    SILENCE_DURATION,
    MAX_RECORDING_SECONDS
)

class VoiceInput:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.energy_threshold = SILENCE_THRESHOLD
        self.recognizer.energy_threshold = SILENCE_THRESHOLD
        self.recognizer.dynamic_energy_threshold = True
        self._is_recording = False
        self._continuous_running = False
        self._stop_event = threading.Event()
        self._state_listeners = []
        self._level_listeners = []
        self.calibrate_ambient()

    def calibrate_ambient(self, duration_sec: float = 0.4):
        """Auto-calibrate microphone energy threshold against background noise."""
        try:
            with sd.InputStream(samplerate=AUDIO_SAMPLE_RATE, channels=AUDIO_CHANNELS, dtype='int16') as s:
                levels = []
                for _ in range(max(1, int(duration_sec * 10))):
                    data, _ = s.read(int(AUDIO_SAMPLE_RATE * 0.1))
                    rms = np.sqrt(np.mean(data.astype(np.float32) ** 2))
                    levels.append(rms)
                ambient = float(np.mean(levels)) if levels else 5.0
                self.energy_threshold = max(45.0, min(150.0, ambient * 2.8))
                self.recognizer.energy_threshold = self.energy_threshold
        except Exception:
            self.energy_threshold = SILENCE_THRESHOLD

    def add_state_listener(self, callback):
        """callback(is_listening: bool)"""
        self._state_listeners.append(callback)

    def add_level_listener(self, callback):
        """callback(rms_level: float)"""
        self._level_listeners.append(callback)

    def _notify_state(self, state: bool):
        self._is_recording = state
        for l in self._state_listeners:
            try:
                l(state)
            except Exception:
                pass

    def _notify_level(self, level: float):
        for l in self._level_listeners:
            try:
                l(level)
            except Exception:
                pass

    def record_phrase(self, max_seconds: float = MAX_RECORDING_SECONDS, notify: bool = True) -> bytes | None:
        """
        Record a single utterance using sounddevice.
        Stops when speech ends (silence for SILENCE_DURATION seconds) or timeout.
        Returns raw 16-bit PCM mono bytes.
        """
        if notify:
            self._notify_state(True)
        recorded_chunks = []
        silence_start = None
        has_speech_started = False
        start_time = time.time()
        chunk_size = int(AUDIO_SAMPLE_RATE * 0.1)  # 100ms chunks

        try:
            with sd.InputStream(samplerate=AUDIO_SAMPLE_RATE, channels=AUDIO_CHANNELS, dtype='int16') as stream:
                while time.time() - start_time < max_seconds:
                    if self._stop_event.is_set():
                        break

                    data, _ = stream.read(chunk_size)
                    recorded_chunks.append(data)

                    # Compute RMS energy
                    rms = np.sqrt(np.mean(data.astype(np.float32) ** 2))
                    if notify:
                        self._notify_level(float(rms))

                    if rms > self.energy_threshold:
                        has_speech_started = True
                        silence_start = None
                    else:
                        if has_speech_started:
                            if silence_start is None:
                                silence_start = time.time()
                            elif time.time() - silence_start >= SILENCE_DURATION:
                                break

            if not recorded_chunks or not has_speech_started:
                return None

            full_audio = np.concatenate(recorded_chunks, axis=0)
            return full_audio.tobytes()
        except Exception as e:
            print(f"[VoiceInput Error] Stream failed: {e}")
            return None
        finally:
            if notify:
                self._notify_state(False)

    def transcribe(self, pcm_bytes: bytes) -> str:
        """Transcribe PCM audio bytes to text using speech_recognition in original English."""
        if not pcm_bytes:
            return ""
        audio_data = sr.AudioData(pcm_bytes, AUDIO_SAMPLE_RATE, 2)
        try:
            text = self.recognizer.recognize_google(audio_data)
            return text.strip()
        except sr.UnknownValueError:
            return ""
        except sr.RequestError:
            return ""
        except Exception:
            return ""

    def listen_once(self) -> str:
        """Convenience method: records phrase and returns transcription string."""
        pcm = self.record_phrase()
        if pcm:
            return self.transcribe(pcm)
        return ""

    def start_wake_word_daemon(self, on_wake_callback):
        """
        Runs a persistent quiet background daemon listening continuously for the wake word ('Jarvis' or 'Hey Jarvis').
        When detected, calls on_wake_callback(trailing_command: str).
        """
        if getattr(self, "_wake_word_running", False):
            return
        self._wake_word_running = True

        def daemon_loop():
            import re
            pattern = r'\b(?:hey\s+|hi\s+|ok\s+|okay\s+|नमस्ते\s+|सुनो\s+)?(?:jarvis|jervis|travis|service|chavez|davis|harvest|charles|drivers|जार्विस|जारविस)[\s,:]*(.*)'
            chunk_size = int(AUDIO_SAMPLE_RATE * 0.1)  # 100ms chunks

            while self._wake_word_running and not self._stop_event.is_set():
                if self._is_recording:
                    time.sleep(0.3)
                    continue

                try:
                    with sd.InputStream(samplerate=AUDIO_SAMPLE_RATE, channels=AUDIO_CHANNELS, dtype='int16') as stream:
                        while self._wake_word_running and not self._stop_event.is_set() and not self._is_recording:
                            data, _ = stream.read(chunk_size)
                            rms = float(np.sqrt(np.mean(data.astype(np.float32) ** 2)))

                            if rms > self.energy_threshold:
                                # Speech detected: capture utterance
                                speech_chunks = [data]
                                silence_start = None
                                start_t = time.time()
                                while time.time() - start_t < 4.5:
                                    if self._is_recording or self._stop_event.is_set():
                                        break
                                    cdata, _ = stream.read(chunk_size)
                                    speech_chunks.append(cdata)
                                    crms = float(np.sqrt(np.mean(cdata.astype(np.float32) ** 2)))
                                    if crms > self.energy_threshold:
                                        silence_start = None
                                    else:
                                        if silence_start is None:
                                            silence_start = time.time()
                                        elif time.time() - silence_start >= 0.7:
                                            break

                                pcm = np.concatenate(speech_chunks, axis=0).tobytes()
                                phrase = self.transcribe(pcm)
                                if phrase:
                                    print(f"[VoiceInput Ambient] Heard: '{phrase}'")
                                    low = phrase.lower().strip()
                                    match = re.search(pattern, low, flags=re.I)
                                    if match:
                                        trailing = match.group(1).strip()
                                        print(f"[VoiceInput WakeWord] Triggered by '{phrase}' -> command: '{trailing}'")
                                        on_wake_callback(trailing)
                                        time.sleep(0.8)
                                        break
                except Exception as e:
                    time.sleep(0.3)

        t = threading.Thread(target=daemon_loop, daemon=True)
        t.start()

voice_input = VoiceInput()
