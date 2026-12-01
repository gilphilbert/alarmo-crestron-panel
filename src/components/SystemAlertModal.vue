<script setup lang="ts">
import { BatteryWarning, ShieldAlert, X } from 'lucide-vue-next';
import type { ZoneSensor } from '../types/alarmo';

defineProps<{
  kind: 'low_battery' | 'tamper';
  sensors: ZoneSensor[];
}>();

const emit = defineEmits<{
  (e: 'acknowledge'): void;
}>();
</script>

<template>
  <div class="modal-backdrop" @click.self="emit('acknowledge')">
    <div class="dialog" role="alertdialog" aria-modal="true">
      <button type="button" class="close-btn" @click="emit('acknowledge')">
        <X :size="18" />
      </button>

      <div class="icon-badge">
        <ShieldAlert v-if="kind === 'tamper'" :size="26" />
        <BatteryWarning v-else :size="26" />
      </div>

      <h3>{{ kind === 'tamper' ? 'Sensor Tamper Detected' : 'Replace Sensor Battery' }}</h3>
      <p class="desc">
        {{
          kind === 'tamper'
            ? 'The following sensor(s) reported a tamper event while disarmed:'
            : 'Battery level is critically low (below 10%). Please replace the battery on:'
        }}
      </p>

      <ul class="sensor-list">
        <li v-for="s in sensors" :key="s.entityId">
          <div>
            <div class="s-name">{{ s.name }}</div>
            <div class="s-area">{{ s.area }}</div>
          </div>
          <span class="s-value">
            {{ kind === 'tamper' ? 'Tamper' : `${s.batteryLevel}%` }}
          </span>
        </li>
      </ul>

      <button type="button" class="ack-btn" @click="emit('acknowledge')">
        Acknowledge
      </button>
    </div>
  </div>
</template>

<style scoped>
.modal-backdrop {
  position: absolute;
  inset: 0;
  background: rgba(5, 8, 12, 0.78);
  backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 55;
}

.dialog {
  width: 390px;
  max-width: 92%;
  background: var(--bg-elevated);
  border: 1px solid rgba(var(--ha-red-rgb), 0.45);
  border-radius: 20px;
  padding: 22px;
  position: relative;
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.45);
}

.close-btn {
  position: absolute;
  top: 14px;
  right: 14px;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
}

.icon-badge {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  background: rgba(var(--ha-red-rgb), 0.14);
  color: var(--ha-red);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 12px;
}

h3 {
  font-size: 18px;
  font-weight: 600;
}

.desc {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 6px;
  line-height: 1.4;
}

.sensor-list {
  list-style: none;
  margin: 14px 0 18px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.sensor-list li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--bg-soft);
}

.s-name {
  font-size: 13px;
  font-weight: 600;
}

.s-area {
  font-size: 11px;
  color: var(--text-secondary);
}

.s-value {
  font-size: 13px;
  font-weight: 700;
  color: var(--ha-red);
}

.ack-btn {
  width: 100%;
  padding: 12px;
  border-radius: 12px;
  font-size: 14px;
  font-weight: 600;
  background: var(--ha-red);
  color: #ffffff;
}
</style>
