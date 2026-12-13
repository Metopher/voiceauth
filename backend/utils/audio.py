import subprocess
import tempfile
import numpy as np

SAMPLE_RATE = 16000


def decode_audio(input_bytes: bytes) -> np.ndarray:
    """Raw audio bytes (webm, mp4, ogg, wav...) -> 16 kHz mono float32 samples."""
    # The input goes through a file, not stdin: mp4 needs a seekable input.
    # The output comes back on stdout, so there is no output file to clean up.
    with tempfile.NamedTemporaryFile(suffix=".audio") as f:
        f.write(input_bytes)
        f.flush()
        result = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", f.name,
             "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "f32le", "pipe:1"],
            capture_output=True,
        )
    if result.returncode != 0:
        raise ValueError("Could not convert audio: " + result.stderr.decode(errors="ignore")[-300:])
    if not result.stdout:
        raise ValueError("The recording contains no audio.")
    return np.frombuffer(result.stdout, dtype=np.float32).copy()  # copy: frombuffer is read-only
