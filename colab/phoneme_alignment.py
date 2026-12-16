"""Audio-timed phoneme events from the eSpeak NG synthesis library.

The CLI writes the final WAV. This module obtains IPA phoneme events and
audio timestamps from the matching eSpeak NG library. Empty output means the
library/events are unavailable and the text-based lip-sync fallback is used.
"""
import ctypes
import ctypes.util


class _EventId(ctypes.Union):
    _fields_ = [("number", ctypes.c_int), ("name", ctypes.c_char_p),
                ("string", ctypes.c_char * 8)]


class _EspeakEvent(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_int), ("unique_identifier", ctypes.c_uint),
        ("text_position", ctypes.c_int), ("length", ctypes.c_int),
        ("audio_position", ctypes.c_int), ("sample", ctypes.c_int),
        ("user_data", ctypes.c_void_p), ("id", _EventId),
    ]


_CALLBACK = ctypes.CFUNCTYPE(
    ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int,
    ctypes.POINTER(_EspeakEvent)
)
_EVENT_PHONEME = 7
_OUTPUT_SYNCHRONOUS = 2
_INITIALIZE_PHONEME_EVENTS = 1
_INITIALIZE_PHONEME_IPA = 2
_CHARS_UTF8 = 1
_POSITION_CHARACTER = 1
_PARAMETER_RATE = 1
_PARAMETER_PITCH = 3
_VOWELS = {
    "a": "A", "ɑ": "A", "ɐ": "A",
    "i": "I", "ɪ": "I", "e": "I", "ɛ": "I", "ə": "I",
    "o": "O", "ɔ": "O", "u": "U", "ʊ": "U",
}
_BILABIALS = {"m", "b", "p"}
_LIBRARY = None
_CALLBACK_KEEPALIVE = None


def phoneme_events_to_mouth_cues(events, duration_seconds):
    """Convert IPA phoneme events (milliseconds) to normalized mouth cues."""
    duration_ms = max(0.001, float(duration_seconds) * 1000.0)
    cues = []
    for event in events:
        phoneme = str(event.get("phoneme", "")).strip().lower()
        shape = "CLOSED" if phoneme in _BILABIALS else _VOWELS.get(phoneme)
        if shape:
            at = max(0.0, min(1.0,
                             float(event.get("audio_position", 0)) / duration_ms))
            cues.append({"at": at, "shape": shape})
    cues.sort(key=lambda cue: (cue["at"], cue["shape"] == "CLOSED"))
    return cues


def _load_library():
    global _LIBRARY
    if _LIBRARY is not None:
        return _LIBRARY
    path = ctypes.util.find_library("espeak-ng")
    if not path:
        return None
    try:
        lib = ctypes.CDLL(path)
        lib.espeak_Initialize.argtypes = [ctypes.c_int, ctypes.c_int,
                                          ctypes.c_char_p, ctypes.c_int]
        lib.espeak_Initialize.restype = ctypes.c_int
        lib.espeak_SetSynthCallback.argtypes = [_CALLBACK]
        lib.espeak_SetVoiceByName.argtypes = [ctypes.c_char_p]
        lib.espeak_SetVoiceByName.restype = ctypes.c_int
        lib.espeak_SetParameter.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]
        lib.espeak_SetParameter.restype = ctypes.c_int
        lib.espeak_Synth.argtypes = [ctypes.c_void_p, ctypes.c_size_t,
                                     ctypes.c_uint, ctypes.c_int, ctypes.c_uint,
                                     ctypes.c_uint, ctypes.POINTER(ctypes.c_uint),
                                     ctypes.c_void_p]
        lib.espeak_Synth.restype = ctypes.c_int
        if lib.espeak_Initialize(_OUTPUT_SYNCHRONOUS, 0, None, 3) <= 0:
            return None
        _LIBRARY = lib
        return lib
    except (AttributeError, OSError, TypeError):
        return None


def estimate_espeak_mouth_cues(text, voice="id", rate=155, pitch=48,
                               duration_seconds=1.0):
    """Return mouth cues at eSpeak phoneme event times; [] requests fallback."""
    global _CALLBACK_KEEPALIVE
    lib = _load_library()
    if lib is None or not str(text or "").strip():
        return []
    events = []

    @_CALLBACK
    def collect(_wav, _sample_count, event_ptr):
        if event_ptr:
            index = 0
            while True:
                event = event_ptr[index]
                if event.type == 0:
                    break
                if event.type == _EVENT_PHONEME:
                    raw = bytes(event.id.string).split(b"\\0", 1)[0]
                    try:
                        phoneme = raw.decode("utf-8")
                    except UnicodeDecodeError:
                        phoneme = ""
                    events.append({"phoneme": phoneme,
                                   "audio_position": event.audio_position})
                index += 1
        return 0

    _CALLBACK_KEEPALIVE = collect
    try:
        lib.espeak_SetSynthCallback(collect)
        if lib.espeak_SetVoiceByName(str(voice).encode("utf-8")) != 0:
            return []
        lib.espeak_SetParameter(_PARAMETER_RATE, int(rate), 0)
        lib.espeak_SetParameter(_PARAMETER_PITCH, int(pitch), 0)
        encoded = str(text).encode("utf-8")
        buffer = ctypes.create_string_buffer(encoded + b"\\0")
        result = lib.espeak_Synth(
            ctypes.cast(buffer, ctypes.c_void_p), len(encoded) + 1,
            0, _POSITION_CHARACTER, 0, _CHARS_UTF8, None, None
        )
        if result != 0:
            return []
    except (OSError, ValueError, TypeError):
        return []
    return phoneme_events_to_mouth_cues(events, duration_seconds)
