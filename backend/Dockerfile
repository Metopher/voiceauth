FROM python:3.12-slim

# ffmpeg converts browser recordings to WAV
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# CPU-only PyTorch is much smaller than the default build
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt .
# --no-deps: resemblyzer depends on webrtcvad, which has no prebuilt packages for newer
# Pythons; webrtcvad-wheels in requirements.txt replaces it.
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir --no-deps resemblyzer==0.1.4

COPY . .

# Run as a normal user, not root. It owns /app so a SQLite file can be created there.
RUN useradd --create-home app && chown app /app
USER app

EXPOSE 5000
# One worker so the voice model is loaded once; threads handle several requests.
CMD ["gunicorn", "--workers", "1", "--threads", "4", "--timeout", "120", "--bind", "0.0.0.0:5000", "app:app"]
