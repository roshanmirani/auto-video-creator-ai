"""
Piper TTS wrapper — used as a lightweight CPU-only fallback when:
  (a) the project explicitly requests tts_engine='piper' (e.g. to save GPU
      time / cost on simple jobs), or
  (b) XTTS fails/is unavailable for a given language and a Piper voice model
      exists for it (see xtts_engine.py note on Urdu).

Piper voice models (.onnx + .onnx.json) are downloaded once and stored under
PIPER_VOICES_DIR. Each Voice row with engine='piper' points its
model_reference at the .onnx file path.
"""
import json
import os
import subprocess
import wave

from loguru import logger

from app.core.config import settings


def synthesize_piper(text: str, voice_model_path: str, output_path: str) -> dict:
    """
    Shells out to the `piper` CLI binary (installed in the Docker image)
    since the Python bindings vary in stability across platforms; the CLI
    is the most reliably reproducible interface for a Docker deployment.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    if not os.path.exists(voice_model_path):
        raise FileNotFoundError(f"Piper voice model not found: {voice_model_path}")

    cmd = [
        "piper",
        "--model", voice_model_path,
        "--output_file", output_path,
    ]

    logger.info(f"Running Piper TTS: {' '.join(cmd)}")
    process = subprocess.run(cmd, input=text.encode("utf-8"), capture_output=True)

    if process.returncode != 0:
        raise RuntimeError(f"Piper TTS failed: {process.stderr.decode('utf-8', errors='ignore')}")

    with wave.open(output_path, "rb") as wav_file:
        frames = wav_file.getnframes()
        rate = wav_file.getframerate()
        duration_seconds = frames / float(rate)

    return {"output_path": output_path, "duration_seconds": duration_seconds, "engine": "piper"}


def list_available_piper_voices() -> list[dict]:
    """Scans PIPER_VOICES_DIR for installed .onnx voice models and their config."""
    voices = []
    voices_dir = settings.PIPER_VOICES_DIR
    if not os.path.isdir(voices_dir):
        return voices

    for filename in os.listdir(voices_dir):
        if filename.endswith(".onnx"):
            config_path = os.path.join(voices_dir, filename + ".json")
            meta = {}
            if os.path.exists(config_path):
                with open(config_path, "r", encoding="utf-8") as f:
                    meta = json.load(f)
            voices.append({
                "model_path": os.path.join(voices_dir, filename),
                "language_code": meta.get("language", {}).get("code", "unknown"),
                "name": filename.replace(".onnx", ""),
            })
    return voices
