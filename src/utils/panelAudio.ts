import type { SoundChimeStyle, SoundDelayStyle } from '../types/alarmo';

type AudioCtxConstructor = typeof AudioContext;

let audioCtx: AudioContext | null = null;

function getAudioContext(): AudioContext | null {
  if (typeof window === 'undefined') return null;
  const Ctor: AudioCtxConstructor | undefined =
    window.AudioContext ||
    (window as unknown as { webkitAudioContext?: AudioCtxConstructor }).webkitAudioContext;
  if (!Ctor) return null;
  if (!audioCtx) {
    try {
      audioCtx = new Ctor();
    } catch {
      return null;
    }
  }
  if (audioCtx.state === 'suspended') {
    void audioCtx.resume().catch(() => {});
  }
  return audioCtx;
}

export function unlockPanelAudio(): void {
  const ctx = getAudioContext();
  if (ctx && ctx.state === 'suspended') {
    void ctx.resume().catch(() => {});
  }
}

function scheduleTone(
  ctx: AudioContext,
  freq: number,
  startOffsetSec: number,
  durationSec: number,
  gainPeak: number,
  type: OscillatorType = 'sine',
  endFreq?: number,
): void {
  const now = ctx.currentTime + startOffsetSec;
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, now);
  if (endFreq !== undefined) {
    osc.frequency.exponentialRampToValueAtTime(Math.max(40, endFreq), now + durationSec);
  }

  gain.gain.setValueAtTime(0.0001, now);
  gain.gain.linearRampToValueAtTime(gainPeak, now + Math.min(0.012, durationSec * 0.25));
  gain.gain.exponentialRampToValueAtTime(0.0001, now + durationSec);

  osc.connect(gain);
  gain.connect(ctx.destination);
  osc.start(now);
  osc.stop(now + durationSec + 0.02);
}

/** Subtle tactile click for touch panel buttons. */
export function playTapClick(): void {
  const ctx = getAudioContext();
  if (!ctx) return;
  scheduleTone(audioCtx, 1000, 0, 0.01, 0.15, 'sine', 100);
}

/** Entry / exit delay countdown beep. */
export function playDelayBeep(style: SoundDelayStyle, urgent = false): void {
  if (style === 'off') return;
  const ctx = getAudioContext();
  if (!ctx) return;

  if (style === 'soft_pulse') {
    scheduleTone(ctx, urgent ? 988 : 880, 0, 0.11, 0.14, 'sine');
    return;
  }

  if (style === 'double_chirp') {
    scheduleTone(ctx, 1480, 0, 0.055, 0.12, 'triangle');
    scheduleTone(ctx, 1975, 0.075, 0.055, 0.12, 'triangle');
    return;
  }

  // classic_beep
  scheduleTone(ctx, urgent ? 2093 : 1760, 0, 0.085, 0.13, 'triangle');
}

/** Door chime when a monitored contact sensor opens while disarmed. */
export function playDoorChime(style: SoundChimeStyle): void {
  if (style === 'off') return;
  const ctx = getAudioContext();
  if (!ctx) return;

  if (style === 'soft_bell') {
    scheduleTone(ctx, 784, 0, 0.34, 0.18, 'sine');
    scheduleTone(ctx, 1568, 0, 0.22, 0.05, 'sine');
    return;
  }

  if (style === 'triple_chime') {
    scheduleTone(ctx, 523.25, 0, 0.16, 0.16, 'sine');
    scheduleTone(ctx, 659.25, 0.11, 0.16, 0.16, 'sine');
    scheduleTone(ctx, 783.99, 0.22, 0.28, 0.18, 'sine');
    return;
  }

  // two_tone
  scheduleTone(ctx, 659.25, 0, 0.22, 0.17, 'sine');
  scheduleTone(ctx, 523.25, 0.16, 0.34, 0.17, 'sine');
}

/** Attention tone when arming is blocked (open sensor or invalid PIN). */
export function playAttentionTone(): void {
  const ctx = getAudioContext();
  if (!ctx) return;
  scheduleTone(ctx, 587.33, 0, 0.13, 0.16, 'triangle');
  scheduleTone(ctx, 392.0, 0.14, 0.2, 0.16, 'triangle');
}

/** Confirmation chime when alarm transitions to an armed state. */
export function playArmedTone(): void {
  const ctx = getAudioContext();
  if (!ctx) return;
  scheduleTone(ctx, 523.25, 0, 0.13, 0.15, 'sine');
  scheduleTone(ctx, 783.99, 0.11, 0.22, 0.16, 'sine');
}

/** Friendly release chime when alarm transitions to disarmed. */
export function playDisarmedTone(): void {
  const ctx = getAudioContext();
  if (!ctx) return;
  scheduleTone(ctx, 783.99, 0, 0.13, 0.14, 'sine');
  scheduleTone(ctx, 523.25, 0.11, 0.24, 0.15, 'sine');
}
