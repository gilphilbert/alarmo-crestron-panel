import { ref } from 'vue';

const clockOffsetMs = ref(0);
const serverTzOffsetMin = ref<number | null>(null);

/** Sync client clock offset and timezone from Home Assistant snapshot metadata. */
export function syncHaClock(serverTimeMs?: number, tzOffsetMin?: number): void {
  if (typeof serverTimeMs === 'number' && Number.isFinite(serverTimeMs)) {
    clockOffsetMs.value = serverTimeMs - Date.now();
  }
  if (typeof tzOffsetMin === 'number' && Number.isFinite(tzOffsetMin)) {
    serverTzOffsetMin.value = tzOffsetMin;
  }
}

export interface FormattedHaClock {
  time: string;
  period: string;
  fullTime: string;
  dateLong: string;
  dateShort: string;
}

/** Format wall-clock date/time synced to Home Assistant's server clock & timezone. */
export function formatHaClock(nowMs: number): FormattedHaClock {
  const tzMin = serverTzOffsetMin.value;
  const shifted = tzMin !== null
    ? new Date(nowMs + clockOffsetMs.value + tzMin * 60_000)
    : new Date(nowMs + clockOffsetMs.value);
  const tzOpt = tzMin !== null ? { timeZone: 'UTC' } : {};

  const fullTime = shifted.toLocaleTimeString('en-US', {
    hour: 'numeric',
    minute: '2-digit',
    hour12: true,
    ...tzOpt,
  });
  const [time, period = ''] = fullTime.split(' ');
  const dateLong = shifted.toLocaleDateString('en-US', {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
    ...tzOpt,
  });
  const dateShort = shifted.toLocaleDateString('en-US', {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    ...tzOpt,
  });

  return { time, period, fullTime, dateLong, dateShort };
}
