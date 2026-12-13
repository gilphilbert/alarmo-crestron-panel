<script setup lang="ts">
import { computed, ref } from 'vue';
import {
  DoorOpen,
  DoorClosed,
  Footprints,
  Radar,
  BatteryLow,
  BatteryFull,
  ShieldOff,
  ShieldAlert,
  Flame,
  AlertTriangle,
} from 'lucide-vue-next';
import type { ZoneSensor } from '../types/alarmo';

const props = defineProps<{
  sensors: ZoneSensor[];
  compact?: boolean;
}>();

const emit = defineEmits<{
  (e: 'toggle-bypass', entityId: string): void;
}>();

type FilterMode = 'all' | 'issues' | 'battery' | 'bypassed';
const filter = ref<FilterMode>('all');

const isZoneIssue = (s: ZoneSensor) => s.isOpen || s.unavailable || s.tamper;

const counts = computed(() => ({
  all: props.sensors.length,
  issues: props.sensors.filter(isZoneIssue).length,
  battery: props.sensors.filter((s) => s.batteryLevel !== null && s.batteryLevel < 20).length,
  bypassed: props.sensors.filter((s) => s.bypassed).length,
}));

function sensorStateLabel(s: ZoneSensor): string {
  if (s.unavailable) return 'Offline';
  if (s.tamper || s.deviceClass === 'tamper') return s.isOpen || s.tamper ? 'Tamper' : 'OK';
  if (
    s.deviceClass === 'door' ||
    s.deviceClass === 'window' ||
    s.deviceClass === 'garage_door' ||
    s.deviceClass === 'opening'
  ) {
    return s.isOpen ? 'Open' : 'Closed';
  }
  return s.isOpen ? 'Detected' : 'Clear';
}

const filteredSensors = computed(() => {
  switch (filter.value) {
    case 'issues':
      return props.sensors.filter(isZoneIssue);
    case 'battery':
      return props.sensors.filter((s) => s.batteryLevel !== null && s.batteryLevel < 20);
    case 'bypassed':
      return props.sensors.filter((s) => s.bypassed);
    default:
      return props.sensors;
  }
});
</script>

<template>
  <div class="zones-view" :class="{ compact }">
    <div class="zones-header">
      <h2>Zones & Sensors</h2>
      <div class="filter-pills">
        <button
          type="button"
          class="filter-pill"
          :class="{ active: filter === 'all' }"
          @click="filter = 'all'"
        >
          All ({{ counts.all }})
        </button>
        <button
          type="button"
          class="filter-pill"
          :class="{ active: filter === 'issues', warn: counts.issues > 0 }"
          @click="filter = 'issues'"
        >
          Open / Offline ({{ counts.issues }})
        </button>
        <button
          type="button"
          class="filter-pill"
          :class="{ active: filter === 'battery', warn: counts.battery > 0 }"
          @click="filter = 'battery'"
        >
          Low Battery ({{ counts.battery }})
        </button>
        <button
          type="button"
          class="filter-pill"
          :class="{ active: filter === 'bypassed' }"
          @click="filter = 'bypassed'"
        >
          Bypassed ({{ counts.bypassed }})
        </button>
      </div>
    </div>

    <div class="zones-grid">
      <div
        v-for="sensor in filteredSensors"
        :key="sensor.entityId"
        class="zone-card"
        :class="{
          open: sensor.isOpen,
          bypassed: sensor.bypassed,
          lowbat: sensor.batteryLevel !== null && sensor.batteryLevel <= 20,
        }"
      >
        <div class="zone-icon">
          <Flame
            v-if="sensor.deviceClass === 'smoke' || sensor.deviceClass === 'gas' || sensor.deviceClass === 'carbon_monoxide'"
            :size="20"
          />
          <ShieldAlert v-else-if="sensor.deviceClass === 'tamper'" :size="20" />
          <Footprints v-else-if="sensor.deviceClass === 'motion'" :size="20" />
          <Radar
            v-else-if="sensor.deviceClass === 'occupancy' || sensor.deviceClass === 'presence'"
            :size="20"
          />
          <AlertTriangle
            v-else-if="sensor.deviceClass === 'glass' || sensor.deviceClass === 'vibration' || sensor.deviceClass === 'moisture'"
            :size="20"
          />
          <svg
            v-else-if="sensor.deviceClass === 'window'"
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <!-- Outer frame & sill -->
            <path d="M4 5h16v14H4z" />
            <path d="M2 19h20" />
            <!-- Right fixed pane with glass glint -->
            <path d="M12 5v14" />
            <path d="M15 9l2.5-2.5" />
            <path d="M15 12l3-3" />
            <!-- Left pane: closed vs swung-open casement -->
            <path v-if="!sensor.isOpen" d="M7 9l2.5-2.5" />
            <path
              v-else
              d="M4 5l5-2.5v19L4 19z"
              fill="var(--bg-card)"
            />
          </svg>
          <DoorOpen v-else-if="sensor.isOpen" :size="20" />
          <DoorClosed v-else :size="20" />
        </div>

        <div class="zone-info">
          <div class="zone-name">{{ sensor.name }}</div>
          <div class="zone-meta">
            <span>{{ sensor.area }}</span>
            <span>·</span>
            <span
              :class="{
                'text-red': sensor.unavailable || sensor.tamper,
                'text-amber': !sensor.unavailable && !sensor.tamper && sensor.isOpen,
                'text-emerald': !sensor.unavailable && !sensor.tamper && !sensor.isOpen,
              }"
            >
              {{ sensorStateLabel(sensor) }}
            </span>
            <template v-if="sensor.batteryLevel !== null">
              <span>·</span>
              <span
                class="bat-readout"
                :class="{
                  'text-red': sensor.batteryLevel < 10,
                  'text-amber': sensor.batteryLevel >= 10 && sensor.batteryLevel < 20,
                }"
              >
                <BatteryLow v-if="sensor.batteryLevel < 20" :size="13" />
                <BatteryFull v-else :size="13" />
                {{ sensor.batteryLevel }}%
              </span>
            </template>
          </div>
        </div>

        <button
          type="button"
          class="bypass-btn"
          :class="{ active: sensor.bypassed }"
          @click="emit('toggle-bypass', sensor.entityId)"
        >
          <ShieldOff :size="14" />
          <span>{{ sensor.bypassed ? 'Bypassed' : 'Bypass' }}</span>
        </button>
      </div>

      <div v-if="filteredSensors.length === 0" class="empty-state">
        No sensors match this filter.
      </div>
    </div>
  </div>
</template>

<style scoped>
.zones-view {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.zones-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.zones-header h2 {
  font-size: 20px;
  font-weight: 600;
}

.compact .zones-header h2 {
  font-size: 16px;
}

.filter-pills {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.filter-pill {
  padding: 7px 13px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 500;
  background: var(--bg-card);
  box-shadow: var(--shadow-card);
  color: var(--text-secondary);
}

.compact .filter-pill {
  padding: 4px 10px;
  font-size: 11px;
}

.filter-pill.active {
  background: var(--bg-pill);
  color: var(--text-primary);
}

.filter-pill.warn:not(.active) {
  background: rgba(245, 158, 11, 0.14);
  color: var(--accent-amber);
}

.zones-grid {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  align-content: start;
  padding-right: 4px;
}

.compact .zones-grid {
  gap: 8px;
}

.zone-card {
  background: var(--bg-card);
  box-shadow: var(--shadow-card);
  border-radius: 16px;
  padding: 14px 16px;
  display: flex;
  align-items: center;
  gap: 14px;
}

.compact .zone-card {
  padding: 10px 12px;
  border-radius: 12px;
  gap: 10px;
}

.zone-card.open {
  background: linear-gradient(90deg, rgba(245, 158, 11, 0.12), var(--bg-card));
}

.zone-icon {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.05);
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.zone-card.open .zone-icon {
  background: rgba(245, 158, 11, 0.15);
  color: var(--accent-amber);
}

.zone-info {
  flex: 1;
  min-width: 0;
}

.zone-name {
  font-size: 15px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.compact .zone-name {
  font-size: 13px;
}

.zone-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 3px;
}

.bat-readout {
  display: inline-flex;
  align-items: center;
  gap: 3px;
}

.text-amber {
  color: var(--accent-amber);
  font-weight: 600;
}

.text-red {
  color: var(--accent-red);
  font-weight: 600;
}

.text-emerald {
  color: var(--accent-emerald);
}

.bypass-btn {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 7px 11px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 600;
  background: rgba(255, 255, 255, 0.05);
  color: var(--text-secondary);
  flex-shrink: 0;
}

.bypass-btn.active {
  background: rgba(var(--ha-blue-rgb), 0.18);
  color: var(--ha-blue);
}

.empty-state {
  grid-column: 1 / -1;
  text-align: center;
  padding: 40px;
  color: var(--text-secondary);
  font-size: 14px;
}
</style>
