<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { Bell, Wifi, WifiOff, Unplug, Menu } from 'lucide-vue-next';
import type { ZoneSensor } from '../types/alarmo';

const props = defineProps<{
  connected: boolean;
  sensors: ZoneSensor[];
  wifiConnected?: boolean | null;
  showSimulatorButton?: boolean;
  compact?: boolean;
}>();

const emit = defineEmits<{
  (e: 'open-zones'): void;
  (e: 'open-simulator'): void;
}>();

const now = ref(new Date());
const showAlertsPopover = ref(false);
let clockTimer: number | null = null;

onMounted(() => {
  clockTimer = window.setInterval(() => {
    now.value = new Date();
  }, 1000);
});

onUnmounted(() => {
  if (clockTimer !== null) {
    window.clearInterval(clockTimer);
  }
});

const dateText = computed(() =>
  now.value.toLocaleDateString('en-US', {
    weekday: 'long',
    month: 'long',
    day: 'numeric',
  }),
);

const timeParts = computed(() => {
  const formatted = now.value.toLocaleTimeString('en-US', {
    hour: 'numeric',
    minute: '2-digit',
    hour12: true,
  });
  const [time, period] = formatted.split(' ');
  return { time, period };
});

const veryLowBatterySensors = computed(() =>
  props.sensors.filter((s) => s.batteryLevel !== null && s.batteryLevel < 10),
);

const lowBatterySensors = computed(() =>
  props.sensors.filter(
    (s) => s.batteryLevel !== null && s.batteryLevel >= 10 && s.batteryLevel < 20,
  ),
);

const openSensors = computed(() => props.sensors.filter((s) => s.isOpen));

const criticalSensors = computed(() =>
  props.sensors.filter((s) => s.unavailable || s.tamper),
);

const issueCount = computed(
  () =>
    veryLowBatterySensors.value.length +
    lowBatterySensors.value.length +
    openSensors.value.length +
    criticalSensors.value.length,
);

const bellSeverity = computed<'ok' | 'warn' | 'critical'>(() => {
  if (veryLowBatterySensors.value.length > 0 || criticalSensors.value.length > 0) {
    return 'critical';
  }
  if (lowBatterySensors.value.length > 0 || openSensors.value.length > 0) {
    return 'warn';
  }
  return 'ok';
});
</script>

<template>
  <header class="topbar" :class="{ compact }">
    <div class="date-label">{{ dateText }}</div>

    <div class="status-cluster">
      <div class="bell-wrap">
        <button
          type="button"
          class="icon-status-btn"
          :class="`severity-${bellSeverity}`"
          title="System issues & notifications"
          @click="showAlertsPopover = !showAlertsPopover"
        >
          <Bell :size="compact ? 16 : 18" />
          <span v-if="issueCount > 0" class="issue-dot" :class="`severity-${bellSeverity}`">
            {{ issueCount }}
          </span>
        </button>

        <div v-if="showAlertsPopover" class="popover">
          <div class="popover-header">
            <span>System Health</span>
            <button type="button" class="link-btn" @click="showAlertsPopover = false; emit('open-zones')">
              View Zones
            </button>
          </div>

          <div v-if="issueCount === 0" class="popover-empty">
            All sensors closed and batteries healthy.
          </div>

          <ul v-else class="popover-list">
            <li v-for="s in veryLowBatterySensors" :key="'vbat-' + s.entityId" class="popover-item err">
              <span>Very low battery: {{ s.name }}</span>
              <strong>{{ s.batteryLevel }}%</strong>
            </li>
            <li v-for="s in criticalSensors" :key="'crit-' + s.entityId" class="popover-item err">
              <span>{{ s.tamper ? 'Tamper' : 'Offline' }}: {{ s.name }}</span>
              <span>Check</span>
            </li>
            <li v-for="s in lowBatterySensors" :key="'bat-' + s.entityId" class="popover-item warn">
              <span>Low battery: {{ s.name }}</span>
              <strong>{{ s.batteryLevel }}%</strong>
            </li>
            <li v-for="s in openSensors" :key="'open-' + s.entityId" class="popover-item info">
              <span>{{ s.deviceClass === 'motion' || s.deviceClass === 'occupancy' || s.deviceClass === 'presence' ? 'Activity' : 'Zone active' }}: {{ s.name }}</span>
              <span>{{ s.area }}</span>
            </li>
          </ul>
        </div>
      </div>

      <div v-if="!connected" class="ha-offline-pill" title="Home Assistant Disconnected">
        <Unplug :size="compact ? 13 : 15" />
        <span>HA Offline</span>
      </div>

      <div
        v-if="wifiConnected !== null && wifiConnected !== undefined"
        class="status-chip"
        :title="wifiConnected ? 'Panel Wi-Fi Connected' : 'Panel Wi-Fi Disconnected'"
      >
        <Wifi v-if="wifiConnected" :size="compact ? 15 : 17" class="muted-icon" />
        <WifiOff v-else :size="compact ? 15 : 17" class="err-icon" />
      </div>

      <div class="clock">
        <span class="clock-time">{{ timeParts.time }}</span>
        <span class="clock-period">{{ timeParts.period }}</span>
      </div>

      <button
        v-if="showSimulatorButton"
        type="button"
        class="menu-btn"
        title="Simulator & Panel Settings"
        @click="emit('open-simulator')"
      >
        <Menu :size="compact ? 17 : 20" />
      </button>
    </div>
  </header>
</template>

<style scoped>
.topbar {
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-shrink: 0;
  position: relative;
}

.topbar.compact {
  height: 36px;
}

.date-label {
  font-size: 16px;
  font-weight: 500;
  color: var(--text-secondary);
}

.compact .date-label {
  font-size: 13px;
}

.status-cluster {
  display: flex;
  align-items: center;
  gap: 16px;
}

.compact .status-cluster {
  gap: 10px;
}

.bell-wrap {
  position: relative;
}

.icon-status-btn {
  position: relative;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
  transition: background-color 0.15s ease, color 0.15s ease;
}

.icon-status-btn:hover {
  background: rgba(255, 255, 255, 0.06);
  color: var(--text-primary);
}

.icon-status-btn.severity-ok {
  color: var(--text-primary);
}

.icon-status-btn.severity-warn {
  color: var(--accent-amber);
}

.icon-status-btn.severity-critical {
  color: var(--ha-red);
}

.issue-dot {
  position: absolute;
  top: 2px;
  right: 1px;
  min-width: 15px;
  height: 15px;
  padding: 0 3px;
  border-radius: 999px;
  background: var(--accent-amber);
  color: #090d13;
  font-size: 9px;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
}

.issue-dot.severity-critical {
  background: var(--ha-red);
  color: #ffffff;
}

.status-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  color: var(--text-secondary);
  font-size: 14px;
}

.compact .status-chip {
  font-size: 12px;
}

.battery-chip.low {
  color: var(--accent-amber);
}

.muted-icon {
  color: var(--text-secondary);
}

.err-icon {
  color: var(--ha-red);
}

.ha-offline-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(var(--ha-red-rgb), 0.16);
  border: 1px solid rgba(var(--ha-red-rgb), 0.45);
  color: var(--ha-red);
  font-size: 12px;
  font-weight: 700;
}

.clock {
  display: flex;
  align-items: baseline;
  gap: 4px;
  font-variant-numeric: tabular-nums;
}

.clock-time {
  font-size: 22px;
  font-weight: 600;
  color: var(--text-primary);
}

.compact .clock-time {
  font-size: 16px;
}

.clock-period {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}

.menu-btn {
  width: 42px;
  height: 42px;
  border-radius: 50%;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-primary);
  transition: background-color 0.15s ease;
}

.compact .menu-btn {
  width: 32px;
  height: 32px;
}

.menu-btn:hover {
  background: var(--bg-card-hover);
}

.popover {
  position: absolute;
  top: 44px;
  right: 0;
  width: 290px;
  background: var(--bg-popover);
  border: 1px solid var(--border-strong);
  border-radius: 14px;
  padding: 12px;
  box-shadow: 0 18px 40px rgba(0, 0, 0, 0.4);
  z-index: 40;
}

.popover-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 10px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border-subtle);
}

.link-btn {
  font-size: 12px;
  color: var(--accent-blue);
  font-weight: 600;
}

.popover-empty {
  font-size: 13px;
  color: var(--text-secondary);
  padding: 6px 0;
}

.popover-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.popover-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  padding: 8px 10px;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.03);
}

.popover-item.warn strong {
  color: var(--accent-amber);
}

.popover-item.err strong,
.popover-item.err span:last-child {
  color: var(--ha-red);
  font-weight: 600;
}
</style>
