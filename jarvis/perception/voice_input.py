"""
JARVIS Voice Input: Low-Latency Sounddevice Stream with Energy-Based Silence Detection,
Digital Signal Processing (Butterworth Bandpass Filter), and Polymorphic Speech-to-Text
Architecture (Groq Whisper Large v3 Turbo with Google Web Speech fallback).
Adheres strictly to C++ OOP abstraction patterns.
"""
import abc
import io
import os
import re
import threading
import time
import wave
import numpy as np
import sounddevice as sd
import speech_recognition as sr
from dotenv import load_dotenv

from jarvis.config.settings import (
    AUDIO_SAMPLE_RATE,
    AUDIO_CHANNELS,
    SILENCE_THRESHOLD,
    SILENCE_DURATION,
    MAX_RECORDING_SECONDS
)

load_dotenv()


# ============================================================================
# C++ OOP ARCHITECTURE: AUDIO FILTER SUBSYSTEM
# ============================================================================

class IAudioFilter(abc.ABC):
    """Pure virtual interface for digital audio signal processing filters."""

    @abc.abstractmethod
    def process(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        """Process 1D int16 audio array and return filtered int16 array."""
        pass


class ButterworthBandpassFilter(IAudioFilter):
    """
    4th Order Butterworth Bandpass Filter (300 Hz - 3400 Hz).
    Isolates the human vocal spectrum, attenuating AC mains hum, fan whir,
    sub-bass desk vibrations, and high-frequency hiss.
    """
    def __init__(self, lowcut: float = 300.0, highcut: float = 3400.0, order: int = 4):
        self._lowcut = lowcut
        self._highcut = highcut
        self._order = order
        self._signal_module = None
        try:
            import scipy.signal as signal
            self._signal_module = signal
        except ImportError:
            self._signal_module = None

    def process(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        if self._signal_module is None or len(audio_data) == 0:
            return audio_data
        try:
            nyq = 0.5 * sample_rate
            low = self._lowcut / nyq
            high = min(self._highcut / nyq, 0.99)
            b, a = self._signal_module.butter(self._order, [low, high], btype='band')
            filtered = self._signal_module.lfilter(b, a, audio_data.astype(np.float32))
            return np.clip(filtered, -32768, 32767).astype(np.int16)
        except Exception:
            return audio_data


class IdentityAudioFilter(IAudioFilter):
    """Passthrough filter for zero DSP overhead when filtering is bypassed."""
    def process(self, audio_data: np.ndarray, sample_rate: int) -> np.ndarray:
        return audio_data


# ============================================================================
# C++ OOP ARCHITECTURE: SPEECH-TO-TEXT SUBSYSTEM
# ============================================================================

class ISpeechRecognizer(abc.ABC):
    """Pure virtual interface for Speech-to-Text recognition engines."""

    @abc.abstractmethod
    def transcribe(self, pcm_bytes: bytes, sample_rate: int = 16000) -> str:
        """Transcribe 16-bit PCM bytes into text."""
        pass

    @abc.abstractmethod
    def is_available(self) -> bool:
        """Return whether provider is initialized and operational."""
        pass


class GroqWhisperRecognizer(ISpeechRecognizer):
    """
    Hardware-accelerated Whisper Large v3 Turbo hosted on Groq LPUs.
    Provides ~100-150ms transcription latency with exceptional noise immunity.
    Includes multi-key failover and quota resilience.
    """
    def __init__(self, model: str = "whisper-large-v3-turbo", language: str = "en"):
        self._model = model
        self._language = language
        self._api_keys = [
            os.getenv("GROQ_API_KEY"),
            os.getenv("GROQ_API_KEY_BACKUP_1"),
            os.getenv("GROQ_API_KEY_BACKUP_2"),
        ]
        self._api_keys = [k for k in self._api_keys if k and k.strip()]
        self._key_index = 0
        self._clients = {}

    def _get_client(self):
        if not self._api_keys:
            return None
        key = self._api_keys[self._key_index % len(self._api_keys)]
        if key not in self._clients:
            try:
                from groq import Groq
                self._clients[key] = Groq(api_key=key)
            except Exception:
                return None
        return self._clients.get(key)

    def _rotate_key(self):
        if len(self._api_keys) > 1:
            self._key_index = (self._key_index + 1) % len(self._api_keys)

    def is_available(self) -> bool:
        return bool(self._api_keys)

    def transcribe(self, pcm_bytes: bytes, sample_rate: int = 16000) -> str:
        if not pcm_bytes or not self.is_available():
            return ""

        # Prepare in-memory WAV container
        wav_buf = io.BytesIO()
        try:
            with wave.open(wav_buf, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                wf.writeframes(pcm_bytes)
            wav_buf.seek(0)
            wav_buf.name = "audio.wav"
        except Exception:
            return ""

        # Try active key and cycle on rate limit/error
        attempts = min(3, len(self._api_keys))
        for _ in range(attempts):
            client = self._get_client()
            if not client:
                break
            try:
                wav_buf.seek(0)
                transcription = client.audio.transcriptions.create(
                    file=wav_buf,
                    model=self._model,
                    language=self._language,
                    prompt="R-Cher, Archer, Jarvis, Hinglish, Hindi, play gaana, gaane sunao, chalao, band karo, kholo, volume badhao, volume kam karo, awaz kam karo, open karo, desktop, files, system commands",
                    response_format="text"
                )
                text = str(transcription).strip() if transcription else ""
                # Filter synthetic artifacts produced by Whisper on silent or brief clips
                if text.lower() in ("thank you.", "thank you", "thanks.", "beep", "you", "."):
                    return ""
                return text
            except Exception as e:
                err_str = str(e).lower()
                if "429" in err_str or "rate limit" in err_str or "quota" in err_str:
                    self._rotate_key()
                else:
                    self._rotate_key()
                    break
        return ""


class GoogleWebSpeechRecognizer(ISpeechRecognizer):
    """Legacy Google Web Speech fallback recognizer."""
    def __init__(self):
        self._recognizer = sr.Recognizer()

    def is_available(self) -> bool:
        return True

    def transcribe(self, pcm_bytes: bytes, sample_rate: int = 16000) -> str:
        if not pcm_bytes:
            return ""
        audio_data = sr.AudioData(pcm_bytes, sample_rate, 2)
        try:
            text = self._recognizer.recognize_google(audio_data, language="en-IN")
            return text.strip()
        except (sr.UnknownValueError, sr.RequestError, Exception):
            return ""


class CompositeSpeechRecognizer(ISpeechRecognizer):
    """
    Composite / Chain-of-Responsibility Speech Recognizer:
    1. Primary: Groq Whisper Large v3 Turbo (ultra-fast, immune to noise).
    2. Secondary Fallback: Google Web Speech (offline / backup).
    """
    def __init__(self, primary: ISpeechRecognizer, secondary: ISpeechRecognizer):
        self._primary = primary
        self._secondary = secondary

    def is_available(self) -> bool:
        return self._primary.is_available() or self._secondary.is_available()

    def transcribe(self, pcm_bytes: bytes, sample_rate: int = 16000) -> str:
        if self._primary.is_available():
            text = self._primary.transcribe(pcm_bytes, sample_rate)
            if text:
                return text
        # Fallback to secondary if primary was unavailable or returned empty
        return self._secondary.transcribe(pcm_bytes, sample_rate)


# ============================================================================
# C++ OOP ARCHITECTURE: VOICE INPUT FACADE
# ============================================================================

class VoiceInput:
    """
    High-level Voice Input Subsystem:
    - Encapsulates audio streams, DSP bandpass filtering, and composite STT.
    - Manages wake-word background daemon and interactive recording sessions.
    """
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.energy_threshold = SILENCE_THRESHOLD
        self.recognizer.energy_threshold = SILENCE_THRESHOLD
        self.recognizer.dynamic_energy_threshold = True

        self._audio_filter: IAudioFilter = ButterworthBandpassFilter()
        self._stt_engine: ISpeechRecognizer = CompositeSpeechRecognizer(
            primary=GroqWhisperRecognizer(model="whisper-large-v3-turbo", language="en"),
            secondary=GoogleWebSpeechRecognizer()
        )

        self._is_recording = False
        self._continuous_running = False
        self._stop_event = threading.Event()
        self._state_listeners = []
        self._level_listeners = []
        self.calibrate_ambient()

    def calibrate_ambient(self, duration_sec: float = 0.4):
        """Auto-calibrate microphone energy threshold against background noise after DSP filtering."""
        try:
            with sd.InputStream(samplerate=AUDIO_SAMPLE_RATE, channels=AUDIO_CHANNELS, dtype='int16') as s:
                levels = []
                for _ in range(max(1, int(duration_sec * 10))):
                    data, _ = s.read(int(AUDIO_SAMPLE_RATE * 0.1))
                    flat = data.flatten()
                    filtered = self._audio_filter.process(flat, AUDIO_SAMPLE_RATE)
                    rms = np.sqrt(np.mean(filtered.astype(np.float32) ** 2))
                    levels.append(rms)
                ambient = float(np.mean(levels)) if levels else 5.0
                # Using 1.8x multiplier on bandpassed audio allows natural casual volume
                self.energy_threshold = max(35.0, min(140.0, ambient * 1.8))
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
        Record a single utterance using sounddevice with DSP bandpass filtering.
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
                    flat = data.flatten()
                    filtered = self._audio_filter.process(flat, AUDIO_SAMPLE_RATE)
                    recorded_chunks.append(filtered)

                    # Compute RMS energy on bandpassed audio
                    rms = np.sqrt(np.mean(filtered.astype(np.float32) ** 2))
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
            # Minimum speech check (at least 0.4 seconds)
            if len(full_audio) < int(AUDIO_SAMPLE_RATE * 0.4):
                return None
            return full_audio.tobytes()
        except Exception as e:
            print(f"[VoiceInput Error] Stream failed: {e}")
            return None
        finally:
            if notify:
                self._notify_state(False)

    def transcribe(self, pcm_bytes: bytes) -> str:
        """Transcribe PCM audio bytes using the composite STT engine."""
        if not pcm_bytes:
            return ""
        return self._stt_engine.transcribe(pcm_bytes, AUDIO_SAMPLE_RATE)

    def listen_once(self) -> str:
        """Convenience method: records phrase and returns transcription string."""
        pcm = self.record_phrase()
        if pcm:
            return self.transcribe(pcm)
        return ""

    def start_wake_word_daemon(self, on_wake_callback):
        """
        Runs a persistent quiet background daemon listening continuously for the wake word ('R-Cher', 'Archer', or 'Hey Archer').
        When detected, calls on_wake_callback(trailing_command: str).
        """
        if getattr(self, "_wake_word_running", False):
            return
        self._wake_word_running = True

        def daemon_loop():
            pattern = r'\b(?:hey\s+|hi\s+|ok\s+|okay\s+)?(?:r-cher|rcher|archer|r\s+cher|artur|artcher|arsh|arch|jarvis)\b[\s,:]*(.*)'
            chunk_size = int(AUDIO_SAMPLE_RATE * 0.1)  # 100ms chunks

            while self._wake_word_running and not self._stop_event.is_set():
                if self._is_recording:
                    time.sleep(0.3)
                    continue

                try:
                    with sd.InputStream(samplerate=AUDIO_SAMPLE_RATE, channels=AUDIO_CHANNELS, dtype='int16') as stream:
                        while self._wake_word_running and not self._stop_event.is_set() and not self._is_recording:
                            data, _ = stream.read(chunk_size)
                            flat = data.flatten()
                            filtered = self._audio_filter.process(flat, AUDIO_SAMPLE_RATE)
                            rms = float(np.sqrt(np.mean(filtered.astype(np.float32) ** 2)))

                            if rms > self.energy_threshold:
                                # Speech detected: capture utterance
                                speech_chunks = [filtered]
                                silence_start = None
                                start_t = time.time()
                                while time.time() - start_t < 4.5:
                                    if self._is_recording or self._stop_event.is_set():
                                        break
                                    cdata, _ = stream.read(chunk_size)
                                    cflat = cdata.flatten()
                                    cfiltered = self._audio_filter.process(cflat, AUDIO_SAMPLE_RATE)
                                    speech_chunks.append(cfiltered)
                                    crms = float(np.sqrt(np.mean(cfiltered.astype(np.float32) ** 2)))
                                    if crms > self.energy_threshold:
                                        silence_start = None
                                    else:
                                        if silence_start is None:
                                            silence_start = time.time()
                                        elif time.time() - silence_start >= 0.7:
                                            break

                                full_audio = np.concatenate(speech_chunks, axis=0)
                                # Avoid transcribing clicks/pops under 0.45 seconds
                                if len(full_audio) >= int(AUDIO_SAMPLE_RATE * 0.45):
                                    pcm = full_audio.tobytes()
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
                except Exception:
                    time.sleep(0.3)

        t = threading.Thread(target=daemon_loop, daemon=True)
        t.start()


voice_input = VoiceInput()
