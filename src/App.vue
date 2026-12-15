<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue';
import { AlertTriangle, Unplug } from 'lucide-vue-next';
import SidebarRail from './components/SidebarRail.vue';
import TopBar from './components/TopBar.vue';
import SecurityView from './components/SecurityView.vue';
import ZonesView from './components/ZonesView.vue';
import SmartHomeView from './components/SmartHomeView.vue';
import ActivityView from './components/ActivityView.vue';
import OpenSensorsModal from './components/OpenSensorsModal.vue';
import SystemAlertModal from './components/SystemAlertModal.vue';
import SimulatorDrawer from './components/SimulatorDrawer.vue';
import DaydreamOverlay from './components/DaydreamOverlay.vue';
import { MockAlarmoBackend } from './services/mockAlarmoBackend';
import { HaWebSocketBackend } from './services/haWebSocketBackend';
import type { AlarmBackend } from './services/alarmBackend';
import type {
  ArmMode,
  NavTab,
  PanelResolution,
  PanelSoundConfig,
  PanelTheme,
  ZoneSensor,
} from './types/alarmo';
import {
  playArmedTone,
  playAttentionTone,
  playDelayBeep,
  playDisarmedTone,
  playDoorChime,
  playTapClick,
  unlockPanelAudio,
} from './utils/panelAudio';

const urlParams = new URLSearchParams(window.location.search);
const haPanelId = urlParams.get('panel');
const haPanelToken = urlParams.get('token');
const isSimulatorMode = !(haPanelId && haPanelToken);

const mockBackend = isSimulatorMode ? new MockAlarmoBackend() : null;
if (mockBackend && urlParams.get('clean') === '1') {
  mockBackend.setSensorBattery('binary_sensor.kitchen_glassbreak', 82);
}
const backend: AlarmBackend =
  haPanelId && haPanelToken
    ? new HaWebSocketBackend(haPanelId, haPanelToken)
    : mockBackend!;
const snapshot = backend.snapshot;
const duplicatePanelWarning = backend.duplicatePanelWarning ?? ref(null);
const wakeSignal = backend.wakeSignal ?? ref(0);

const viewportWidth = ref(typeof window !== 'undefined' ? window.innerWidth : 1024);
const viewportHeight = ref(typeof window !== 'undefined' ? window.innerHeight : 600);

function handleResize(): void {
  viewportWidth.value = window.innerWidth;
  viewportHeight.value = window.innerHeight;
}

onMounted(() => {
  window.addEventListener('resize', handleResize);
  resetIdleTimer();
});

onUnmounted(() => {
  window.removeEventListener('resize', handleResize);
  if (idleTimer !== null) {
    window.clearTimeout(idleTimer);
  }
  backend.dispose();
});

const activeTab = ref<NavTab>('security');
const simResParam = urlParams.get('res');
const simThemeParam = urlParams.get('theme');
const resolution = ref<PanelResolution>(
  isSimulatorMode
    ? simResParam === 'tsw-560' || simResParam === 'full'
      ? simResParam
      : 'tsw-760'
    : 'full',
);
const simTheme = ref<PanelTheme>(simThemeParam === 'light' ? 'light' : 'dark');
const simWifi = ref<boolean | null>(null);
const showSimulator = ref(false);

const effectiveTheme = computed<PanelTheme>(() => {
  if (!isSimulatorMode && snapshot.value.panelConfig?.theme) {
    return snapshot.value.panelConfig.theme;
  }
  return simTheme.value;
});

const effectiveWifi = computed<boolean | null>(() => {
  if (!isSimulatorMode && snapshot.value.panelConfig) {
    return snapshot.value.panelConfig.wifiConnected ?? null;
  }
  return simWifi.value;
});

const defaultSoundConfig: PanelSoundConfig = {
  delay: 'classic_beep',
  chime: 'two_tone',
  chimeSensors: [],
  tapClicks: true,
  armBlocked: true,
  armedDisarmed: true,
  quietModes: [],
};

const effectiveSounds = computed<PanelSoundConfig>(() => {
  if (!isSimulatorMode && snapshot.value.panelConfig?.sounds) {
    return snapshot.value.panelConfig.sounds;
  }
  return defaultSoundConfig;
});

function handlePanelPointerDown(e: PointerEvent): void {
  resetIdleTimer();
  unlockPanelAudio();
  if (!effectiveSounds.value.tapClicks) return;
  const target = e.target as HTMLElement | null;
  if (target?.closest('button:not(:disabled)')) {
    playTapClick();
  }
}
const isDaydreaming = ref(false);
const simDaydreamTimeoutSec = ref(0);
let idleTimer: number | null = null;

const effectiveDaydreamTimeoutSec = computed(() => {
  if (!isSimulatorMode && snapshot.value.panelConfig) {
    return snapshot.value.panelConfig.daydreamActive
      ? snapshot.value.panelConfig.daydreamTimeoutSec
      : 0;
  }
  return simDaydreamTimeoutSec.value;
});

function resetIdleTimer(): void {
  if (idleTimer !== null) {
    window.clearTimeout(idleTimer);
    idleTimer = null;
  }
  const timeoutSec = effectiveDaydreamTimeoutSec.value;
  if (timeoutSec > 0 && !isDaydreaming.value) {
    idleTimer = window.setTimeout(() => {
      if (snapshot.value.state !== 'pending' && snapshot.value.state !== 'triggered') {
        isDaydreaming.value = true;
      }
    }, timeoutSec * 1000);
  }
}

watch(effectiveDaydreamTimeoutSec, () => {
  if (effectiveDaydreamTimeoutSec.value === 0) {
    isDaydreaming.value = false;
  }
  resetIdleTimer();
});

watch(wakeSignal, () => {
  isDaydreaming.value = false;
  resetIdleTimer();
});

const pinModal = ref<{
  open: boolean;
  action: 'arm' | 'disarm';
  mode?: ArmMode;
  error?: string;
}>({
  open: false,
  action: 'disarm',
});

const openSensorsPrompt = ref<{
  open: boolean;
  mode: ArmMode;
  code?: string;
  sensors: ZoneSensor[];
}>({
  open: false,
  mode: 'away',
  sensors: [],
});

const pinClearSeq = ref(0);

watch(
  () => snapshot.value.state,
  (nextState, prevState) => {
    if (nextState === 'pending' || nextState === 'triggered' || nextState === 'arming') {
      isDaydreaming.value = false;
    }
    if ((nextState === 'pending' || nextState === 'triggered') && prevState !== nextState) {
      if (snapshot.value.codeDisarmRequired && !pinModal.value.open) {
        activeTab.value = 'security';
        showSimulator.value = false;
        openSensorsPrompt.value.open = false;
        pinModal.value = { open: true, action: 'disarm', error: undefined };
      }
    } else if (nextState === 'disarmed' && pinModal.value.open && pinModal.value.action === 'disarm') {
      pinModal.value.open = false;
    }
  },
);

const isCh5Shell = urlParams.get('ch5') === '1';

function syncCh5Lightbar(pattern: string | undefined, brightness: number): void {
  if (!isCh5Shell || typeof window === 'undefined' || window.parent === window) return;
  const maxBright = Math.max(0, Math.min(100, Math.round(brightness)));
  let r = 0;
  let g = 0;
  let b = 0;
  if (pattern === 'steady_green' || pattern === 'exit_green') {
    g = maxBright;
  } else if (
    pattern === 'steady_amber' ||
    pattern === 'entry_amber' ||
    pattern === 'bypass_prompt_amber'
  ) {
    r = maxBright;
    g = Math.max(1, Math.floor(maxBright / 2));
  } else if (
    pattern === 'steady_red' ||
    pattern === 'triggered_red' ||
    pattern === 'low_battery_pulse'
  ) {
    r = maxBright;
  } else if (pattern === 'steady_blue') {
    b = maxBright;
  }

  const joins: Array<{ kind: 'b' | 'n'; join: string; value: boolean | number }> = [];
  for (const [dJoin, aJoin, val] of [
    ['30025', '33354', r],
    ['30026', '33355', g],
    ['30027', '33356', b],
  ] as const) {
    if (val > 0) {
      joins.push({ kind: 'n', join: aJoin, value: val });
      joins.push({ kind: 'b', join: dJoin, value: true });
    } else {
      joins.push({ kind: 'b', join: dJoin, value: false });
      joins.push({ kind: 'n', join: aJoin, value: 0 });
    }
  }
  window.parent.postMessage({ type: 'crestron_ch5', joins }, '*');
}

watch(
  [
    () => snapshot.value.panelConfig?.lightbarPattern,
    () => snapshot.value.panelConfig?.lightbarBrightness,
  ],
  ([pattern, brightness]) => {
    if (!pattern) return;
    syncCh5Lightbar(pattern, brightness ?? 60);
  },
  { immediate: true },
);

watch(
  () => openSensorsPrompt.value.open,
  (isOpen) => {
    void backend.setDialogState?.(isOpen ? 'bypass_prompt' : 'none');
  },
);

const pinSubtitle = computed(() => {
  const hint = isSimulatorMode ? ' (1234)' : '';
  if (snapshot.value.state === 'pending' && snapshot.value.triggeredBy) {
    return `${snapshot.value.triggeredBy} opened · Enter PIN${hint}`;
  }
  if (snapshot.value.state === 'triggered' && snapshot.value.triggeredBy) {
    return `Triggered by ${snapshot.value.triggeredBy} · Enter PIN${hint}`;
  }
  return undefined;
});

const isCompact = computed(
  () =>
    resolution.value === 'tsw-560' ||
    (resolution.value === 'full' && (viewportWidth.value <= 960 || viewportHeight.value <= 560)),
);

const zoneIssueCount = computed(
  () =>
    snapshot.value.sensors.filter(
      (s) => s.isOpen || s.unavailable || s.tamper || (s.batteryLevel !== null && s.batteryLevel <= 20),
    ).length,
);

async function attemptArm(mode: ArmMode, code?: string, forceBypass = false): Promise<void> {
  const result = await backend.arm(mode, { code, forceBypass });
  if (result.ok) {
    pinModal.value.open = false;
    openSensorsPrompt.value.open = false;
    return;
  }

  if (result.reason === 'invalid_code') {
    if (effectiveSounds.value.armBlocked) {
      playAttentionTone();
    }
    pinModal.value.error = result.message || 'Incorrect PIN';
    pinClearSeq.value += 1;
    return;
  }

  if (result.reason === 'open_sensors' && result.openSensors) {
    if (effectiveSounds.value.armBlocked) {
      playAttentionTone();
    }
    pinModal.value.open = false;
    openSensorsPrompt.value = {
      open: true,
      mode,
      code,
      sensors: result.openSensors,
    };
  }
}

function handleArmClick(mode: ArmMode): void {
  if (snapshot.value.state !== 'disarmed') {
    // If already armed/arming, tapping a mode card prompts disarm first or ignores
    if (snapshot.value.codeDisarmRequired) {
      pinModal.value = { open: true, action: 'disarm', error: undefined };
    } else {
      void backend.disarm();
    }
    return;
  }

  if (snapshot.value.codeArmRequired) {
    pinModal.value = { open: true, action: 'arm', mode, error: undefined };
  } else {
    void attemptArm(mode);
  }
}

function handleDisarmClick(): void {
  if (snapshot.value.codeDisarmRequired) {
    pinModal.value = { open: true, action: 'disarm', error: undefined };
  } else {
    void backend.disarm();
  }
}

async function handlePinSubmit(code: string): Promise<void> {
  if (pinModal.value.action === 'disarm') {
    const res = await backend.disarm(code);
    if (res.ok) {
      pinModal.value.open = false;
    } else {
      pinModal.value.error = res.message || 'Incorrect PIN';
      pinClearSeq.value += 1;
    }
  } else if (pinModal.value.mode) {
    await attemptArm(pinModal.value.mode, code);
  }
}

function handleToggleLowBattery(entityId: string, current: number | null): void {
  if (current === null || !mockBackend) return;
  // Cycle: healthy (>=20) -> low (15%) -> critical (<10%, 8%) -> healthy (88%)
  const next = current >= 20 ? 15 : current >= 10 ? 8 : 88;
  mockBackend.setSensorBattery(entityId, next);
}

const prevSensorOpen = new Map<string, boolean>();
let sensorAudioInitialized = false;

watch(
  () => snapshot.value.sensors.map((s) => `${s.entityId}:${s.isOpen ? 1 : 0}`).join('|'),
  () => {
    const sensors = snapshot.value.sensors;
    if (sensors.length === 0) return;

    if (!sensorAudioInitialized) {
      for (const s of sensors) {
        prevSensorOpen.set(s.entityId, s.isOpen);
      }
      sensorAudioInitialized = true;
      return;
    }

    let openedForChime = false;
    const configuredChime = effectiveSounds.value.chimeSensors;
    for (const s of sensors) {
      const wasOpen = prevSensorOpen.get(s.entityId) ?? false;
      prevSensorOpen.set(s.entityId, s.isOpen);
      if (!wasOpen && s.isOpen) {
        const isMonitored =
          configuredChime.length > 0
            ? configuredChime.includes(s.entityId)
            : s.deviceClass === 'door' ||
              s.deviceClass === 'window' ||
              s.deviceClass === 'garage_door' ||
              s.deviceClass === 'opening';
        if (isMonitored) {
          openedForChime = true;
        }
      }
    }

    if (
      openedForChime &&
      snapshot.value.state === 'disarmed' &&
      snapshot.value.chimeEnabled &&
      effectiveSounds.value.chime !== 'off'
    ) {
      playDoorChime(effectiveSounds.value.chime);
    }
  },
);

function activeModeFromState(
  state: string,
  targetMode: ArmMode | null,
): ArmMode | null {
  if (state === 'arming') return targetMode;
  if (state === 'armed_away') return 'away';
  if (state === 'armed_home') return 'home';
  if (state === 'armed_night') return 'night';
  if (state === 'armed_vacation') return 'vacation';
  if (state === 'armed_custom_bypass') return 'custom';
  return null;
}

function isQuietMode(mode: ArmMode | null): boolean {
  if (!mode) return false;
  return Boolean(effectiveSounds.value.quietModes?.includes(mode));
}

watch(
  [() => snapshot.value.state, () => snapshot.value.delaySecondsRemaining],
  ([state, rem]) => {
    if ((state === 'arming' || state === 'pending') && rem > 0) {
      const mode = activeModeFromState(state, snapshot.value.targetMode);
      if (!isQuietMode(mode)) {
        playDelayBeep(effectiveSounds.value.delay, rem <= 5);
      }
    }
  },
);

let lastAudioState: string | null = null;
let lastAudioMode: ArmMode | null = null;

watch(
  () => snapshot.value.state,
  (nextState) => {
    const nextMode = activeModeFromState(nextState, snapshot.value.targetMode);
    if (lastAudioState !== null && nextState !== lastAudioState) {
      const enabled = effectiveSounds.value.armedDisarmed !== false;
      if (enabled && nextState.startsWith('armed_') && !isQuietMode(nextMode)) {
        playArmedTone();
      } else if (
        enabled &&
        nextState === 'disarmed' &&
        lastAudioState !== 'disarmed' &&
        !isQuietMode(lastAudioMode)
      ) {
        playDisarmedTone();
      }
    }
    lastAudioState = nextState;
    if (nextMode) {
      lastAudioMode = nextMode;
    } else if (nextState === 'disarmed') {
      lastAudioMode = null;
    }
  },
);

const ackedTamperIds = ref<Set<string>>(new Set());
const ackedBatteryIds = ref<Set<string>>(new Set());

const unackedTamperSensors = computed(() => {
  if (snapshot.value.state !== 'disarmed') return [];
  return snapshot.value.sensors.filter(
    (s) => s.tamper && !ackedTamperIds.value.has(s.entityId),
  );
});

const unackedCriticalBatterySensors = computed(() =>
  snapshot.value.sensors.filter(
    (s) =>
      s.batteryLevel !== null &&
      s.batteryLevel < 10 &&
      !ackedBatteryIds.value.has(`${s.entityId}:${s.batteryLevel}`),
  ),
);

// Clear ack if sensor recovers so a future trip/drop alerts again
watch(
  () => snapshot.value.sensors,
  (sensors) => {
    for (const s of sensors) {
      if (!s.tamper && ackedTamperIds.value.has(s.entityId)) {
        ackedTamperIds.value.delete(s.entityId);
      }
      if (s.batteryLevel === null || s.batteryLevel >= 10) {
        for (const key of Array.from(ackedBatteryIds.value)) {
          if (key.startsWith(`${s.entityId}:`)) {
            ackedBatteryIds.value.delete(key);
          }
        }
      }
    }
  },
  { deep: true },
);

const activeSystemAlert = computed<{
  kind: 'tamper' | 'low_battery';
  sensors: ZoneSensor[];
} | null>(() => {
  if (unackedTamperSensors.value.length > 0) {
    return { kind: 'tamper', sensors: unackedTamperSensors.value };
  }
  if (unackedCriticalBatterySensors.value.length > 0) {
    return { kind: 'low_battery', sensors: unackedCriticalBatterySensors.value };
  }
  return null;
});

function acknowledgeSystemAlert(): void {
  const alert = activeSystemAlert.value;
  if (!alert) return;
  if (alert.kind === 'tamper') {
    for (const s of alert.sensors) {
      ackedTamperIds.value.add(s.entityId);
    }
  } else {
    for (const s of alert.sensors) {
      ackedBatteryIds.value.add(`${s.entityId}:${s.batteryLevel}`);
    }
  }
}
</script>

<template>
  <div class="panel-stage" :class="{ 'stage-light': effectiveTheme === 'light' }">
    <div
      class="panel-frame"
      :class="[`res-${resolution}`, `theme-${effectiveTheme}`]"
      @pointerdown="handlePanelPointerDown"
    >
      <SidebarRail
        :active-tab="activeTab"
        :zone-issue-count="zoneIssueCount"
        :show-panic-button="snapshot.showPanicButton"
        :compact="isCompact"
        @select="activeTab = $event"
        @panic="backend.triggerPanic()"
      />

      <main class="panel-main">
        <TopBar
          :connected="snapshot.connected"
          :sensors="snapshot.sensors"
          :wifi-connected="effectiveWifi"
          :show-simulator-button="isSimulatorMode"
          :compact="isCompact"
          @open-zones="activeTab = 'zones'"
          @open-simulator="showSimulator = true"
        />

        <SecurityView
          v-if="activeTab === 'security'"
          :snapshot="snapshot"
          :compact="isCompact"
          :pin-open="pinModal.open"
          :pin-mode="pinModal.action === 'arm' ? pinModal.mode : undefined"
          :pin-title="pinModal.action === 'disarm' ? 'Disarm System' : 'Arm System'"
          :pin-subtitle="pinSubtitle"
          :pin-error="pinModal.error"
          :pin-clear-seq="pinClearSeq"
          :show-demo-hint="isSimulatorMode"
          @arm="handleArmClick"
          @disarm="handleDisarmClick"
          @toggle-chime="backend.toggleChime()"
          @open-zones="activeTab = 'zones'"
          @pin-submit="handlePinSubmit"
          @pin-cancel="pinModal.open = false"
        />

        <ZonesView
          v-else-if="activeTab === 'zones'"
          :sensors="snapshot.sensors"
          :compact="isCompact"
        />

        <SmartHomeView
          v-else-if="activeTab === 'smart_home'"
          :devices="snapshot.smartDevices"
          :compact="isCompact"
          @toggle="backend.toggleSmartDevice($event)"
        />

        <ActivityView
          v-else
          :entries="snapshot.activity"
          :compact="isCompact"
        />
      </main>

      <OpenSensorsModal
        v-if="openSensorsPrompt.open"
        :mode="openSensorsPrompt.mode"
        :open-sensors="openSensorsPrompt.sensors"
        @bypass-and-arm="attemptArm(openSensorsPrompt.mode, openSensorsPrompt.code, true)"
        @cancel="openSensorsPrompt.open = false"
      />

      <SystemAlertModal
        v-if="activeSystemAlert && snapshot.connected && !isDaydreaming && !pinModal.open"
        :kind="activeSystemAlert.kind"
        :sensors="activeSystemAlert.sensors"
        @acknowledge="acknowledgeSystemAlert"
      />

      <div
        v-if="duplicatePanelWarning"
        class="dup-overlay"
        role="alertdialog"
        aria-modal="true"
      >
        <div class="dup-card">
          <div class="dup-badge">
            <AlertTriangle :size="26" />
          </div>
          <h2>Duplicate Panel URL</h2>
          <p>
            Another device ({{ duplicatePanelWarning.existingIp }}) is already connected using
            the URL for <strong>{{ duplicatePanelWarning.panelId }}</strong>.
          </p>
          <p class="dup-hint">
            Each physical panel needs its own Panel entry and unique URL in Home Assistant so SSH
            controls (brightness, light bar, reboot) work reliably.
          </p>
          <button
            type="button"
            class="dup-btn"
            @click="duplicatePanelWarning = null"
          >
            Dismiss
          </button>
        </div>
      </div>

      <DaydreamOverlay
        v-if="isDaydreaming && snapshot.connected"
        :state="snapshot.state"
        :compact="isCompact"
        @wake="isDaydreaming = false; resetIdleTimer()"
      />

      <div v-if="!snapshot.connected" class="offline-overlay" role="alert" aria-live="assertive">
        <div class="offline-card">
          <div class="offline-spinner-wrap">
            <svg viewBox="0 0 80 80" class="offline-spinner" aria-hidden="true">
              <circle cx="40" cy="40" r="34" class="offline-track" />
              <circle cx="40" cy="40" r="34" class="offline-arc" />
            </svg>
            <div class="offline-icon">
              <Unplug :size="26" />
            </div>
          </div>
          <h2>Home Assistant Offline</h2>
          <p>Alarm status is currently unavailable. Reconnecting automatically...</p>
          <button
            v-if="isSimulatorMode"
            type="button"
            class="offline-sim-btn"
            @click="showSimulator = true"
          >
            Open Simulator
          </button>
        </div>
      </div>
    </div>

    <SimulatorDrawer
      v-if="showSimulator && mockBackend"
      :sensors="snapshot.sensors"
      :code-arm-required="snapshot.codeArmRequired"
      :code-format="snapshot.codeFormat ?? 'number'"
      :show-panic-button="snapshot.showPanicButton"
      :enabled-modes="snapshot.enabledModes"
      :resolution="resolution"
      :theme="simTheme"
      :daydream-timeout-sec="simDaydreamTimeoutSec"
      :connected="snapshot.connected"
      :wifi-connected="simWifi"
      @close="showSimulator = false"
      @toggle-sensor="(id, open) => mockBackend?.setSensorOpen(id, open)"
      @toggle-offline="(id, unavail) => mockBackend?.setSensorUnavailable(id, unavail)"
      @toggle-tamper="(id, tamper) => mockBackend?.setSensorTamper(id, tamper)"
      @toggle-low-battery="handleToggleLowBattery"
      @toggle-code-arm="mockBackend.setCodeArmRequired($event)"
      @set-code-format="mockBackend.setCodeFormat($event)"
      @toggle-panic-button="mockBackend.setShowPanicButton($event)"
      @set-enabled-modes="mockBackend.setEnabledModes($event)"
      @set-resolution="resolution = $event"
      @set-theme="simTheme = $event"
      @set-daydream-timeout="simDaydreamTimeoutSec = $event"
      @preview-daydream="showSimulator = false; isDaydreaming = true"
      @toggle-connected="snapshot.connected = $event"
      @set-wifi="simWifi = $event"
    />
  </div>
</template>

<style scoped>
.offline-overlay {
  position: absolute;
  inset: 0;
  background: rgba(10, 13, 18, 0.92);
  backdrop-filter: blur(12px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 90;
  padding: 24px;
}

.theme-light .offline-overlay {
  background: rgba(243, 245, 248, 0.92);
}

.offline-card {
  width: 390px;
  max-width: 100%;
  background: var(--bg-elevated);
  border: none;
  border-radius: 22px;
  padding: 28px 24px;
  text-align: center;
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35);
}

.offline-spinner-wrap {
  position: relative;
  width: 80px;
  height: 80px;
  margin: 0 auto 16px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.offline-spinner {
  width: 100%;
  height: 100%;
  animation: offline-spin 1.35s linear infinite;
}

.offline-track {
  fill: none;
  stroke: rgba(var(--ha-red-rgb), 0.16);
  stroke-width: 5;
}

.offline-arc {
  fill: none;
  stroke: var(--ha-red);
  stroke-width: 5;
  stroke-linecap: round;
  stroke-dasharray: 64 150;
  filter: drop-shadow(0 0 6px rgba(var(--ha-red-rgb), 0.45));
}

.offline-icon {
  position: absolute;
  inset: 0;
  color: var(--ha-red);
  display: flex;
  align-items: center;
  justify-content: center;
  animation: offline-pulse 1.8s ease-in-out infinite;
}

@keyframes offline-spin {
  to {
    transform: rotate(360deg);
  }
}

@keyframes offline-pulse {
  0%, 100% {
    opacity: 0.7;
  }
  50% {
    opacity: 1;
  }
}

.offline-card h2 {
  font-size: 21px;
  font-weight: 600;
  color: var(--text-primary);
}

.offline-card p {
  font-size: 14px;
  color: var(--text-secondary);
  margin-top: 8px;
  line-height: 1.45;
}

.offline-sim-btn {
  margin-top: 18px;
  padding: 9px 16px;
  border-radius: 10px;
  background: var(--bg-soft);
  border: 1px solid var(--border-strong);
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.dup-overlay {
  position: absolute;
  inset: 0;
  background: rgba(5, 8, 12, 0.78);
  backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 85;
  padding: 24px;
}

.dup-card {
  width: 420px;
  max-width: 100%;
  background: var(--bg-elevated);
  border-radius: 20px;
  padding: 24px;
  text-align: center;
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35);
}

.dup-badge {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  background: rgba(245, 158, 11, 0.16);
  color: var(--accent-amber);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 12px;
}

.dup-card h2 {
  font-size: 19px;
  font-weight: 600;
  color: var(--text-primary);
}

.dup-card p {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 8px;
  line-height: 1.45;
}

.dup-hint {
  color: var(--text-muted);
}

.dup-btn {
  margin-top: 18px;
  width: 100%;
  padding: 12px;
  border-radius: 12px;
  background: var(--accent-amber);
  color: #090d13;
  font-size: 14px;
  font-weight: 600;
}
</style>
