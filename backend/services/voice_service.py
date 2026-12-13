import numpy as np
from resemblyzer import VoiceEncoder, preprocess_wav
from utils.audio import SAMPLE_RATE, decode_audio

# load the model once when the server starts, not on every request
encoder = VoiceEncoder()

MODEL_NAME = "resemblyzer"  # saved with each voiceprint
MIN_SPEECH_SECONDS = 1.5


def embed_from_bytes(audio_bytes: bytes) -> np.ndarray:
    """Raw uploaded audio -> 256-number voice embedding."""
    # trims silence and normalizes volume (decode_audio already gives the model's 16 kHz)
    wav = preprocess_wav(decode_audio(audio_bytes))

    if len(wav) / SAMPLE_RATE < MIN_SPEECH_SECONDS:
        raise ValueError("Not enough speech detected. Speak clearly for a few seconds.")

    return encoder.embed_utterance(wav)


def average_embeddings(embeds: list) -> np.ndarray:
    """Combine several enrollment embeddings into one voiceprint."""
    mean = np.mean(embeds, axis=0)
    return mean / np.linalg.norm(mean)


def similarity(a, b) -> float:
    """Cosine similarity: closer to 1.0 means more similar voices."""
    a = np.asarray(a)
    b = np.asarray(b)
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))
