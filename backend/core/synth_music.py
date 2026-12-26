"""Gerador procedural de trilhas instrumentais 100% originais e livres de direitos autorais por nicho/gênero.
Usa numpy + síntese aditiva/subtrativa em 48kHz estéreo (zero copyright, funciona offline em <0.5s)."""
from __future__ import annotations

import wave
from pathlib import Path
from typing import Any

import numpy as np

SR = 48000

# Frequências musicais (Hz)
NOTES: dict[str, float] = {
    "C2": 65.41, "D2": 73.42, "E2": 82.41, "F2": 87.31, "G2": 98.00, "A2": 110.00, "Bb2": 116.54, "B2": 123.47,
    "C3": 130.81, "D3": 146.83, "Eb3": 155.56, "E3": 164.81, "F3": 174.61, "G3": 196.00, "A3": 220.00, "Bb3": 233.08, "B3": 246.94,
    "C4": 261.63, "D4": 293.66, "Eb4": 311.13, "E4": 329.63, "F4": 349.23, "G4": 392.00, "A4": 440.00, "Bb4": 466.16, "B4": 493.88,
    "C5": 523.25, "D5": 587.33, "Eb5": 622.25, "E5": 659.25, "F5": 698.46, "G5": 783.99, "A5": 880.00,
}

GENRE_MUSIC_PROFILES: dict[str, dict[str, Any]] = {
    "nostalgia_retro": {
        "name": "Synthwave Nostalgia 80/90",
        "bpm": 92.0,
        "chords": [
            ("A2", ["A3", "C4", "E4", "G4"]),
            ("F2", ["F3", "A3", "C4", "E4"]),
            ("C2", ["C3", "E3", "G3", "B3"]),
            ("G2", ["G3", "B3", "D4", "G4"]),
        ],
        "arp": ["E4", "C4", "G4", "E4", "A4", "G4", "E4", "C4"],
        "warm_tape": True,
        "pulse": 0.18,
    },
    "novela": {
        "name": "Drama Emocional de Novela",
        "bpm": 76.0,
        "chords": [
            ("D2", ["D3", "F3", "A3", "D4"]),
            ("Bb2", ["Bb3", "D4", "F4", "A4"]),
            ("F2", ["F3", "A3", "C4", "F4"]),
            ("C2", ["C3", "E3", "G3", "C4"]),
        ],
        "arp": ["A4", "F4", "D4", "F4", "C5", "A4", "G4", "E4"],
        "warm_tape": False,
        "pulse": 0.08,
    },
    "suspense": {
        "name": "Suspense & Mistério Dark",
        "bpm": 84.0,
        "chords": [
            ("C2", ["C3", "Eb3", "G3"]),
            ("C2", ["C3", "Eb3", "Bb3"]),
            ("G2", ["G2", "D3", "Eb3"]),
            ("C2", ["C3", "G3", "B3"]),
        ],
        "arp": ["C4", "Eb4", "G4", "Eb4", "B3", "G3", "Eb4", "C4"],
        "warm_tape": False,
        "pulse": 0.30,
    },
    "fe": {
        "name": "Fé, Esperança & Luz",
        "bpm": 74.0,
        "chords": [
            ("C2", ["C3", "E3", "G3", "C4"]),
            ("G2", ["G3", "B3", "D4", "G4"]),
            ("A2", ["A3", "C4", "E4", "A4"]),
            ("F2", ["F3", "A3", "C4", "F4"]),
        ],
        "arp": ["G4", "C5", "E5", "C5", "A4", "F4", "G4", "E4"],
        "warm_tape": False,
        "pulse": 0.05,
    },
    "motivacional": {
        "name": "Motivacional & Superação",
        "bpm": 108.0,
        "chords": [
            ("A2", ["A3", "E4", "A4"]),
            ("F2", ["F3", "C4", "F4"]),
            ("C2", ["C3", "G3", "C4"]),
            ("G2", ["G3", "D4", "G4"]),
        ],
        "arp": ["A4", "E4", "C5", "E4", "G4", "D4", "B4", "G4"],
        "warm_tape": False,
        "pulse": 0.28,
    },
    "curiosidades": {
        "name": "Curiosidades & Enigmas",
        "bpm": 100.0,
        "chords": [
            ("D2", ["D3", "A3", "C4", "F4"]),
            ("A2", ["A3", "E4", "G4", "C5"]),
            ("G2", ["G3", "D4", "F4", "B4"]),
            ("A2", ["A3", "C4", "E4", "A4"]),
        ],
        "arp": ["D4", "A4", "F4", "C5", "A4", "E4", "G4", "D4"],
        "warm_tape": False,
        "pulse": 0.20,
    },
    "receitas": {
        "name": "Culinária Aconchegante Lo-Fi",
        "bpm": 96.0,
        "chords": [
            ("F2", ["F3", "A3", "C4", "E4"]),
            ("G2", ["G3", "B3", "D4", "F4"]),
            ("E2", ["E3", "G3", "B3", "D4"]),
            ("A2", ["A3", "C4", "E4", "G4"]),
        ],
        "arp": ["E4", "G4", "C5", "A4", "G4", "E4", "D4", "C4"],
        "warm_tape": True,
        "pulse": 0.14,
    },
    "anime": {
        "name": "Anime / Fantasia Épica",
        "bpm": 122.0,
        "chords": [
            ("E2", ["E3", "G3", "B3", "E4"]),
            ("C2", ["C3", "E3", "G3", "C4"]),
            ("D2", ["D3", "F3", "A3", "D4"]),
            ("B2", ["B2", "E3", "G3", "B3"]),
        ],
        "arp": ["E4", "G4", "B4", "E5", "B4", "G4", "D5", "A4"],
        "warm_tape": False,
        "pulse": 0.34,
    },
    "viagens": {
        "name": "Paraíso Tropical & Viagens",
        "bpm": 98.0,
        "chords": [
            ("F2", ["F3", "A3", "C4", "E4"]),
            ("G2", ["G3", "B3", "D4", "G4"]),
            ("A2", ["A3", "C4", "E4", "G4"]),
            ("C2", ["C3", "E3", "G3", "B3"]),
        ],
        "arp": ["C5", "G4", "E4", "A4", "G4", "D4", "E4", "C5"],
        "warm_tape": True,
        "pulse": 0.16,
    },
    "humor_cartoon": {
        "name": "Comédia Cartoon Saltitante (Livre)",
        "bpm": 128.0,
        "chords": [
            ("C2", ["C3", "E3", "G3", "C4"]),
            ("A2", ["A3", "C4", "E4", "G4"]),
            ("F2", ["F3", "A3", "C4", "F4"]),
            ("G2", ["G3", "B3", "D4", "F4"]),
        ],
        "arp": ["C5", "E5", "G4", "A4", "F4", "D4", "G4", "B4"],
        "warm_tape": False,
        "pulse": 0.36,
    },
}


def generate_theme_music(genre: str, duration_sec: float, out_wav: Path) -> Path:
    """Sintetiza uma trilha instrumental estéreo suave e musical específica do nicho/gênero."""
    prof = GENRE_MUSIC_PROFILES.get((genre or "novela").lower(), GENRE_MUSIC_PROFILES["novela"])
    dur = max(4.0, float(duration_sec) + 1.0)
    n_samples = int(dur * SR)
    t = np.linspace(0.0, dur, n_samples, endpoint=False, dtype=np.float32)

    bpm = float(prof["bpm"])
    beat_sec = 60.0 / bpm
    bar_sec = beat_sec * 4.0
    chords = prof["chords"]
    arp_notes = prof["arp"]

    left = np.zeros(n_samples, dtype=np.float32)
    right = np.zeros(n_samples, dtype=np.float32)

    # 1. Camada de acordes quentes (pad estéreo com leve detune tipo synth analógico / Rhodes)
    n_bars = int(np.ceil(dur / bar_sec))
    for bar_idx in range(n_bars):
        start_s = int(bar_idx * bar_sec * SR)
        end_s = min(n_samples, int((bar_idx + 1) * bar_sec * SR))
        if start_s >= n_samples:
            break
        seg_len = end_s - start_s
        ts = np.linspace(0.0, seg_len / SR, seg_len, endpoint=False, dtype=np.float32)

        # Envelope suave de ataque e decaimento por compasso (evita cliques)
        env = np.ones(seg_len, dtype=np.float32)
        att = min(int(0.18 * SR), seg_len // 3)
        rel = min(int(0.25 * SR), seg_len // 3)
        if att > 0:
            env[:att] = np.linspace(0.0, 1.0, att, dtype=np.float32)
        if rel > 0:
            env[-rel:] = np.linspace(1.0, 0.0, rel, dtype=np.float32)

        bass_n, chord_ns = chords[bar_idx % len(chords)]
        bf = NOTES[bass_n]
        bass = (np.sin(2 * np.pi * bf * ts) * 0.65 + np.sin(2 * np.pi * (bf * 2) * ts) * 0.20) * env * 0.24
        left[start_s:end_s] += bass
        right[start_s:end_s] += bass

        pad_l = np.zeros(seg_len, dtype=np.float32)
        pad_r = np.zeros(seg_len, dtype=np.float32)
        for cn in chord_ns:
            f = NOTES[cn]
            # Leve chorus estéreo analógico (+/- 0.35% detune)
            w_l = np.sin(2 * np.pi * (f * 0.997) * ts) + 0.28 * np.sin(2 * np.pi * (f * 2.0) * ts)
            w_r = np.sin(2 * np.pi * (f * 1.003) * ts) + 0.28 * np.sin(2 * np.pi * (f * 2.0) * ts)
            pad_l += w_l
            pad_r += w_r
        scale_pad = 0.14 / max(1, len(chord_ns))
        left[start_s:end_s] += pad_l * env * scale_pad
        right[start_s:end_s] += pad_r * env * scale_pad

    # 2. Arpejo melódico suave (dá vida e ritmo sem competir com a narração!)
    step_sec = beat_sec / 2.0
    n_steps = int(np.ceil(dur / step_sec))
    for st_idx in range(n_steps):
        start_s = int(st_idx * step_sec * SR)
        note_dur = min(step_sec * 1.4, dur - st_idx * step_sec)
        if start_s >= n_samples or note_dur <= 0.05:
            break
        seg_len = min(n_samples - start_s, int(note_dur * SR))
        ts = np.linspace(0.0, seg_len / SR, seg_len, endpoint=False, dtype=np.float32)
        f = NOTES[arp_notes[st_idx % len(arp_notes)]]
        pluck_env = np.exp(-ts * 5.5).astype(np.float32)
        att_p = min(int(0.012 * SR), seg_len // 4)
        if att_p > 0:
            pluck_env[:att_p] *= np.linspace(0.0, 1.0, att_p, dtype=np.float32)
        tone = (np.sin(2 * np.pi * f * ts) + 0.22 * np.sin(2 * np.pi * f * 2 * ts)) * pluck_env * 0.09
        pan = 0.35 if (st_idx % 2 == 0) else 0.65
        left[start_s:start_s + seg_len] += tone * (1.0 - pan * 0.4)
        right[start_s:start_s + seg_len] += tone * (0.6 + pan * 0.4)

    # 3. Pulso rítmico sutil (kick suave sub-grave)
    pulse_amt = float(prof.get("pulse", 0.15))
    if pulse_amt > 0.01:
        n_beats = int(np.ceil(dur / beat_sec))
        for b_idx in range(n_beats):
            start_s = int(b_idx * beat_sec * SR)
            k_len = min(n_samples - start_s, int(0.14 * SR))
            if k_len <= 10:
                break
            ts = np.linspace(0.0, k_len / SR, k_len, endpoint=False, dtype=np.float32)
            freq_sweep = 110.0 * np.exp(-ts * 22.0) + 46.0
            phase = 2 * np.pi * np.cumsum(freq_sweep) / SR
            kick = np.sin(phase).astype(np.float32) * np.exp(-ts * 18.0).astype(np.float32) * (0.14 * pulse_amt)
            left[start_s:start_s + k_len] += kick
            right[start_s:start_s + k_len] += kick

    # 4. Textura analógica sutil de vinil/VHS para Retrô e Lo-Fi
    if prof.get("warm_tape"):
        rng = np.random.default_rng(42)
        hiss = rng.normal(0.0, 0.0028, n_samples).astype(np.float32)
        left += hiss
        right += hiss * 0.9

    # Fade in/out geral + normalização segura (-6 dBFS headroom)
    fi_n = min(int(0.8 * SR), n_samples // 4)
    fo_n = min(int(1.2 * SR), n_samples // 4)
    if fi_n > 0:
        ramp = np.linspace(0.0, 1.0, fi_n, dtype=np.float32)
        left[:fi_n] *= ramp
        right[:fi_n] *= ramp
    if fo_n > 0:
        ramp = np.linspace(1.0, 0.0, fo_n, dtype=np.float32)
        left[-fo_n:] *= ramp
        right[-fo_n:] *= ramp

    peak = float(max(np.max(np.abs(left)), np.max(np.abs(right)), 1e-6))
    gain = min(0.75 / peak, 1.5)
    stereo = np.stack([left * gain, right * gain], axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return out_wav
