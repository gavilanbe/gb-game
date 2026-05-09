#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sintetizador chiptune 4-canales al estilo Game Boy.

ARQUITECTURA
------------
  Ch1 - onda cuadrada  (arpegios / contramelodía)
  Ch2 - onda cuadrada  (melodía principal, duty distinto del Ch1)
  Ch3 - onda triangular (bajo)
  Ch4 - ruido          (batería: kick / snare / hi-hat)

PIPELINE POR NOTA
-----------------
  1. Se genera la forma de onda pura (cuadrada, triangular, sine, ruido).
  2. Se aplica un envolvente ADSR (Attack, Decay, Sustain, Release).
  3. Se escala por el volumen del canal.
  4. Se concatena en el canal.
  5. Todos los canales se mezclan (suma).
  6. Soft-clip para evitar distorsión digital.
  7. Conversión a PCM 16-bit y escritura WAV.

SECUENCIA
---------
  Cada canal es una lista [(nota, duración_en_semicorcheas), ...].
  La batería es un diccionario {posición_16: 'caracteres'} donde cada
  carácter es un tipo de golpe: k=kick, s=snare, h=hi-hat cerrado,
  H=hi-hat abierto.

Todas las composiciones son originales.
Reproducción: `afplay` (incluido en macOS).
"""
import os
import math
import struct
import wave
import subprocess
import threading
import atexit
import random

try:
    import numpy as _np
    import sounddevice as _sd
except Exception:
    _np = None
    _sd = None

SR = 22050
TMP = '/tmp/gb-game-audio'


# =============================================================
# Notas -> frecuencia (temperamento igual, A4 = 440 Hz)
# =============================================================
def note_freq(name):
    if not name or name == 'REST':
        return 0.0
    note = name[0]
    i = 1
    acc = 0
    if i < len(name) and name[i] in '#b':
        acc = 1 if name[i] == '#' else -1
        i += 1
    octave = int(name[i:])
    semis = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}[note] + acc
    midi = (octave + 1) * 12 + semis
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


# =============================================================
# Formas de onda
# =============================================================
def _square(freq, n, duty=0.5):
    if freq <= 0 or n <= 0:
        return [0.0] * max(n, 0)
    period = SR / freq
    pivot = period * duty
    return [1.0 if (i % period) < pivot else -1.0 for i in range(n)]

def _triangle(freq, n):
    if freq <= 0 or n <= 0:
        return [0.0] * max(n, 0)
    period = SR / freq
    return [4.0 * abs((i % period) / period - 0.5) - 1.0 for i in range(n)]

def _sine(freq, n):
    if freq <= 0 or n <= 0:
        return [0.0] * max(n, 0)
    omega = 2.0 * math.pi * freq / SR
    return [math.sin(omega * i) for i in range(n)]

def _noise(n):
    rng = random.Random()
    return [rng.uniform(-1.0, 1.0) for _ in range(n)]


# =============================================================
# Envolvente ADSR
# =============================================================
def _adsr(samples, attack=0.003, decay=0.05, sustain=0.7, release=0.04):
    n = len(samples)
    if n == 0:
        return samples
    a_n = max(1, int(SR * attack))
    d_n = max(1, int(SR * decay))
    r_n = max(1, int(SR * release))
    s_start = min(n, a_n + d_n)
    s_end = max(s_start, n - r_n)
    for i in range(n):
        if i < a_n:
            env = i / a_n
        elif i < s_start:
            env = 1.0 - ((i - a_n) / d_n) * (1.0 - sustain)
        elif i < s_end:
            env = sustain
        else:
            env = sustain * max(0.0, (n - i) / r_n)
        samples[i] *= env
    return samples

def _scale(samples, k):
    return [s * k for s in samples]

def _mix(*layers):
    if not layers:
        return []
    ml = max(len(l) for l in layers)
    out = [0.0] * ml
    for L in layers:
        for i in range(len(L)):
            out[i] += L[i]
    return out


# =============================================================
# Soft clip + escritura WAV 16-bit
# =============================================================
def _soft_clip(s):
    if -0.95 < s < 0.95:
        return s
    sign = 1.0 if s >= 0 else -1.0
    excess = abs(s) - 0.95
    return sign * (0.95 + 0.05 * math.tanh(excess * 5))

def _to_pcm16(samples):
    buf = bytearray(len(samples) * 2)
    for i, s in enumerate(samples):
        v = int(_soft_clip(s) * 30000)
        if v > 32767: v = 32767
        elif v < -32768: v = -32768
        buf[i*2:i*2+2] = struct.pack('<h', v)
    return bytes(buf)

def _write_wav(samples, path):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(_to_pcm16(samples))


def _read_wav_int16(path):
    if _np is None:
        return None
    with wave.open(path, 'rb') as w:
        raw = w.readframes(w.getnframes())
    return _np.frombuffer(raw, dtype='<i2')


# =============================================================
# Renderizado de canal
# =============================================================
def render_channel(notes, sixteenth_sec, wave_type, vol, duty=0.5,
                   attack=0.003, decay=0.05, sustain=0.7, release=0.04):
    """Lista de (nota, dur_en_16avos) -> muestras float.
    wave_type: 'square' | 'triangle' | 'sine'"""
    out = []
    for n_name, dur in notes:
        freq = n_name if isinstance(n_name, (int, float)) else note_freq(n_name)
        ns = max(1, int(SR * sixteenth_sec * dur))
        if freq <= 0:
            out.extend([0.0] * ns)
            continue
        if wave_type == 'square':
            s = _square(freq, ns, duty=duty)
        elif wave_type == 'triangle':
            s = _triangle(freq, ns)
        else:
            s = _sine(freq, ns)
        _adsr(s, attack, decay, sustain, release)
        if vol != 1.0:
            for i in range(ns):
                s[i] *= vol
        out.extend(s)
    return out


# =============================================================
# Batería — kick / snare / hi-hat sintetizados
# =============================================================
def _kick():
    # Cuerpo grave (sub 80 Hz descendente a 50 Hz) + click inicial
    body = _sine(80, int(SR * 0.12))
    # Pitch sweep descendente manual
    n = len(body)
    omega0 = 2*math.pi*80/SR
    omega1 = 2*math.pi*45/SR
    body = []
    phase = 0.0
    for i in range(n):
        t = i / n
        omega = omega0 * (1 - t) + omega1 * t
        phase += omega
        body.append(math.sin(phase))
    _adsr(body, 0.001, 0.025, 0.25, 0.08)
    body = _scale(body, 0.85)
    click = _noise(int(SR * 0.010))
    _adsr(click, 0.0005, 0.004, 0.0, 0.004)
    click = _scale(click, 0.45)
    return _mix(body, click)

def _snare():
    body = _sine(210, int(SR * 0.05))
    _adsr(body, 0.001, 0.02, 0.25, 0.03)
    body = _scale(body, 0.35)
    crack = _noise(int(SR * 0.07))
    _adsr(crack, 0.001, 0.02, 0.45, 0.05)
    crack = _scale(crack, 0.50)
    return _mix(body, crack)

def _hihat(open_hat=False):
    dur = 0.10 if open_hat else 0.025
    snd = _noise(int(SR * dur))
    _adsr(snd, 0.0005, 0.005, 0.0 if not open_hat else 0.3, 0.02)
    vol = 0.16 if not open_hat else 0.22
    return _scale(snd, vol)

def render_drums(pattern, sixteenth_sec, bars):
    """pattern: {0..15: 'k'/'s'/'h'/'H'} por compás. Repetido `bars` veces."""
    bar_samples = int(SR * sixteenth_sec * 16)
    total = bar_samples * bars
    out = [0.0] * total
    kick   = _kick()
    snare  = _snare()
    hh     = _hihat(False)
    hho    = _hihat(True)
    hits = {'k': kick, 's': snare, 'h': hh, 'H': hho}
    for bar in range(bars):
        for pos in range(16):
            t = bar * bar_samples + int(pos * sixteenth_sec * SR)
            for ch in pattern.get(pos, ''):
                snd = hits.get(ch)
                if not snd:
                    continue
                for i, v in enumerate(snd):
                    if t + i < total:
                        out[t + i] += v
    return out


# =============================================================
# COMPOSICIÓN · utilidades
# =============================================================
def sixteenth_at(bpm):
    """Segundos que dura una semicorchea a bpm negras/minuto."""
    return 60.0 / bpm / 4.0


def build_sequence(per_chord_pattern, chord_sequence):
    """Expande una progresión: para cada acorde en chord_sequence
    concatena el patrón correspondiente en per_chord_pattern[acorde]."""
    out = []
    for c in chord_sequence:
        out.extend(per_chord_pattern[c])
    return out


# =============================================================
# TEMA DE COMBATE · La menor, 156 BPM, 4 canales, 32 compases
# =============================================================
def tune_battle():
    """Salvaje: urgente y nervioso, con vuelta dominante para loop continuo."""
    bpm = 156
    six = sixteenth_at(bpm)

    # Progresión de 8 compases x4. El último E no resuelve dentro del WAV:
    # empuja al Am inicial cuando el tema vuelve a empezar.
    chord_seq = ['Am','Am','G','G','F','F','E','E'] * 4

    arp16 = {
        'Am': [('A4',1),('C5',1),('E5',1),('A5',1),
               ('E5',1),('C5',1),('A4',1),('E4',1)] * 2,
        'G':  [('G4',1),('B4',1),('D5',1),('G5',1),
               ('D5',1),('B4',1),('G4',1),('D4',1)] * 2,
        'F':  [('F4',1),('A4',1),('C5',1),('F5',1),
               ('C5',1),('A4',1),('F4',1),('C4',1)] * 2,
        'E':  [('E4',1),('G#4',1),('B4',1),('E5',1),
               ('B4',1),('G#4',1),('E4',1),('B3',1)] * 2,
    }
    ch1 = build_sequence(arp16, chord_seq)

    mel_A = [
        ('E5',2),('A5',2),('E5',2),('C5',2),
        ('A4',4),('E5',2),('C5',2),
        ('D5',2),('C5',2),('B4',2),('A4',2),
        ('B4',4),('E5',2),('A5',2),
    ]
    mel_B = [
        ('D5',2),('G5',2),('D5',2),('B4',2),
        ('G4',4),('D5',2),('B4',2),
        ('C5',2),('B4',2),('A4',2),('G4',2),
        ('A4',4),('D5',2),('G5',2),
    ]
    mel_C = [
        ('C5',2),('F5',2),('C5',2),('A4',2),
        ('F4',4),('C5',2),('A4',2),
        ('Bb4',2),('A4',2),('G4',2),('F4',2),
        ('G4',4),('C5',2),('F5',2),
    ]
    mel_D = [
        ('B4',2),('E5',2),('B4',2),('G#4',2),
        ('E4',4),('B4',2),('G#4',2),
        ('F5',2),('E5',2),('D5',2),('B4',2),
        ('G#4',4),('B4',2),('E5',2),
    ]
    mel_Ap = [
        ('E5',2),('A5',2),('C6',2),('A5',2),
        ('E5',4),('A5',2),('E5',2),
        ('F5',2),('E5',2),('D5',2),('C5',2),
        ('B4',4),('E5',2),('A5',2),
    ]
    mel_Bp = [
        ('D5',2),('G5',2),('B5',2),('G5',2),
        ('D5',4),('G5',2),('D5',2),
        ('E5',2),('D5',2),('C5',2),('B4',2),
        ('A4',4),('D5',2),('G5',2),
    ]
    mel_Cp = [
        ('C5',2),('F5',2),('A5',2),('F5',2),
        ('C5',4),('F5',2),('C5',2),
        ('D5',2),('C5',2),('Bb4',2),('A4',2),
        ('G4',4),('C5',2),('F5',2),
    ]
    mel_Dp = [
        ('B4',2),('E5',2),('G#5',2),('E5',2),
        ('B4',4),('E5',2),('G#5',2),
        ('A5',2),('G#5',2),('F5',2),('E5',2),
        ('D5',4),('B4',2),('E5',2),
    ]
    mel_break_A = [
        ('A4',2),('REST',2),('C5',2),('E5',2),
        ('A5',4),('E5',4),
        ('C5',2),('REST',2),('E5',2),('A5',2),
        ('B5',4),('A5',4),
    ]
    mel_break_B = [
        ('G4',2),('REST',2),('B4',2),('D5',2),
        ('G5',4),('D5',4),
        ('B4',2),('REST',2),('D5',2),('G5',2),
        ('A5',4),('G5',4),
    ]
    mel_break_C = [
        ('F4',2),('REST',2),('A4',2),('C5',2),
        ('F5',4),('C5',4),
        ('A4',2),('REST',2),('C5',2),('F5',2),
        ('G5',4),('F5',4),
    ]
    mel_break_D = [
        ('E4',2),('REST',2),('G#4',2),('B4',2),
        ('E5',4),('B4',4),
        ('G#4',2),('REST',2),('B4',2),('E5',2),
        ('F5',4),('E5',4),
    ]
    mel_turn_A = [
        ('E5',2),('A5',2),('C6',2),('E6',2),
        ('C6',4),('A5',2),('E5',2),
        ('C6',2),('A5',2),('E5',2),('C5',2),
        ('B4',4),('A4',4),
    ]
    mel_turn_B = [
        ('D5',2),('G5',2),('B5',2),('D6',2),
        ('B5',4),('G5',2),('D5',2),
        ('C6',2),('B5',2),('A5',2),('G5',2),
        ('A5',4),('G5',4),
    ]
    mel_turn_C = [
        ('C5',2),('F5',2),('A5',2),('C6',2),
        ('A5',4),('F5',2),('C5',2),
        ('D5',2),('C5',2),('Bb4',2),('A4',2),
        ('G4',4),('F4',4),
    ]
    mel_turn_D = [
        ('B4',2),('E5',2),('G#5',2),('B5',2),
        ('G#5',4),('E5',2),('B4',2),
        ('E5',2),('G#5',2),('B5',2),('E6',2),
        ('D6',4),('G#5',4),
    ]

    ch2 = (
        mel_A + mel_B + mel_C + mel_D +
        mel_Ap + mel_Bp + mel_Cp + mel_Dp +
        mel_break_A + mel_break_B + mel_break_C + mel_break_D +
        mel_turn_A + mel_turn_B + mel_turn_C + mel_turn_D
    )

    bass_per = {
        'Am': [('A2',2),('A2',2),('E3',2),('A2',2),
               ('A2',2),('E3',2),('A2',2),('A2',2)],
        'G':  [('G2',2),('G2',2),('D3',2),('G2',2),
               ('G2',2),('D3',2),('G2',2),('G2',2)],
        'F':  [('F2',2),('F2',2),('C3',2),('F2',2),
               ('F2',2),('C3',2),('F2',2),('F2',2)],
        'E':  [('E2',2),('E2',2),('B2',2),('E2',2),
               ('E2',2),('B2',2),('E2',2),('G#2',2)],
    }
    ch3 = build_sequence(bass_per, chord_seq)

    drum_pattern = {
        0:  'kh',
        2:  'h',
        4:  'sh',
        6:  'h',
        8:  'kh',
        10: 'h',
        12: 'sh',
        14: 'H',
    }

    a1 = render_channel(ch1, six, 'square', vol=0.078, duty=0.25,
                        attack=0.001, decay=0.04, sustain=0.4, release=0.02)
    a2 = render_channel(ch2, six, 'square', vol=0.132, duty=0.5,
                        attack=0.003, decay=0.06, sustain=0.75, release=0.06)
    a3 = render_channel(ch3, six, 'triangle', vol=0.132,
                        attack=0.004, decay=0.05, sustain=0.7, release=0.05)
    a4 = _scale(render_drums(drum_pattern, six, bars=32), 0.72)

    return _mix(a1, a2, a3, a4)


# =============================================================
# TEMA DEL MUNDO · Do mayor, 112 BPM, 3 canales + hi-hats suaves
# =============================================================
def tune_overworld():
    bpm = 112
    six = sixteenth_at(bpm)

    # 16 compases, progresión: C Am F G | C Am Dm G | F C G C | Am F G C
    chord_seq = ['C','Am','F','G','C','Am','Dm','G',
                 'F','C','G','C','Am','F','G','C']

    # --- Ch2: melodía cantable, 4 notas por compás mayormente ---
    mel_per = {
        'C':  [('E5',4),('G5',4),('E5',4),('C5',4)],
        'Am': [('E5',4),('A5',4),('C5',4),('A4',4)],
        'F':  [('F5',4),('A5',4),('F5',4),('C5',4)],
        'G':  [('D5',4),('G5',4),('B4',4),('D5',4)],
        'Dm': [('F5',4),('A5',4),('D5',4),('A4',4)],
    }
    # Variación suave en la segunda mitad (desciende)
    mel_alt = {
        'F':  [('C5',2),('F5',2),('A5',4),('F5',4),('C5',4)],
        'C':  [('G4',2),('C5',2),('E5',4),('G5',4),('C5',4)],
        'G':  [('B4',2),('D5',2),('G5',4),('D5',4),('B4',4)],
        'Am': [('C5',2),('E5',2),('A5',4),('E5',4),('C5',4)],
    }
    ch2 = []
    for i, c in enumerate(chord_seq):
        if i >= 8 and c in mel_alt:
            ch2.extend(mel_alt[c])
        else:
            ch2.extend(mel_per[c])

    # --- Ch1: arpegios tenues, 8 notas de 2-16ths ---
    arp_per = {
        'C':  [('C4',2),('E4',2),('G4',2),('E4',2),
               ('C4',2),('E4',2),('G4',2),('E4',2)],
        'Am': [('A3',2),('C4',2),('E4',2),('C4',2),
               ('A3',2),('C4',2),('E4',2),('C4',2)],
        'F':  [('F3',2),('A3',2),('C4',2),('A3',2),
               ('F3',2),('A3',2),('C4',2),('A3',2)],
        'G':  [('G3',2),('B3',2),('D4',2),('B3',2),
               ('G3',2),('B3',2),('D4',2),('B3',2)],
        'Dm': [('D3',2),('F3',2),('A3',2),('F3',2),
               ('D3',2),('F3',2),('A3',2),('F3',2)],
    }
    ch1 = build_sequence(arp_per, chord_seq)

    # --- Ch3: bajo caminante ---
    bass_per = {
        'C':  [('C3',4),('G2',4),('C3',4),('E3',4)],
        'Am': [('A2',4),('E3',4),('A2',4),('C3',4)],
        'F':  [('F2',4),('C3',4),('F2',4),('A2',4)],
        'G':  [('G2',4),('D3',4),('G2',4),('B2',4)],
        'Dm': [('D3',4),('A2',4),('D3',4),('F3',4)],
    }
    ch3 = build_sequence(bass_per, chord_seq)

    # --- Ch4: sólo hi-hats en cada corchea, suaves ---
    drum_pattern = {i: 'h' for i in range(0, 16, 2)}

    a1 = render_channel(ch1, six, 'square', vol=0.06, duty=0.125,
                        attack=0.005, decay=0.08, sustain=0.5, release=0.05)
    a2 = render_channel(ch2, six, 'square', vol=0.13, duty=0.5,
                        attack=0.006, decay=0.08, sustain=0.72, release=0.08)
    a3 = render_channel(ch3, six, 'triangle', vol=0.11,
                        attack=0.005, decay=0.06, sustain=0.7, release=0.05)
    a4 = render_drums(drum_pattern, six, bars=16)

    return _mix(a1, a2, a3, a4)


# =============================================================
# TÍTULO · atmosférico, Do mayor, 84 BPM, 2 canales
# =============================================================
def tune_title():
    bpm = 84
    six = sixteenth_at(bpm)
    # 8 compases, I - vi - IV - V | vi - IV - V - I
    chord_seq = ['C','Am','F','G','Am','F','G','C']

    mel_per = {
        'C':  [('G4',8),('E5',4),('C5',4)],
        'Am': [('E5',8),('C5',4),('A4',4)],
        'F':  [('A4',8),('F5',4),('C5',4)],
        'G':  [('B4',8),('G5',4),('D5',4)],
    }
    ch2 = build_sequence(mel_per, chord_seq)

    bass_per = {
        'C':  [('C3',16)],
        'Am': [('A2',16)],
        'F':  [('F2',16)],
        'G':  [('G2',16)],
    }
    ch3 = build_sequence(bass_per, chord_seq)

    a2 = render_channel(ch2, six, 'square', vol=0.14, duty=0.5,
                        attack=0.01, decay=0.1, sustain=0.8, release=0.15)
    a3 = render_channel(ch3, six, 'triangle', vol=0.12,
                        attack=0.01, decay=0.08, sustain=0.75, release=0.12)
    return _mix(a2, a3)


# =============================================================
# VICTORIA · fanfarria corta, Do mayor, 144 BPM
# =============================================================
def tune_victory():
    bpm = 144
    six = sixteenth_at(bpm)

    # Arpegio ascendente + figura rítmica final
    ch1 = [
        ('C5',1),('E5',1),('G5',1),('C6',1),
        ('E5',1),('G5',1),('C6',1),('E6',1),
        ('REST',2),
        ('G5',2),('E5',2),('C5',2),
        ('REST',2),('G5',2),('C6',4),
    ]
    ch2 = [
        ('REST',4),
        ('C5',2),('E5',2),('G5',4),
        ('E5',2),('G5',2),('C6',8),
        ('G5',4),
    ]
    ch3 = [
        ('C3',4),('C3',4),
        ('G2',2),('C3',2),
        ('F3',2),('G3',2),
        ('C3',8),
    ]
    drum = {0:'k', 4:'s', 8:'k', 12:'sH'}

    a1 = render_channel(ch1, six, 'square', vol=0.11, duty=0.25,
                        attack=0.001, decay=0.03, sustain=0.6, release=0.03)
    a2 = render_channel(ch2, six, 'square', vol=0.15, duty=0.5,
                        attack=0.003, decay=0.05, sustain=0.8, release=0.06)
    a3 = render_channel(ch3, six, 'triangle', vol=0.13,
                        attack=0.005, decay=0.05, sustain=0.7, release=0.08)
    a4 = render_drums(drum, six, bars=2)
    return _mix(a1, a2, a3, a4)


def tune_capture_fanfare():
    """Captura: hook corto en Sol Mayor (~2.1s). Arpegio ascendente, cadencia
    breve y nota alta sostenida — al estilo 'item get' clásico."""
    bpm = 168
    six = sixteenth_at(bpm)

    # Lead: arpegio rápido G-B-D-G, escalón al D7, cadencia y hold en G6
    ch1 = [
        ('G5',1),('B5',1),('D6',1),('G6',1),    # arpegio (4)
        ('D6',1),('G6',1),('B6',1),('D7',1),    # arpegio alto (4)
        ('B6',2),('A6',2),                       # cadencia descendente (4)
        ('G6',12),                                # hold final (12)
    ]
    # Mid: entra en el segundo beat con armonía paralela y sostiene la tónica
    ch2 = [
        ('REST',8),
        ('G5',2),('B5',2),('D6',2),('G6',2),    # arpegio en eco (8)
        ('D6',8),                                 # acompaña el hold (8)
    ]
    # Bass: I - V - I
    ch3 = [
        ('G3',8),
        ('D3',8),
        ('G3',8),
    ]
    # Solo el primer compás de batería; el hold queda limpio
    drum = {0:'k', 4:'h', 8:'s', 12:'kh'}

    a1 = render_channel(ch1, six, 'square', vol=0.115, duty=0.25,
                        attack=0.001, decay=0.03, sustain=0.65, release=0.04)
    a2 = render_channel(ch2, six, 'square', vol=0.090, duty=0.5,
                        attack=0.004, decay=0.05, sustain=0.78, release=0.07)
    a3 = render_channel(ch3, six, 'triangle', vol=0.105,
                        attack=0.005, decay=0.06, sustain=0.72, release=0.09)
    a4 = _scale(render_drums(drum, six, bars=1), 0.42)
    return _mix(a1, a2, a3, a4)


def tune_trainer_victory():
    """Victoria contra NPC: hook breve y triunfal en La Mayor (~2.3s).
    Hits punchy + arpegio rápido + nota alta sostenida."""
    bpm = 180
    six = sixteenth_at(bpm)

    # Lead: stinger A6, arpegio ascendente, cadencia y hold
    ch1 = [
        ('A5',2),('REST',1),('A5',1),           # llamada (4)
        ('A5',1),('C#6',1),('E6',1),('A6',1),   # arpegio A mayor (4)
        ('B6',2),('A6',2),                       # cadencia (4)
        ('A6',16),                                # hold heroico (16)
    ]
    # Mid: armoniza tercera abajo, hold en E5 (V) que tensiona el final
    ch2 = [
        ('C#5',2),('REST',1),('C#5',1),
        ('C#5',1),('E5',1),('A5',1),('C#6',1),
        ('E6',2),('C#6',2),
        ('E5',16),
    ]
    # Bass triangle: I - V - I marcado
    ch3 = [
        ('A3',4),
        ('A3',4),
        ('E3',4),
        ('A3',4),
        ('A3',8),('E3',8),
    ]
    # Batería pegando en cada hit, hat en el hold
    drum = {
        0:'k', 4:'sH',
        8:'k', 12:'s',
    }

    a1 = render_channel(ch1, six, 'square', vol=0.110, duty=0.125,
                        attack=0.001, decay=0.025, sustain=0.55, release=0.04)
    a2 = render_channel(ch2, six, 'square', vol=0.085, duty=0.5,
                        attack=0.002, decay=0.05, sustain=0.74, release=0.07)
    a3 = render_channel(ch3, six, 'triangle', vol=0.115,
                        attack=0.003, decay=0.05, sustain=0.72, release=0.08)
    a4 = _scale(render_drums(drum, six, bars=1), 0.50)
    return _mix(a1, a2, a3, a4)


# =============================================================
# SFX · sintetizados con el mismo pipeline
# =============================================================
def sfx_cursor():
    s = _square(880, int(SR * 0.035), duty=0.5)
    _adsr(s, 0.001, 0.008, 0.3, 0.015)
    return _scale(s, 0.22)

def sfx_confirm():
    s1 = _square(659, int(SR * 0.04), duty=0.5)
    _adsr(s1, 0.001, 0.008, 0.3, 0.015)
    s2 = _square(988, int(SR * 0.06), duty=0.5)
    _adsr(s2, 0.001, 0.01, 0.3, 0.02)
    return _scale(s1 + s2, 0.22)

def sfx_cancel():
    s1 = _square(494, int(SR * 0.04), duty=0.25)
    _adsr(s1, 0.001, 0.008, 0.3, 0.02)
    s2 = _square(330, int(SR * 0.08), duty=0.25)
    _adsr(s2, 0.001, 0.015, 0.3, 0.03)
    return _scale(s1 + s2, 0.22)

def sfx_menu():
    s = _square(660, int(SR * 0.03), duty=0.5)
    _adsr(s, 0.001, 0.008, 0.3, 0.012)
    return _scale(s, 0.20)

def sfx_hit():
    # Mezcla sub + noise corto
    body = _sine(150, int(SR * 0.08))
    _adsr(body, 0.001, 0.02, 0.3, 0.03)
    noise = _noise(int(SR * 0.08))
    _adsr(noise, 0.001, 0.02, 0.3, 0.03)
    return _scale(_mix(_scale(body, 0.3), _scale(noise, 0.25)), 1.0)

def sfx_super():
    # Golpe contundente: noise + sub + sweep descendente
    bass = _sine(220, int(SR * 0.18))
    n = len(bass)
    # sweep manual
    bass = []
    phase = 0.0
    for i in range(n):
        t = i / n
        f = 260 - 180 * t
        omega = 2*math.pi*f/SR
        phase += omega
        bass.append(math.sin(phase))
    _adsr(bass, 0.001, 0.03, 0.5, 0.05)
    bass = _scale(bass, 0.4)
    crash = _noise(int(SR * 0.25))
    _adsr(crash, 0.002, 0.04, 0.35, 0.10)
    crash = _scale(crash, 0.28)
    return _mix(bass, crash)

def sfx_damage():
    s = _noise(int(SR * 0.20))
    _adsr(s, 0.001, 0.02, 0.4, 0.08)
    return _scale(s, 0.32)

def sfx_faint():
    # Sweep descendente tipo "uuuyyyy"
    n = int(SR * 0.55)
    out = [0.0] * n
    phase = 0.0
    for i in range(n):
        t = i / n
        f = 440 * (1.0 - t) + 80 * t
        omega = 2*math.pi*f/SR
        phase += omega
        # cuadrada desde fase
        out[i] = 1.0 if (phase % (2*math.pi)) < math.pi else -1.0
    _adsr(out, 0.005, 0.1, 0.7, 0.15)
    return _scale(out, 0.18)

def sfx_levelup():
    # Arpegio ascendente rápido
    notes = [('C5',2),('E5',2),('G5',2),('C6',2),('E6',4)]
    six = sixteenth_at(300)  # fast
    return render_channel(notes, six, 'square', vol=0.22, duty=0.5,
                          attack=0.001, decay=0.015, sustain=0.6, release=0.04)

def sfx_item_get():
    """Mini fanfare de objeto: brillante, corto y distinto de confirmar."""
    six = sixteenth_at(360)
    lead = render_channel(
        [('G5', 1), ('B5', 1), ('D6', 1), ('G6', 3)],
        six, 'square', vol=0.20, duty=0.5,
        attack=0.001, decay=0.02, sustain=0.55, release=0.06)
    echo = [0.0] * int(SR * 0.035) + render_channel(
        [('D6', 1), ('G6', 2)],
        six, 'square', vol=0.11, duty=0.25,
        attack=0.001, decay=0.02, sustain=0.45, release=0.07)
    sparkle = _noise(int(SR * 0.09))
    _adsr(sparkle, 0.001, 0.015, 0.20, 0.04)
    sparkle = _scale(sparkle, 0.08)
    return _mix(lead, echo, sparkle)

def sfx_warp():
    # Sweep ascendente + noise
    n = int(SR * 0.28)
    out = [0.0] * n
    phase = 0.0
    for i in range(n):
        t = i / n
        f = 200 + 1400 * t
        omega = 2*math.pi*f/SR
        phase += omega
        out[i] = 1.0 if (phase % (2*math.pi)) < math.pi*0.6 else -1.0
    _adsr(out, 0.005, 0.05, 0.6, 0.12)
    return _scale(out, 0.18)

def sfx_step():
    s = _noise(int(SR * 0.03))
    _adsr(s, 0.001, 0.005, 0.3, 0.015)
    return _scale(s, 0.08)


def sfx_attack():
    """Swoosh corto: barrido descendente + ruido suave (~90 ms)."""
    n = int(SR * 0.09)
    sweep = [0.0] * n
    phase = 0.0
    for i in range(n):
        t = i / n
        f = 700 - 500 * t   # 700→200 Hz
        phase += 2 * math.pi * f / SR
        sweep[i] = 1.0 if (phase % (2*math.pi)) < math.pi * 0.5 else -1.0
    _adsr(sweep, 0.001, 0.02, 0.6, 0.04)
    sweep = _scale(sweep, 0.16)
    noise = _noise(n)
    _adsr(noise, 0.001, 0.02, 0.5, 0.04)
    noise = _scale(noise, 0.12)
    return _mix(sweep, noise)


def sfx_throw():
    """Lanzamiento del cepo: tono ascendente corto."""
    n = int(SR * 0.18)
    out = [0.0] * n
    phase = 0.0
    for i in range(n):
        t = i / n
        f = 200 + 600 * t   # 200→800 Hz
        phase += 2 * math.pi * f / SR
        out[i] = 1.0 if (phase % (2*math.pi)) < math.pi * 0.4 else -1.0
    _adsr(out, 0.002, 0.03, 0.5, 0.06)
    return _scale(out, 0.18)


def sfx_click():
    """Click metálico (cepo cerrándose)."""
    n = int(SR * 0.06)
    body = _square(900, n, duty=0.25)
    _adsr(body, 0.001, 0.01, 0.3, 0.03)
    body = _scale(body, 0.20)
    nz = _noise(int(SR * 0.02))
    _adsr(nz, 0.001, 0.005, 0.3, 0.01)
    nz = _scale(nz, 0.18)
    return body + [0.0] * 50 + nz


def sfx_encounter():
    """Pre-combate dramático: 2 sweeps exponenciales + tremolo sostenido alto.
    Duración total ~1.0 s para sincronizar con la transición visual."""
    def sweep_block(f0, f1, dur, duty=0.5):
        n = int(SR * dur)
        out = [0.0] * n
        phase = 0.0
        for i in range(n):
            t = i / n
            f = f0 * ((f1 / f0) ** t)
            phase += 2 * math.pi * f / SR
            out[i] = 1.0 if (phase % (2*math.pi)) < math.pi * duty else -1.0
        return out

    s1 = sweep_block(180, 720, 0.25)
    _adsr(s1, 0.003, 0.04, 0.85, 0.03)
    s1 = _scale(s1, 0.18)

    gap1 = [0.0] * int(SR * 0.03)

    s2 = sweep_block(330, 1320, 0.28)
    _adsr(s2, 0.003, 0.04, 0.85, 0.03)
    s2 = _scale(s2, 0.16)

    gap2 = [0.0] * int(SR * 0.03)

    # Tremolo de dos notas altas alternando (18 ms por nota)
    ns3 = int(SR * 0.40)
    s3 = [0.0] * ns3
    block_len = int(SR * 0.018)
    phase = 0.0
    for i in range(ns3):
        block = i // block_len
        f = 1760.0 if (block % 2 == 0) else 1320.0
        phase += 2 * math.pi * f / SR
        s3[i] = 1.0 if (phase % (2*math.pi)) < math.pi * 0.4 else -1.0
    _adsr(s3, 0.005, 0.03, 0.8, 0.15)
    s3 = _scale(s3, 0.15)

    return s1 + gap1 + s2 + gap2 + s3


def sfx_textbox():
    """Bip muy corto para acompañar el typewriter."""
    s = _square(1320, int(SR * 0.010), duty=0.5)
    _adsr(s, 0.001, 0.003, 0.3, 0.004)
    return _scale(s, 0.07)


def sfx_door():
    """Dos clicks secos tipo puerta abriendo."""
    n = int(SR * 0.05)
    s1 = _square(180, n, duty=0.3)
    _adsr(s1, 0.002, 0.015, 0.3, 0.02)
    s1 = _scale(s1, 0.22)
    gap = [0.0] * int(SR * 0.05)
    s2 = _square(240, n, duty=0.3)
    _adsr(s2, 0.002, 0.015, 0.3, 0.02)
    s2 = _scale(s2, 0.22)
    return s1 + gap + s2


def sfx_heal():
    """Arpegio ascendente suave, triangular."""
    notes = [('C5', 2), ('E5', 2), ('G5', 2), ('C6', 4)]
    six = sixteenth_at(200)
    return render_channel(notes, six, 'triangle', vol=0.22,
                          attack=0.01, decay=0.05, sustain=0.75, release=0.12)


def sfx_select():
    """Beep más agudo que cursor, para confirmar selección."""
    s = _square(1046, int(SR * 0.025), duty=0.5)
    _adsr(s, 0.001, 0.005, 0.3, 0.012)
    return _scale(s, 0.18)


# =============================================================
# Catálogo
# =============================================================
def tune_town():
    """Villa Brezo: cálida y caminable. Sol Mayor, 112 BPM, 4 canales.

    Comparte el motivo melódico con `tune_interior`, pero aquí respira como
    tema de plaza: bajo andante, arpegio luminoso y percusión de paseo.
    """
    bpm = 112
    six = sixteenth_at(bpm)
    chord_seq = ['G','D','Em','C','G','Bm','C','D',
                 'G','D','Em','C','Am','C','D','G']

    motif_a = [
        ('G4',2),('B4',2),('D5',2),('E5',2),
        ('D5',4),('B4',2),('A4',2),
    ]
    motif_b = [
        ('G4',2),('A4',2),('B4',2),('D5',2),
        ('E5',4),('D5',4),
    ]
    motif_c = [
        ('E5',2),('D5',2),('B4',2),('G4',2),
        ('A4',4),('B4',2),('D5',2),
    ]
    motif_d = [
        ('C5',2),('B4',2),('A4',2),('G4',2),
        ('A4',4),('D5',4),
    ]
    motif_e = [
        ('G4',2),('B4',2),('D5',2),('G5',2),
        ('F#5',4),('D5',4),
    ]
    motif_f = [
        ('E5',2),('G5',2),('F#5',2),('E5',2),
        ('D5',4),('B4',4),
    ]
    motif_g = [
        ('C5',2),('E5',2),('D5',2),('C5',2),
        ('B4',4),('A4',4),
    ]
    motif_h = [
        ('D5',2),('E5',2),('F#5',2),('A5',2),
        ('G5',8),
    ]
    ch2 = motif_a + motif_b + motif_c + motif_d + motif_e + motif_f + motif_g + motif_h
    ch2 += motif_a + motif_b + motif_c + motif_d + motif_g + motif_c + motif_d + motif_h

    arp_per = {
        'G':  [('G4',2),('B4',2),('D5',2),('B4',2),
               ('G4',2),('B4',2),('D5',2),('E5',2)],
        'D':  [('D4',2),('F#4',2),('A4',2),('F#4',2),
               ('D4',2),('F#4',2),('A4',2),('D5',2)],
        'Em': [('E4',2),('G4',2),('B4',2),('G4',2),
               ('E4',2),('G4',2),('B4',2),('D5',2)],
        'C':  [('C4',2),('E4',2),('G4',2),('E4',2),
               ('C4',2),('E4',2),('G4',2),('B4',2)],
        'Bm': [('B3',2),('D4',2),('F#4',2),('D4',2),
               ('B3',2),('D4',2),('F#4',2),('A4',2)],
        'Am': [('A3',2),('C4',2),('E4',2),('C4',2),
               ('A3',2),('C4',2),('E4',2),('G4',2)],
    }
    bass_per = {
        'G':  [('G2',4),('D3',4),('B2',4),('D3',4)],
        'D':  [('D2',4),('A2',4),('F#2',4),('A2',4)],
        'Em': [('E2',4),('B2',4),('G2',4),('B2',4)],
        'C':  [('C3',4),('G2',4),('E3',4),('G2',4)],
        'Bm': [('B2',4),('F#2',4),('D3',4),('F#2',4)],
        'Am': [('A2',4),('E3',4),('C3',4),('E3',4)],
    }
    ch1 = build_sequence(arp_per, chord_seq)
    ch3 = build_sequence(bass_per, chord_seq)
    drum_pattern = {0:'h', 2:'h', 4:'kh', 6:'h',
                    8:'h', 10:'h', 12:'kh', 14:'h'}
    a1 = render_channel(ch1, six, 'square', vol=0.055, duty=0.125,
                        attack=0.004, decay=0.065, sustain=0.48, release=0.045)
    a2 = render_channel(ch2, six, 'square', vol=0.125, duty=0.5,
                        attack=0.006, decay=0.085, sustain=0.76, release=0.08)
    a3 = render_channel(ch3, six, 'triangle', vol=0.105,
                        attack=0.006, decay=0.06, sustain=0.72, release=0.06)
    a4 = _scale(render_drums(drum_pattern, six, bars=16), 0.26)
    return _mix(a1, a2, a3, a4)


def tune_route():
    """Sendero Musgo: ruta verde, viva y caminable. Sol Mayor, 124 BPM."""
    bpm = 124
    six = sixteenth_at(bpm)
    chord_seq = [
        'G','D','Em','C','G','D','C','D',
        'G','Bm','Em','C','Am','C','D','G',
        'Em','C','G','D','C','Am','D','D',
    ]

    mel_main = {
        'G':  [('D5',2),('G5',2),('B5',2),('A5',2),('G5',4),('D5',4)],
        'D':  [('A4',2),('D5',2),('F#5',2),('A5',2),('G5',4),('F#5',4)],
        'Em': [('B4',2),('E5',2),('G5',2),('F#5',2),('E5',4),('B4',4)],
        'C':  [('G4',2),('C5',2),('E5',2),('D5',2),('C5',4),('G4',4)],
        'Bm': [('F#4',2),('B4',2),('D5',2),('E5',2),('D5',4),('B4',4)],
        'Am': [('A4',2),('C5',2),('E5',2),('D5',2),('C5',4),('A4',4)],
    }
    mel_lift = {
        'G':  [('G5',4),('B5',2),('A5',2),('G5',4),('D5',4)],
        'D':  [('F#5',4),('A5',2),('G5',2),('F#5',4),('D5',4)],
        'Em': [('E5',4),('G5',2),('B5',2),('A5',4),('G5',4)],
        'C':  [('C5',4),('E5',2),('G5',2),('F#5',4),('E5',4)],
        'Bm': [('B4',4),('D5',2),('F#5',2),('E5',4),('D5',4)],
        'Am': [('A4',4),('C5',2),('E5',2),('D5',4),('C5',4)],
    }
    mel_turn = {
        'G':  [('B5',2),('A5',2),('G5',2),('D5',2),('E5',4),('D5',4)],
        'D':  [('A5',2),('F#5',2),('D5',2),('F#5',2),('A5',4),('D6',4)],
        'Em': [('G5',2),('E5',2),('B4',2),('E5',2),('G5',4),('B5',4)],
        'C':  [('E5',2),('C5',2),('G4',2),('C5',2),('E5',4),('G5',4)],
        'Bm': [('D5',2),('B4',2),('F#4',2),('B4',2),('D5',4),('F#5',4)],
        'Am': [('C5',2),('A4',2),('E4',2),('A4',2),('C5',4),('E5',4)],
    }
    ch2 = []
    for i, chord in enumerate(chord_seq):
        if i >= 16:
            ch2.extend(mel_turn[chord])
        elif i >= 8:
            ch2.extend(mel_lift[chord])
        else:
            ch2.extend(mel_main[chord])

    arp_per = {
        'G':  [('G4',1),('B4',1),('D5',1),('G5',1),
               ('D5',1),('B4',1),('G4',1),('D4',1)] * 2,
        'D':  [('D4',1),('F#4',1),('A4',1),('D5',1),
               ('A4',1),('F#4',1),('D4',1),('A3',1)] * 2,
        'Em': [('E4',1),('G4',1),('B4',1),('E5',1),
               ('B4',1),('G4',1),('E4',1),('B3',1)] * 2,
        'C':  [('C4',1),('E4',1),('G4',1),('C5',1),
               ('G4',1),('E4',1),('C4',1),('G3',1)] * 2,
        'Bm': [('B3',1),('D4',1),('F#4',1),('B4',1),
               ('F#4',1),('D4',1),('B3',1),('F#3',1)] * 2,
        'Am': [('A3',1),('C4',1),('E4',1),('A4',1),
               ('E4',1),('C4',1),('A3',1),('E3',1)] * 2,
    }
    bass_per = {
        'G':  [('G2',2),('D3',2),('G2',2),('B2',2),
               ('G2',2),('D3',2),('B2',2),('D3',2)],
        'D':  [('D2',2),('A2',2),('D3',2),('F#2',2),
               ('D2',2),('A2',2),('F#2',2),('A2',2)],
        'Em': [('E2',2),('B2',2),('E3',2),('G2',2),
               ('E2',2),('B2',2),('G2',2),('B2',2)],
        'C':  [('C3',2),('G2',2),('C3',2),('E3',2),
               ('C3',2),('G2',2),('E3',2),('G2',2)],
        'Bm': [('B2',2),('F#2',2),('B2',2),('D3',2),
               ('B2',2),('F#2',2),('D3',2),('F#2',2)],
        'Am': [('A2',2),('E3',2),('A2',2),('C3',2),
               ('A2',2),('E3',2),('C3',2),('E3',2)],
    }
    ch1 = build_sequence(arp_per, chord_seq)
    ch3 = build_sequence(bass_per, chord_seq)
    drum_pattern = {0:'kh', 2:'h', 4:'sh', 6:'h',
                    8:'h', 10:'kh', 12:'sh', 14:'h'}
    a1 = render_channel(ch1, six, 'square', vol=0.055, duty=0.125,
                        attack=0.001, decay=0.035, sustain=0.42, release=0.022)
    a2 = render_channel(ch2, six, 'square', vol=0.124, duty=0.5,
                        attack=0.003, decay=0.065, sustain=0.74, release=0.075)
    a3 = render_channel(ch3, six, 'triangle', vol=0.115,
                        attack=0.004, decay=0.05, sustain=0.70, release=0.055)
    a4 = _scale(render_drums(drum_pattern, six, bars=24), 0.46)
    return _mix(a1, a2, a3, a4)


def tune_echo_valley():
    """Valle Eco: amplio y misterioso, con llamadas y respuestas. Mi menor."""
    bpm = 98
    six = sixteenth_at(bpm)
    chord_seq = [
        'Em','C','G','D','Em','C','Am','B',
        'Em','C','G','D','C','Am','B','B',
    ]

    call_per = {
        'Em': [('E5',4),('G5',2),('B5',2),('D6',4),('B5',4)],
        'C':  [('E5',4),('G5',2),('C6',2),('B5',4),('G5',4)],
        'G':  [('D5',4),('G5',2),('B5',2),('A5',4),('G5',4)],
        'D':  [('F#5',4),('A5',2),('D6',2),('C6',4),('A5',4)],
        'Am': [('E5',4),('A5',2),('C6',2),('B5',4),('A5',4)],
        'B':  [('F#5',4),('B5',2),('D#6',2),('C6',4),('B5',4)],
    }
    echo_per = {
        'Em': [('REST',4),('B4',4),('G4',4),('E4',4)],
        'C':  [('REST',4),('G4',4),('E4',4),('C4',4)],
        'G':  [('REST',4),('D5',4),('B4',4),('G4',4)],
        'D':  [('REST',4),('A4',4),('F#4',4),('D4',4)],
        'Am': [('REST',4),('E5',4),('C5',4),('A4',4)],
        'B':  [('REST',4),('F#5',4),('D#5',4),('B4',4)],
    }
    bass_per = {
        'Em': [('E2',8),('B2',8)],
        'C':  [('C3',8),('G2',8)],
        'G':  [('G2',8),('D3',8)],
        'D':  [('D2',8),('A2',8)],
        'Am': [('A2',8),('E3',8)],
        'B':  [('B2',8),('F#2',8)],
    }

    ch2 = build_sequence(call_per, chord_seq)
    ch1 = build_sequence(echo_per, chord_seq)
    ch3 = build_sequence(bass_per, chord_seq)
    pulse = {0:'h', 4:'h', 8:'h', 12:'H'}
    a1 = render_channel(ch1, six, 'square', vol=0.045, duty=0.125,
                        attack=0.012, decay=0.10, sustain=0.58, release=0.18)
    a2 = render_channel(ch2, six, 'square', vol=0.108, duty=0.5,
                        attack=0.010, decay=0.09, sustain=0.76, release=0.16)
    a3 = render_channel(ch3, six, 'triangle', vol=0.095,
                        attack=0.012, decay=0.10, sustain=0.74, release=0.16)
    a4 = _scale(render_drums(pulse, six, bars=16), 0.20)
    return _mix(a1, a2, a3, a4)


def tune_interior():
    """Casas e interiores: la misma memoria de Villa Brezo, en voz baja."""
    bpm = 84
    six = sixteenth_at(bpm)
    chord_seq = ['G','D','Em','C','G','Bm','C','D',
                 'G','D','Em','C','G','Em','C','G']

    ch2 = [
        ('G4',4),('B4',4),('D5',4),('E5',4),
        ('D5',8),('B4',4),('A4',4),
        ('G4',4),('A4',4),('B4',4),('D5',4),
        ('E5',6),('REST',2),('D5',8),
        ('E5',4),('D5',4),('B4',4),('G4',4),
        ('A4',8),('B4',4),('D5',4),
        ('C5',4),('B4',4),('A4',4),('G4',4),
        ('A4',6),('REST',2),('D5',8),
        ('G4',8),('B4',4),('D5',4),
        ('F#5',4),('E5',4),('D5',4),('B4',4),
        ('E5',4),('D5',4),('B4',4),('A4',4),
        ('G4',8),('E4',4),('G4',4),
        ('B4',4),('D5',4),('G5',4),('F#5',4),
        ('E5',8),('D5',4),('B4',4),
        ('C5',4),('E5',4),('D5',4),('C5',4),
        ('B4',8),('G4',8),
    ]
    ch1_per = {
        'G':  [('REST',4),('D5',4),('B4',4),('D5',4)],
        'D':  [('REST',4),('A4',4),('F#4',4),('A4',4)],
        'Em': [('REST',4),('B4',4),('G4',4),('B4',4)],
        'C':  [('REST',4),('G4',4),('E4',4),('G4',4)],
        'Bm': [('REST',4),('F#4',4),('D4',4),('F#4',4)],
    }
    bass_per = {
        'G':  [('G2',8),('D3',8)],
        'D':  [('D2',8),('A2',8)],
        'Em': [('E2',8),('B2',8)],
        'C':  [('C3',8),('G2',8)],
        'Bm': [('B2',8),('F#2',8)],
    }
    ch1 = build_sequence(ch1_per, chord_seq)
    ch3 = build_sequence(bass_per, chord_seq)
    a1 = render_channel(ch1, six, 'square', vol=0.042, duty=0.125,
                        attack=0.018, decay=0.12, sustain=0.58, release=0.20)
    a2 = render_channel(ch2, six, 'square', vol=0.098, duty=0.5,
                        attack=0.018, decay=0.13, sustain=0.76, release=0.24)
    a3 = render_channel(ch3, six, 'triangle', vol=0.088,
                        attack=0.02, decay=0.14, sustain=0.72, release=0.22)
    return _mix(a1, a2, a3)


def tune_lab():
    """Laboratorio: curioso y limpio, con el motivo de Brezo en modo técnico."""
    bpm = 96
    six = sixteenth_at(bpm)
    chord_seq = ['G','D','Em','C','G','Bm','C','D',
                 'G','D','Em','C','Am','C','D','G']

    mel_per = {
        'G':  [('B4',2),('D5',2),('G5',4),('F#5',2),('E5',2),('D5',4)],
        'D':  [('A4',2),('D5',2),('F#5',4),('E5',2),('D5',2),('A4',4)],
        'Em': [('B4',2),('E5',2),('G5',4),('F#5',2),('E5',2),('B4',4)],
        'C':  [('G4',2),('C5',2),('E5',4),('D5',2),('C5',2),('G4',4)],
        'Bm': [('F#4',2),('B4',2),('D5',4),('C5',2),('B4',2),('F#4',4)],
        'Am': [('A4',2),('C5',2),('E5',4),('D5',2),('C5',2),('A4',4)],
    }
    arp_per = {
        'G':  [('G4',1),('B4',1),('D5',1),('G5',1),
               ('D5',1),('B4',1),('G4',1),('D4',1)] * 2,
        'D':  [('D4',1),('F#4',1),('A4',1),('D5',1),
               ('A4',1),('F#4',1),('D4',1),('A3',1)] * 2,
        'Em': [('E4',1),('G4',1),('B4',1),('E5',1),
               ('B4',1),('G4',1),('E4',1),('B3',1)] * 2,
        'C':  [('C4',1),('E4',1),('G4',1),('C5',1),
               ('G4',1),('E4',1),('C4',1),('G3',1)] * 2,
        'Bm': [('B3',1),('D4',1),('F#4',1),('B4',1),
               ('F#4',1),('D4',1),('B3',1),('F#3',1)] * 2,
        'Am': [('A3',1),('C4',1),('E4',1),('A4',1),
               ('E4',1),('C4',1),('A3',1),('E3',1)] * 2,
    }
    bass_per = {
        'G':  [('G2',8),('D3',8)],
        'D':  [('D2',8),('A2',8)],
        'Em': [('E2',8),('B2',8)],
        'C':  [('C3',8),('G2',8)],
        'Bm': [('B2',8),('F#2',8)],
        'Am': [('A2',8),('E3',8)],
    }
    tick = {0:'h', 4:'h', 8:'h', 12:'h'}

    ch1 = build_sequence(arp_per, chord_seq)
    ch2 = build_sequence(mel_per, chord_seq)
    ch3 = build_sequence(bass_per, chord_seq)
    a1 = render_channel(ch1, six, 'square', vol=0.042, duty=0.125,
                        attack=0.001, decay=0.035, sustain=0.42, release=0.025)
    a2 = render_channel(ch2, six, 'square', vol=0.110, duty=0.5,
                        attack=0.006, decay=0.08, sustain=0.74, release=0.09)
    a3 = render_channel(ch3, six, 'triangle', vol=0.090,
                        attack=0.008, decay=0.08, sustain=0.70, release=0.10)
    a4 = _scale(render_drums(tick, six, bars=16), 0.18)
    return _mix(a1, a2, a3, a4)


def tune_gym():
    """Gimnasio: tenso, percusivo. Mi menor, 145 BPM, 4 canales."""
    bpm = 145
    six = sixteenth_at(bpm)
    chord_seq = ['Em','Em','D','Em','C','D','Em','B'] * 2
    mel_per = {
        'Em': [('E5',1),('G5',1),('B5',1),('G5',1),
               ('E5',1),('B4',1),('G4',1),('E4',1),
               ('B4',2),('E5',2),('G5',2),('B5',2)],
        'D':  [('D5',1),('F#5',1),('A5',1),('F#5',1),
               ('D5',1),('A4',1),('F#4',1),('D4',1),
               ('A4',2),('D5',2),('F#5',2),('A5',2)],
        'C':  [('C5',1),('E5',1),('G5',1),('E5',1),
               ('C5',1),('G4',1),('E4',1),('C4',1),
               ('G4',2),('C5',2),('E5',2),('G5',2)],
        'B':  [('B4',1),('D5',1),('F#5',1),('D5',1),
               ('B4',1),('F#4',1),('D4',1),('B3',1),
               ('F#4',2),('B4',2),('D5',2),('F#5',2)],
    }
    bass_per = {
        'Em': [('E2',1),('E2',1),('B2',1),('E2',1)] * 4,
        'D':  [('D2',1),('D2',1),('A2',1),('D2',1)] * 4,
        'C':  [('C3',1),('C3',1),('G2',1),('C3',1)] * 4,
        'B':  [('B2',1),('B2',1),('F#3',1),('B2',1)] * 4,
    }
    ch2 = build_sequence(mel_per, chord_seq)
    ch3 = build_sequence(bass_per, chord_seq)
    drum_pattern = {0:'kh', 2:'h', 4:'sh', 6:'h',
                    8:'kh', 10:'kh', 12:'sh', 14:'sH'}
    a2 = render_channel(ch2, six, 'square', vol=0.14, duty=0.25,
                        attack=0.001, decay=0.03, sustain=0.55, release=0.04)
    a3 = render_channel(ch3, six, 'triangle', vol=0.16,
                        attack=0.001, decay=0.02, sustain=0.7, release=0.04)
    a4 = render_drums(drum_pattern, six, bars=16)
    return _mix(a2, a3, a4)


def tune_trainer_battle():
    """Entrenador: duelo enérgico con más desarrollo y loop de 32 compases."""
    bpm = 160
    six = sixteenth_at(bpm)
    chord_seq = ['Dm','Dm','Bb','C','Dm','F','C','A'] * 4

    arp_per = {
        'Dm': [('D4',1),('F4',1),('A4',1),('D5',1),
               ('A4',1),('F4',1),('D4',1),('A3',1)] * 2,
        'Bb': [('Bb3',1),('D4',1),('F4',1),('Bb4',1),
               ('F4',1),('D4',1),('Bb3',1),('F3',1)] * 2,
        'C':  [('C4',1),('E4',1),('G4',1),('C5',1),
               ('G4',1),('E4',1),('C4',1),('G3',1)] * 2,
        'F':  [('F3',1),('A3',1),('C4',1),('F4',1),
               ('C4',1),('A3',1),('F3',1),('C3',1)] * 2,
        'A':  [('A3',1),('C#4',1),('E4',1),('A4',1),
               ('E4',1),('C#4',1),('A3',1),('E3',1)] * 2,
    }
    bass_per = {
        'Dm': [('D2',2),('D2',2),('A2',2),('D2',2),
               ('D2',2),('A2',2),('D2',2),('A2',2)],
        'Bb': [('Bb2',2),('Bb2',2),('F3',2),('Bb2',2),
               ('Bb2',2),('F3',2),('Bb2',2),('F2',2)],
        'C':  [('C3',2),('C3',2),('G2',2),('C3',2),
               ('C3',2),('G2',2),('C3',2),('G2',2)],
        'F':  [('F2',2),('F2',2),('C3',2),('F2',2),
               ('F2',2),('C3',2),('F2',2),('C3',2)],
        'A':  [('A2',2),('A2',2),('E3',2),('A2',2),
               ('A2',2),('E3',2),('A2',2),('C#3',2)],
    }

    phrase_a = [
        ('A4',2),('D5',2),('F5',2),('E5',2),
        ('D5',4),('A4',2),('C5',2),
        ('D5',2),('F5',2),('A5',2),('F5',2),
        ('E5',4),('A4',2),('D5',2),
    ]
    phrase_b = [
        ('F5',2),('Bb5',2),('A5',2),('F5',2),
        ('D5',4),('F5',2),('Bb5',2),
        ('G5',2),('C6',2),('Bb5',2),('G5',2),
        ('E5',4),('G5',2),('C6',2),
    ]
    phrase_c = [
        ('A5',2),('F5',2),('D5',2),('F5',2),
        ('A5',2),('C6',2),('A5',4),
        ('C6',2),('A5',2),('F5',2),('C5',2),
        ('F5',4),('A5',4),
    ]
    phrase_d = [
        ('G5',2),('E5',2),('C5',2),('E5',2),
        ('G5',4),('C6',4),
        ('E5',2),('F5',2),('G5',2),('A5',2),
        ('C#6',4),('E5',4),
    ]
    phrase_a2 = [
        ('D5',2),('F5',2),('A5',2),('C6',2),
        ('A5',4),('F5',2),('D5',2),
        ('F5',2),('A5',2),('D6',2),('C6',2),
        ('A5',4),('F5',4),
    ]
    phrase_b2 = [
        ('Bb5',2),('A5',2),('F5',2),('D5',2),
        ('F5',4),('Bb5',4),
        ('C6',2),('Bb5',2),('G5',2),('E5',2),
        ('G5',4),('C6',4),
    ]
    phrase_c2 = [
        ('A5',2),('F5',2),('D5',2),('F5',2),
        ('A5',4),('D6',4),
        ('C6',2),('A5',2),('F5',2),('C5',2),
        ('F5',4),('A5',4),
    ]
    phrase_d2 = [
        ('G5',2),('E5',2),('C5',2),('E5',2),
        ('G5',4),('C6',4),
        ('A4',2),('C#5',2),('E5',2),('A5',2),
        ('G5',4),('E5',4),
    ]
    phrase_break_a = [
        ('D5',2),('REST',2),('D5',2),('F5',2),
        ('A5',4),('F5',4),
        ('C6',4),('A5',4),('F5',4),('D5',4),
    ]
    phrase_break_b = [
        ('Bb4',2),('REST',2),('D5',2),('F5',2),
        ('Bb5',4),('A5',4),
        ('C5',2),('REST',2),('E5',2),('G5',2),
        ('C6',4),('Bb5',4),
    ]
    phrase_break_c = [
        ('D5',2),('F5',2),('A5',2),('D6',2),
        ('C6',4),('A5',4),
        ('F5',2),('REST',2),('A5',2),('C6',2),
        ('A5',4),('F5',4),
    ]
    phrase_break_d = [
        ('E5',2),('G5',2),('C6',2),('G5',2),
        ('E5',4),('C5',4),
        ('C#5',2),('E5',2),('A5',2),('C#6',2),
        ('E6',4),('C#6',4),
    ]
    phrase_turn = [
        ('G5',2),('E5',2),('C5',2),('E5',2),
        ('G5',2),('C6',2),('Bb5',2),('G5',2),
        ('E5',2),('A5',2),('C#6',2),('E6',2),
        ('C#6',4),('E6',2),('C#6',2),
    ]
    ch2 = (
        phrase_a + phrase_b + phrase_c + phrase_d +
        phrase_a2 + phrase_b2 + phrase_c2 + phrase_d2 +
        phrase_break_a + phrase_break_b + phrase_break_c + phrase_break_d +
        phrase_a2 + phrase_b2 + phrase_c2 + phrase_turn
    )

    ch1 = build_sequence(arp_per, chord_seq)
    ch3 = build_sequence(bass_per, chord_seq)
    drum_pattern = {
        0:  'kh',
        2:  'h',
        4:  'sh',
        6:  'h',
        8:  'kh',
        10: 'h',
        12: 'sh',
        13: 'h',
        14: 'H',
    }

    a1 = render_channel(ch1, six, 'square', vol=0.07, duty=0.25,
                        attack=0.001, decay=0.035, sustain=0.45, release=0.02)
    a2 = render_channel(ch2, six, 'square', vol=0.14, duty=0.5,
                        attack=0.002, decay=0.05, sustain=0.74, release=0.05)
    a3 = render_channel(ch3, six, 'triangle', vol=0.14,
                        attack=0.002, decay=0.035, sustain=0.72, release=0.04)
    a4 = _scale(render_drums(drum_pattern, six, bars=32), 0.70)
    return _mix(a1, a2, a3, a4)


def tune_gym_battle():
    """Líder de gimnasio: combate solemne, agresivo y con loop largo."""
    bpm = 168
    six = sixteenth_at(bpm)

    # Rueda menor x4. El F# final queda suspendido para caer al Bm inicial.
    chord_seq = ['Bm','Bm','G','A','Bm','D','G','F#'] * 4

    arp_per = {
        'Bm': [('B4',1),('D5',1),('F#5',1),('B5',1),
               ('F#5',1),('D5',1),('B4',1),('F#4',1)] * 2,
        'G':  [('G4',1),('B4',1),('D5',1),('G5',1),
               ('D5',1),('B4',1),('G4',1),('D4',1)] * 2,
        'A':  [('A4',1),('C#5',1),('E5',1),('A5',1),
               ('E5',1),('C#5',1),('A4',1),('E4',1)] * 2,
        'D':  [('D4',1),('F#4',1),('A4',1),('D5',1),
               ('A4',1),('F#4',1),('D4',1),('A3',1)] * 2,
        'F#': [('F#4',1),('A#4',1),('C#5',1),('F#5',1),
               ('C#5',1),('A#4',1),('F#4',1),('C#4',1)] * 2,
    }

    bass_per = {
        'Bm': [('B2',1),('B2',1),('F#3',1),('B2',1)] * 4,
        'G':  [('G2',1),('G2',1),('D3',1),('G2',1)] * 4,
        'A':  [('A2',1),('A2',1),('E3',1),('A2',1)] * 4,
        'D':  [('D3',1),('D3',1),('A2',1),('D3',1)] * 4,
        'F#': [('F#2',1),('F#2',1),('C#3',1),('F#2',1)] * 4,
    }

    call = [
        ('B5',2),('F#5',1),('D5',1),('B4',2),('D5',2),
        ('F#5',2),('A5',2),('F#5',2),('D5',2),
        ('G5',2),('B5',1),('G5',1),('D5',2),('G5',2),
        ('A5',2),('C#6',2),('A5',2),('E5',2),
    ]
    answer = [
        ('B5',1),('A5',1),('F#5',2),('D5',2),('B4',2),
        ('D5',1),('F#5',1),('A5',2),('B5',4),
        ('A5',2),('F#5',2),('D5',2),('F#5',2),
        ('C#6',2),('A#5',2),('F#5',4),
    ]
    lift = [
        ('D6',2),('C#6',1),('B5',1),('A5',2),('F#5',2),
        ('G5',2),('A5',2),('B5',4),
        ('F#5',1),('G5',1),('A5',1),('B5',1),
        ('C#6',2),('D6',2),('E6',2),('C#6',2),('A5',4),
    ]
    cadence = [
        ('B5',2),('D6',2),('F#6',2),('D6',2),
        ('C#6',2),('A#5',2),('F#5',4),
        ('B5',1),('REST',1),('B5',1),('REST',1),
        ('A5',2),('F#5',2),('D5',4),('B4',4),
    ]
    call_hi = [
        ('B5',2),('D6',2),('B5',2),('F#5',2),
        ('D5',4),('F#5',2),('A5',2),
        ('G5',2),('B5',2),('D6',2),('B5',2),
        ('A5',4),('C#6',4),
    ]
    answer_hi = [
        ('B5',2),('A5',2),('F#5',2),('D5',2),
        ('B4',4),('D5',2),('F#5',2),
        ('A5',2),('C#6',2),('A#5',2),('F#5',2),
        ('C#5',4),('F#5',4),
    ]
    break_a = [
        ('B4',2),('REST',2),('B4',2),('D5',2),
        ('F#5',4),('B5',4),
        ('F#5',2),('REST',2),('D5',2),('F#5',2),
        ('A5',4),('F#5',4),
    ]
    break_b = [
        ('G4',2),('REST',2),('B4',2),('D5',2),
        ('G5',4),('B5',4),
        ('A4',2),('REST',2),('C#5',2),('E5',2),
        ('A5',4),('C#6',4),
    ]
    push = [
        ('B5',2),('F#5',2),('D5',2),('F#5',2),
        ('B5',2),('D6',2),('B5',2),('A5',2),
        ('D6',2),('A5',2),('F#5',2),('A5',2),
        ('D6',2),('E6',2),('D6',2),('C#6',2),
    ]
    turn = [
        ('G5',2),('B5',2),('D6',2),('G6',2),
        ('D6',4),('B5',2),('G5',2),
        ('F#5',2),('A#5',2),('C#6',2),('F#6',2),
        ('E6',4),('A#5',4),
    ]
    ch2 = (
        call + answer + lift + cadence +
        call_hi + answer_hi + lift + cadence +
        break_a + break_b + push + turn +
        call_hi + answer_hi + lift + turn
    )

    # Dobla golpes clave por debajo para dar sensación de "líder".
    counter = [
        ('REST',4),('B4',2),('D5',2),('F#5',4),('D5',4),
        ('REST',4),('G4',2),('B4',2),('D5',4),('E5',4),
        ('REST',4),('B4',2),('D5',2),('F#5',4),('A5',4),
        ('REST',4),('F#4',2),('A#4',2),('C#5',4),('F#5',4),
    ] * 8

    ch1 = build_sequence(arp_per, chord_seq)
    ch3 = build_sequence(bass_per, chord_seq)
    drum_pattern = {
        0:  'kh',
        2:  'h',
        3:  'h',
        4:  'sh',
        6:  'h',
        8:  'kkh',
        10: 'h',
        11: 'h',
        12: 'sh',
        14: 'sH',
    }

    a1 = render_channel(ch1, six, 'square', vol=0.040, duty=0.125,
                        attack=0.001, decay=0.025, sustain=0.42, release=0.018)
    a1b = render_channel(counter, six, 'square', vol=0.027, duty=0.25,
                         attack=0.002, decay=0.035, sustain=0.48, release=0.03)
    a2 = render_channel(ch2, six, 'square', vol=0.090, duty=0.5,
                        attack=0.002, decay=0.045, sustain=0.76, release=0.055)
    a3 = render_channel(ch3, six, 'triangle', vol=0.095,
                        attack=0.002, decay=0.025, sustain=0.72, release=0.04)
    a4 = _scale(render_drums(drum_pattern, six, bars=32), 0.36)
    return _mix(a1, a1b, a2, a3, a4)


TRACKS = {
    'overworld': tune_overworld,
    'town':      tune_town,
    'route':     tune_route,
    'echo_valley': tune_echo_valley,
    'interior':  tune_interior,
    'lab':       tune_lab,
    'gym':       tune_gym,
    'gym_battle': tune_gym_battle,
    'trainer_battle': tune_trainer_battle,
    'trainer_victory': tune_trainer_victory,
    'battle':    tune_battle,
    'capture_fanfare': tune_capture_fanfare,
    'victory':   tune_victory,
    'title':     tune_title,
}

SFX = {
    'cursor':    sfx_cursor,
    'confirm':   sfx_confirm,
    'cancel':    sfx_cancel,
    'menu':      sfx_menu,
    'hit':       sfx_hit,
    'super':     sfx_super,
    'damage':    sfx_damage,
    'faint':     sfx_faint,
    'levelup':   sfx_levelup,
    'item_get':  sfx_item_get,
    'warp':      sfx_warp,
    'step':      sfx_step,
    'encounter': sfx_encounter,
    'textbox':   sfx_textbox,
    'door':      sfx_door,
    'heal':      sfx_heal,
    'select':    sfx_select,
    'attack':    sfx_attack,
    'throw':     sfx_throw,
    'click':     sfx_click,
}


# =============================================================
# Reproductor (stream gapless si está disponible; afplay como fallback)
# =============================================================
class AudioPlayer:
    def __init__(self, enabled=True):
        self.enabled = enabled
        self.music_proc = None
        self.music_thread = None
        self.music_stream = None
        self.music_stop = None     # Event por thread (evita race al cambiar pista)
        self.current = None
        self._lock = threading.Lock()
        if enabled:
            os.makedirs(TMP, exist_ok=True)
            self._ensure_assets()
            atexit.register(self.shutdown)

    def _ensure_assets(self):
        for name, fn in TRACKS.items():
            p = os.path.join(TMP, f'{name}.wav')
            if not os.path.exists(p):
                _write_wav(fn(), p)
        for name, fn in SFX.items():
            p = os.path.join(TMP, f'sfx_{name}.wav')
            if not os.path.exists(p):
                _write_wav(fn(), p)

    def _start_stream_music(self, path, stop_ev, loop):
        if _sd is None or _np is None:
            return None
        data = _read_wav_int16(path)
        if data is None or len(data) == 0:
            return None
        pos = 0

        def callback(outdata, frames, _time_info, _status):
            nonlocal pos
            target = outdata[:, 0] if getattr(outdata, 'ndim', 1) == 2 else outdata
            if stop_ev.is_set():
                target.fill(0)
                raise _sd.CallbackStop
            written = 0
            while written < frames:
                remaining_track = len(data) - pos
                count = min(frames - written, remaining_track)
                target[written:written + count] = data[pos:pos + count]
                written += count
                pos += count
                if pos >= len(data):
                    if loop:
                        pos = 0
                    else:
                        if written < frames:
                            target[written:frames] = 0
                        raise _sd.CallbackStop

        stream = None
        try:
            stream = _sd.OutputStream(
                samplerate=SR,
                channels=1,
                dtype='int16',
                blocksize=1024,
                callback=callback,
            )
            stream.start()
            return stream
        except Exception:
            try:
                stream.close()
            except Exception:
                pass
            return None

    def play_music(self, name, loop=True):
        if not self.enabled:
            return
        with self._lock:
            if self.current == name and loop:
                return
        # Para la pista actual (bloqueante hasta que el thread muera)
        self.stop_music()
        path = os.path.join(TMP, f'{name}.wav')
        if not os.path.exists(path):
            return
        # Event exclusivo para ESTE thread. Hilos viejos tienen el suyo ya set.
        stop_ev = threading.Event()

        stream = self._start_stream_music(path, stop_ev, loop)
        if stream is not None:
            with self._lock:
                self.current = name if loop else None
                self.music_stop = stop_ev
                self.music_stream = stream
            return

        with self._lock:
            self.current = name if loop else None
            self.music_stop = stop_ev

        def runner():
            while not stop_ev.is_set():
                try:
                    proc = subprocess.Popen(
                        ['afplay', path],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                except Exception:
                    return
                # Registra el proc sólo si seguimos siendo el hilo activo
                with self._lock:
                    if self.music_stop is stop_ev:
                        self.music_proc = proc
                    else:
                        # otro hilo tomó el control — cerramos inmediatamente
                        try: proc.terminate()
                        except Exception: pass
                        return
                proc.wait()
                if not loop or stop_ev.is_set():
                    return

        thread = threading.Thread(target=runner, daemon=True)
        with self._lock:
            self.music_thread = thread
        thread.start()

    def stop_music(self):
        with self._lock:
            old_stop = self.music_stop
            old_proc = self.music_proc
            old_thread = self.music_thread
            old_stream = self.music_stream
            self.music_stop = None
            self.music_proc = None
            self.music_thread = None
            self.music_stream = None
            self.current = None
        if old_stop is not None:
            old_stop.set()
        if old_stream is not None:
            try:
                old_stream.stop()
            except Exception:
                pass
            try:
                old_stream.close()
            except Exception:
                pass
        if old_proc is not None:
            try:
                old_proc.terminate()
            except Exception:
                pass
        if old_thread is not None and old_thread.is_alive():
            try:
                old_thread.join(timeout=0.3)
            except Exception:
                pass

    def play_sfx(self, name):
        if not self.enabled:
            return
        path = os.path.join(TMP, f'sfx_{name}.wav')
        if not os.path.exists(path):
            return
        try:
            subprocess.Popen(
                ['afplay', path],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass

    def shutdown(self):
        self.stop_music()


_instance = None
def get():
    global _instance
    if _instance is None:
        _instance = AudioPlayer(enabled=True)
    return _instance

def disable():
    global _instance
    _instance = AudioPlayer(enabled=False)


# =============================================================
# CLI · regenerar y probar
# =============================================================
if __name__ == '__main__':
    import sys, time, shutil
    if '--regen' in sys.argv:
        if os.path.exists(TMP):
            shutil.rmtree(TMP)
        print("Cache borrado.")
    print(f"Generando WAVs en {TMP}...")
    t0 = time.time()
    p = AudioPlayer()
    print(f"Listo en {time.time()-t0:.1f}s.")
    if '--play' in sys.argv:
        which = 'battle'
        if '--overworld' in sys.argv: which = 'overworld'
        if '--route' in sys.argv or '--moss-path' in sys.argv:
            which = 'route'
        if '--echo-valley' in sys.argv or '--valle-eco' in sys.argv:
            which = 'echo_valley'
        if '--town' in sys.argv: which = 'town'
        if '--interior' in sys.argv: which = 'interior'
        if '--lab' in sys.argv: which = 'lab'
        if '--title' in sys.argv: which = 'title'
        if '--gym-battle' in sys.argv: which = 'gym_battle'
        if '--trainer-battle' in sys.argv: which = 'trainer_battle'
        if '--trainer-victory' in sys.argv: which = 'trainer_victory'
        if '--capture' in sys.argv or '--capture-fanfare' in sys.argv:
            which = 'capture_fanfare'
        if '--victory' in sys.argv: which = 'victory'
        print(f"Reproduciendo {which} (Ctrl+C para parar)...")
        p.play_music(which)
        backend = "stream gapless" if p.music_stream is not None else "afplay fallback"
        print(f"Backend: {backend}")
        try:
            time.sleep(60)
        except KeyboardInterrupt:
            pass
        p.stop_music()
