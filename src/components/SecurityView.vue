<script setup lang="ts">
import { computed } from 'vue';
import {
  ShieldCheck,
  ShieldAlert,
  Lock,
  LogOut,
  Home,
  Moon,
  Plane,
  SlidersHorizontal,
  ChevronRight,
  Volume2,
  VolumeX,
} from 'lucide-vue-next';
import type { AlarmoSnapshot, ArmMode } from '../types/alarmo';
import PinKeypad from './PinKeypad.vue';

const props = defineProps<{
  snapshot: AlarmoSnapshot;
  compact?: boolean;
  pinOpen?: boolean;
  pinMode?: ArmMode;
  pinTitle?: string;
  pinSubtitle?: string;
  pinError?: string;
  pinClearSeq?: number;
  showDemoHint?: boolean;
}>();

const emit = defineEmits<{
  (e: 'arm', mode: ArmMode): void;
  (e: 'disarm'): void;
  (e: 'toggle-chime'): void;
  (e: 'open-zones'): void;
  (e: 'pin-submit', code: string): void;
  (e: 'pin-cancel'): void;
}>();

const openCount = computed(() => props.snapshot.sensors.filter((s) => s.isOpen).length);
const offlineCount = computed(
  () => props.snapshot.sensors.filter((s) => s.unavailable || s.tamper).length,
);
const lowBatteryCount = computed(
  () => props.snapshot.sensors.filter((s) => s.batteryLevel !== null && s.batteryLevel <= 20).length,
);
const zoneIssueCount = computed(() => openCount.value + offlineCount.value);

const isCountingDown = computed(
  () => props.snapshot.state === 'arming' || props.snapshot.state === 'pending',
);

const isDisarmed = computed(() => props.snapshot.state === 'disarmed');

const ringTone = computed<'emerald' | 'amber' | 'red'>(() => {
  switch (props.snapshot.state) {
    case 'disarmed':
      return zoneIssueCount.value > 0 ? 'amber' : 'emerald';
    case 'arming':
    case 'pending':
      return 'amber';
    case 'armed_away':
    case 'armed_home':
    case 'armed_night':
    case 'armed_vacation':
    case 'armed_custom_bypass':
    case 'triggered':
      return 'red';
  }
});

const statusTitle = computed(() => {
  switch (props.snapshot.state) {
    case 'disarmed':
      return 'Disarmed';
    case 'arming':
      return 'Arming...';
    case 'armed_away':
      return 'Armed Away';
    case 'armed_home':
      return 'Armed Home';
    case 'armed_night':
      return 'Armed Night';
    case 'armed_vacation':
      return 'Armed Vacation';
    case 'armed_custom_bypass':
      return 'Armed Custom';
    case 'pending':
      return 'Entry Delay';
    case 'triggered':
      return 'Triggered';
  }
});

const statusSubtitle = computed(() => {
  const s = props.snapshot;
  if (s.state === 'arming') {
    return `Exit now · ${s.delaySecondsRemaining}s`;
  }
  if (s.state === 'pending') {
    return `Disarm within ${s.delaySecondsRemaining}s`;
  }
  if (s.state === 'triggered') {
    return s.triggeredBy ? `Triggered by ${s.triggeredBy}` : 'Alarm siren active';
  }
  if (s.state === 'disarmed') {
    if (zoneIssueCount.value > 0) {
      const parts: string[] = [];
      if (openCount.value > 0) parts.push(`${openCount.value} open`);
      if (offlineCount.value > 0) parts.push(`${offlineCount.value} offline`);
      return parts.join(' · ');
    }
    return 'System ready';
  }
  return 'Alarm active';
});

const summaryParts = computed(() => {
  const parts: string[] = [];
  const total = props.snapshot.sensors.length;
  const ready = total - zoneIssueCount.value;
  if (zoneIssueCount.value === 0) {
    if (props.snapshot.state !== 'disarmed') {
      parts.push(`${ready}/${total} zones secure`);
    }
  } else {
    if (openCount.value > 0) parts.push(`${openCount.value} open`);
    if (offlineCount.value > 0) parts.push(`${offlineCount.value} offline`);
  }
  if (lowBatteryCount.value > 0) {
    parts.push(`${lowBatteryCount.value} low battery`);
  }
  parts.push(props.snapshot.chimeEnabled ? 'Chime on' : 'Chime off');
  return parts.join(' · ');
});

const ringProgress = computed(() => {
  const total = props.snapshot.delayTotalSeconds;
  const rem = props.snapshot.delaySecondsRemaining;
  if (!isCountingDown.value || total <= 0) return 1;
  return Math.max(0, Math.min(1, rem / total));
});

const statusPillText = computed(() => {
  const state = props.snapshot.state;
  if (state === 'disarmed') {
    return zoneIssueCount.value > 0 ? 'Attention Needed' : 'System Ready';
  }
  if (state === 'arming') return 'Arming';
  if (state === 'pending') return 'Entry Delay';
  if (state === 'triggered') return 'Alarm Triggered';
  return 'System Armed';
});

const allModes: Array<{
  id: ArmMode;
  title: string;
  subtitle: string;
  activeState: AlarmoSnapshot['state'];
  tone: 'red' | 'blue' | 'purple' | 'teal' | 'amber';
}> = [
  {
    id: 'away',
    title: 'Away',
    subtitle: 'Full perimeter & interior',
    activeState: 'armed_away',
    tone: 'red',
  },
  {
    id: 'home',
    title: 'Home',
    subtitle: 'Perimeter sensors only',
    activeState: 'armed_home',
    tone: 'blue',
  },
  {
    id: 'night',
    title: 'Night',
    subtitle: 'Bedtime perimeter lock',
    activeState: 'armed_night',
    tone: 'purple',
  },
  {
    id: 'vacation',
    title: 'Vacation',
    subtitle: 'Long-term away mode',
    activeState: 'armed_vacation',
    tone: 'teal',
  },
  {
    id: 'custom',
    title: 'Custom',
    subtitle: 'Custom zone profile',
    activeState: 'armed_custom_bypass',
    tone: 'amber',
  },
];

const visibleModes = computed(() =>
  allModes.filter((m) => props.snapshot.enabledModes.includes(m.id)),
);

const isDenseStack = computed(() => visibleModes.value.length > 3);
const isTwoMode = computed(() => visibleModes.value.length <= 2);
const isTextEntry = computed(
  () => Boolean(props.pinOpen) && props.snapshot.codeFormat === 'text',
);
const canCancelPin = computed(
  () => props.snapshot.state !== 'pending' && props.snapshot.state !== 'triggered',
);
const pinModeMeta = computed(() =>
  props.pinMode ? allModes.find((m) => m.id === props.pinMode) ?? null : null,
);
const resolvedPinTitle = computed(() =>
  pinModeMeta.value ? `Arming ${pinModeMeta.value.title}` : props.pinTitle || 'Disarm System',
);
</script>

<template>
  <div
    class="security-grid"
    :class="{
      compact,
      armed: !isDisarmed && !pinOpen,
      'two-modes': isTwoMode && !pinOpen,
      'pin-active': Boolean(pinOpen),
      'text-keyboard': isTextEntry,
    }"
  >
    <Transition name="panel-swap" mode="out-in">
      <section
        v-if="isTextEntry"
        key="status-bar"
        class="status-bar"
        :class="`tone-${ringTone}`"
      >
        <div class="bar-left">
          <div class="bar-badge">
            <span v-if="isCountingDown" class="bar-countdown">
              {{ snapshot.delaySecondsRemaining }}s
            </span>
            <ShieldCheck v-else-if="isDisarmed && zoneIssueCount === 0" :size="20" class="ring-icon" />
            <ShieldAlert v-else-if="snapshot.state === 'triggered' || zoneIssueCount > 0" :size="20" class="ring-icon" />
            <Lock v-else :size="20" class="ring-icon" />
          </div>
          <div class="bar-copy">
            <span class="bar-title">{{ statusTitle }}</span>
            <span class="bar-sub">{{ statusSubtitle }}</span>
          </div>
        </div>
        <span class="bar-summary">{{ summaryParts }}</span>
      </section>

      <section
        v-else
        key="status-card"
        class="status-card"
        :class="[`tone-${ringTone}`, { pulsing: snapshot.state === 'triggered', clickable: !isDisarmed && !pinOpen }]"
        @click="!isDisarmed && !pinOpen && emit('disarm')"
      >
        <div class="status-pill">
          <span class="status-dot" />
          <span>{{ statusPillText }}</span>
        </div>

        <div class="status-emblem">
          <ShieldCheck v-if="isDisarmed && zoneIssueCount === 0" :size="compact ? 38 : 44" class="status-icon" />
          <ShieldAlert
            v-else-if="snapshot.state === 'triggered' || zoneIssueCount > 0 || snapshot.state === 'pending'"
            :size="compact ? 38 : 44"
            class="status-icon"
          />
          <Lock v-else :size="compact ? 38 : 44" class="status-icon" />
        </div>

        <div v-if="isCountingDown" class="countdown-num">
          {{ snapshot.delaySecondsRemaining }}<span class="countdown-unit">s</span>
        </div>

        <h1 class="status-title">{{ statusTitle }}</h1>
        <p class="status-subtitle">{{ statusSubtitle }}</p>

        <div class="meta-row">
          <button type="button" class="summary-btn" @click.stop="emit('open-zones')">
            {{ summaryParts }}
          </button>
          <button
            type="button"
            class="chime-pill"
            :title="snapshot.chimeEnabled ? 'Mute door chime' : 'Enable door chime'"
            @click.stop="emit('toggle-chime')"
          >
            <Volume2 v-if="snapshot.chimeEnabled" :size="14" />
            <VolumeX v-else :size="14" />
          </button>
        </div>

        <button
          v-if="!isDisarmed && !pinOpen"
          type="button"
          class="disarm-btn"
          @click.stop="emit('disarm')"
        >
          Tap anywhere to disarm
        </button>

        <div v-if="isCountingDown" class="progress-track">
          <div class="progress-fill" :style="{ width: `${ringProgress * 100}%` }" />
        </div>
      </section>
    </Transition>

    <Transition name="panel-swap" mode="out-in">
      <section v-if="pinOpen" key="pin-col" class="pin-column">
        <PinKeypad
          :title="resolvedPinTitle"
          :subtitle="pinSubtitle"
          :accent-tone="pinModeMeta?.tone ?? null"
          :error-message="pinError"
          :clear-seq="pinClearSeq"
          :code-format="snapshot.codeFormat"
          :show-demo-hint="showDemoHint"
          :allow-cancel="canCancelPin"
          :compact="compact"
          @submit="emit('pin-submit', $event)"
          @cancel="emit('pin-cancel')"
        />
      </section>

      <section
        v-else
        key="modes-col"
        class="modes-column"
        :class="{ dense: isDenseStack, 'odd-count': visibleModes.length % 2 === 1 }"
      >
        <button
          v-for="(mode, idx) in visibleModes"
          :key="mode.id"
          type="button"
          class="mode-card"
          :class="[
            `mode-${mode.tone}`,
            {
              'span-full': compact && visibleModes.length % 2 === 1 && idx === 0,
              active:
                snapshot.state === mode.activeState ||
                (snapshot.state === 'arming' && snapshot.targetMode === mode.id),
            },
          ]"
          @click="emit('arm', mode.id)"
        >
          <div class="mode-icon">
            <LogOut v-if="mode.id === 'away'" :size="24" />
            <Home v-else-if="mode.id === 'home'" :size="24" />
            <Moon v-else-if="mode.id === 'night'" :size="24" />
            <Plane v-else-if="mode.id === 'vacation'" :size="24" />
            <SlidersHorizontal v-else :size="24" />
          </div>

          <div class="mode-text">
            <div class="mode-title-row">
              <span class="mode-title">{{ mode.title }}</span>
              <span
                v-if="
                  snapshot.state === mode.activeState ||
                  (snapshot.state === 'arming' && snapshot.targetMode === mode.id)
                "
                class="active-tag"
              >
                {{ snapshot.state === 'arming' ? 'Arming' : 'Active' }}
              </span>
            </div>
            <span class="mode-subtitle">{{ mode.subtitle }}</span>
          </div>

          <span class="arm-pill">
            {{
              snapshot.state === mode.activeState ||
              (snapshot.state === 'arming' && snapshot.targetMode === mode.id)
                ? snapshot.state === 'arming'
                  ? 'Arming'
                  : 'Active'
                : 'Arm'
            }}
            <ChevronRight :size="15" />
          </span>
        </button>
      </section>
    </Transition>
  </div>
</template>

<style scoped>
.security-grid {
  flex: 1;
  min-height: 0;
  display: flex;
  gap: 20px;
}

.security-grid.compact {
  gap: 12px;
}

.security-grid.armed {
  gap: 0;
}

.security-grid.text-keyboard {
  flex-direction: column;
  gap: 10px;
}

.panel-swap-enter-active,
.panel-swap-leave-active {
  transition: opacity 0.16s cubic-bezier(0.22, 1, 0.36, 1),
    transform 0.16s cubic-bezier(0.22, 1, 0.36, 1);
}

.panel-swap-enter-from {
  opacity: 0;
  transform: translateY(6px) scale(0.985);
}

.panel-swap-leave-to {
  opacity: 0;
  transform: translateY(-4px) scale(0.985);
}

.pin-column {
  flex: 1 1 0%;
  min-width: 0;
  min-height: 0;
  display: flex;
}

.status-bar {
  flex: 0 0 auto;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  box-shadow: var(--shadow-card);
  border-radius: 14px;
  padding: 10px 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.bar-left {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.bar-badge {
  width: 38px;
  height: 38px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.tone-emerald .bar-badge {
  background: rgba(16, 217, 129, 0.14);
}

.tone-amber .bar-badge {
  background: rgba(245, 158, 11, 0.16);
}

.tone-red .bar-badge {
  background: rgba(var(--ha-red-rgb), 0.18);
}

.bar-countdown {
  font-size: 15px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.tone-amber .bar-countdown {
  color: var(--accent-amber);
}

.tone-red .bar-countdown {
  color: var(--ha-red);
}

.bar-copy {
  display: flex;
  align-items: baseline;
  gap: 10px;
  min-width: 0;
}

.bar-title {
  font-size: 16px;
  font-weight: 600;
}

.bar-sub {
  font-size: 13px;
  color: var(--text-secondary);
}

.bar-summary {
  font-size: 12px;
  color: var(--text-muted);
  flex-shrink: 0;
}

.status-card {
  flex: 1.05 1 0%;
  min-width: 0;
  background: var(--bg-card);
  border: none;
  box-shadow: none;
  border-radius: 22px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 24px;
  text-align: center;
  position: relative;
  overflow: hidden;
  transition: flex 0.32s cubic-bezier(0.22, 1, 0.36, 1), background-color 0.2s ease;
}

.status-card.tone-amber {
  background: rgba(245, 158, 11, 0.14);
}

.status-card.tone-red {
  background: rgba(var(--ha-red-rgb), 0.14);
}

.theme-light .status-card.tone-amber {
  background: #fef3c7;
}

.theme-light .status-card.tone-red {
  background: #fee2e2;
}

.security-grid.two-modes .status-card {
  flex: 2.1 1 0%;
}

.status-card.clickable {
  cursor: pointer;
}

.status-card.clickable:hover {
  background: var(--bg-card-hover);
}

.status-card.tone-amber.clickable:hover {
  background: rgba(245, 158, 11, 0.2);
}

.status-card.tone-red.clickable:hover {
  background: rgba(var(--ha-red-rgb), 0.2);
}

.theme-light .status-card.tone-amber.clickable:hover {
  background: #fde68a;
}

.theme-light .status-card.tone-red.clickable:hover {
  background: #fecaca;
}

.compact .status-card {
  border-radius: 16px;
  padding: 14px;
}

.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 14px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  margin-bottom: 18px;
}

.compact .status-pill {
  font-size: 11px;
  padding: 4px 11px;
  margin-bottom: 12px;
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: currentColor;
}

.tone-emerald .status-pill {
  background: rgba(16, 217, 129, 0.14);
  color: var(--accent-emerald);
}

.tone-amber .status-pill {
  background: rgba(245, 158, 11, 0.18);
  color: var(--accent-amber);
}

.tone-red .status-pill {
  background: rgba(var(--ha-red-rgb), 0.18);
  color: var(--ha-red);
}

.theme-light .tone-emerald .status-pill {
  color: #059669;
}

.theme-light .tone-amber .status-pill {
  background: rgba(217, 119, 6, 0.14);
  color: #b45309;
}

.theme-light .tone-red .status-pill {
  background: rgba(220, 38, 38, 0.12);
  color: #b91c1c;
}

.status-emblem {
  width: 84px;
  height: 84px;
  border-radius: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 18px;
}

.compact .status-emblem {
  width: 66px;
  height: 66px;
  border-radius: 18px;
  margin-bottom: 12px;
}

.tone-emerald .status-emblem {
  background: rgba(16, 217, 129, 0.14);
  color: var(--accent-emerald);
}

.tone-amber .status-emblem {
  background: rgba(245, 158, 11, 0.18);
  color: var(--accent-amber);
}

.tone-red .status-emblem {
  background: rgba(var(--ha-red-rgb), 0.18);
  color: var(--ha-red);
}

.countdown-num {
  font-size: 56px;
  font-weight: 800;
  line-height: 1;
  letter-spacing: -0.03em;
  margin-bottom: 6px;
  font-variant-numeric: tabular-nums;
}

.compact .countdown-num {
  font-size: 44px;
}

.countdown-unit {
  font-size: 26px;
  font-weight: 700;
  opacity: 0.75;
  margin-left: 2px;
}

.tone-amber .countdown-num {
  color: var(--accent-amber);
}

.tone-red .countdown-num {
  color: var(--ha-red);
}

.progress-track {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 6px;
  background: rgba(255, 255, 255, 0.08);
}

.theme-light .progress-track {
  background: rgba(0, 0, 0, 0.08);
}

.progress-fill {
  height: 100%;
  transition: width 0.35s linear;
}

.tone-emerald .progress-fill {
  background: var(--accent-emerald);
}

.tone-amber .progress-fill {
  background: var(--accent-amber);
}

.tone-red .progress-fill {
  background: var(--ha-red);
}

.status-title {
  font-size: 40px;
  font-weight: 700;
  letter-spacing: -0.02em;
  line-height: 1.1;
  margin-bottom: 8px;
}

.compact .status-title {
  font-size: 34px;
  margin-bottom: 6px;
}

.status-subtitle {
  font-size: 20px;
  color: var(--text-secondary);
  margin-bottom: 10px;
}

.compact .status-subtitle {
  font-size: 17px;
  margin-bottom: 8px;
}

.meta-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.summary-btn {
  font-size: 14px;
  color: var(--text-muted);
  padding: 4px 8px;
  border-radius: 8px;
  transition: color 0.15s ease, background-color 0.15s ease;
}

.compact .summary-btn {
  font-size: 13px;
}

.summary-btn:hover {
  color: var(--text-secondary);
  background: rgba(255, 255, 255, 0.04);
}

.chime-pill {
  width: 28px;
  height: 28px;
  border-radius: 999px;
  background: var(--bg-soft);
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
}

.chime-pill:hover {
  background: var(--bg-soft-hover);
  color: var(--text-primary);
}

.disarm-btn {
  margin-top: 18px;
  padding: 12px 28px;
  border-radius: 12px;
  background: var(--bg-soft);
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  transition: background-color 0.15s ease;
}

.compact .disarm-btn {
  margin-top: 10px;
  padding: 8px 18px;
  font-size: 13px;
}

.disarm-btn:hover {
  background: var(--bg-soft-hover);
}

.modes-column {
  flex: 1 1 0%;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-height: 0;
  transition: flex 0.32s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.2s ease;
}

.security-grid.armed .modes-column {
  flex: 0 0 0%;
  opacity: 0;
  overflow: hidden;
  pointer-events: none;
}

.modes-column.dense {
  gap: 10px;
}

/* 5-inch TSW-560 uses a 2-column grid for 3+ modes, but 2-mode always stacks vertically */
.compact .modes-column {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  grid-auto-rows: minmax(0, 1fr);
  gap: 10px;
}

.two-modes .modes-column,
.compact.two-modes .modes-column {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.compact.two-modes .modes-column {
  gap: 10px;
}

.two-modes .mode-card {
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 16px;
  gap: 10px;
}

.two-modes .mode-card .mode-text {
  flex: 0 0 auto;
  width: 100%;
}

.two-modes .mode-card .mode-title-row {
  justify-content: center;
}

.two-modes .mode-card .arm-pill {
  display: none;
}

.two-modes .mode-icon {
  width: 56px;
  height: 56px;
  border-radius: 16px;
}

.two-modes .mode-title {
  font-size: 22px;
}

.two-modes .mode-subtitle {
  font-size: 13px;
}

.compact .modes-column .mode-card.span-full {
  grid-column: 1 / -1;
}

.mode-card {
  flex: 1;
  min-height: 0;
  background: var(--bg-card);
  border: none;
  box-shadow: none;
  border-radius: 22px;
  padding: 0 28px;
  display: flex;
  align-items: center;
  gap: 22px;
  text-align: left;
  transition: background-color 0.15s ease, transform 0.08s ease;
}

.dense .mode-card {
  border-radius: 16px;
  padding: 0 20px;
  gap: 16px;
}

.compact .mode-card {
  border-radius: 16px;
  padding: 12px 14px;
  gap: 8px;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
}

.compact .mode-card .arm-pill {
  display: none;
}

.compact .mode-card .mode-text {
  flex: 0 0 auto;
  width: 100%;
}

.compact .mode-card .mode-title-row {
  justify-content: center;
}

.mode-card:hover {
  background: var(--bg-card-hover);
}

.mode-card:active {
  transform: scale(0.99);
}

.mode-card.active {
  background: var(--bg-card-hover);
}

.mode-icon {
  width: 56px;
  height: 56px;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.dense .mode-icon {
  width: 44px;
  height: 44px;
  border-radius: 13px;
}

.compact .mode-icon {
  width: 46px;
  height: 46px;
  border-radius: 14px;
}

.compact .dense .mode-icon {
  width: 44px;
  height: 44px;
  border-radius: 13px;
}

.compact .mode-card.span-full .mode-icon {
  width: 52px;
  height: 52px;
  border-radius: 15px;
}

.mode-red .mode-icon {
  background: rgba(var(--ha-red-rgb), 0.14);
  color: var(--ha-red);
}

.mode-blue .mode-icon {
  background: rgba(var(--ha-blue-rgb), 0.14);
  color: var(--ha-blue);
}

.mode-purple .mode-icon {
  background: rgba(139, 92, 246, 0.14);
  color: #a78bfa;
}

.mode-teal .mode-icon {
  background: rgba(20, 184, 166, 0.14);
  color: #2dd4bf;
}

.mode-amber .mode-icon {
  background: rgba(245, 158, 11, 0.14);
  color: #fbbf24;
}

.mode-text {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.mode-title-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.mode-title {
  font-size: 26px;
  font-weight: 600;
  color: var(--text-primary);
}

.compact .mode-title {
  font-size: 18px;
}

.dense .mode-title {
  font-size: 20px;
}

.compact .dense .mode-title {
  font-size: 18px;
}

.compact .mode-card.span-full .mode-title {
  font-size: 22px;
}

.active-tag {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  padding: 3px 8px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.1);
  color: var(--text-primary);
}

.mode-subtitle {
  font-size: 16px;
  color: var(--text-secondary);
}

.dense .mode-subtitle {
  font-size: 13px;
}

.compact .mode-subtitle {
  font-size: 12px;
  line-height: 1.25;
}

.compact .dense .mode-subtitle {
  font-size: 12px;
}

.compact .mode-card.span-full .mode-subtitle {
  font-size: 14px;
}

.arm-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 8px 14px;
  border-radius: 12px;
  font-size: 14px;
  font-weight: 600;
  flex-shrink: 0;
}

.mode-red .arm-pill {
  background: rgba(var(--ha-red-rgb), 0.14);
  color: var(--ha-red);
}

.mode-blue .arm-pill {
  background: rgba(var(--ha-blue-rgb), 0.14);
  color: var(--ha-blue);
}

.mode-purple .arm-pill {
  background: rgba(139, 92, 246, 0.14);
  color: #a78bfa;
}

.mode-teal .arm-pill {
  background: rgba(20, 184, 166, 0.14);
  color: #2dd4bf;
}

.mode-amber .arm-pill {
  background: rgba(245, 158, 11, 0.14);
  color: #fbbf24;
}

.theme-light .mode-purple .arm-pill,
.theme-light .mode-purple .mode-icon {
  color: #7c3aed;
}

.theme-light .mode-teal .arm-pill,
.theme-light .mode-teal .mode-icon {
  color: #0d9488;
}

.theme-light .mode-amber .arm-pill,
.theme-light .mode-amber .mode-icon {
  color: #d97706;
}
</style>
