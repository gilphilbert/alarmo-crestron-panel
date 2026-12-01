<script setup lang="ts">
import { Lock, Unlock, Lightbulb, Warehouse } from 'lucide-vue-next';
import type { SmartDevice } from '../types/alarmo';

defineProps<{
  devices: SmartDevice[];
  compact?: boolean;
}>();

const emit = defineEmits<{
  (e: 'toggle', entityId: string): void;
}>();
</script>

<template>
  <div class="smart-view" :class="{ compact }">
    <div class="view-header">
      <h2>Entryway & Quick Controls</h2>
      <span class="hint">Simulated Home Assistant entities</span>
    </div>

    <div class="device-grid">
      <button
        v-for="dev in devices"
        :key="dev.entityId"
        type="button"
        class="device-card"
        :class="{ active: dev.isActive }"
        @click="emit('toggle', dev.entityId)"
      >
        <div class="device-icon">
          <Lock v-if="dev.kind === 'lock' && dev.isActive" :size="24" />
          <Unlock v-else-if="dev.kind === 'lock'" :size="24" />
          <Warehouse v-else-if="dev.kind === 'cover'" :size="24" />
          <Lightbulb v-else :size="24" />
        </div>
        <div class="device-text">
          <div class="device-name">{{ dev.name }}</div>
          <div class="device-sub">{{ dev.subtitle }}</div>
        </div>
      </button>
    </div>
  </div>
</template>

<style scoped>
.smart-view {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.view-header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
}

.view-header h2 {
  font-size: 20px;
  font-weight: 600;
}

.compact .view-header h2 {
  font-size: 16px;
}

.hint {
  font-size: 12px;
  color: var(--text-muted);
}

.device-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.compact .device-grid {
  gap: 10px;
}

.device-card {
  background: var(--bg-card);
  box-shadow: var(--shadow-card);
  border-radius: 18px;
  padding: 22px;
  display: flex;
  align-items: center;
  gap: 18px;
  text-align: left;
  transition: background-color 0.15s ease;
}

.compact .device-card {
  padding: 14px;
  border-radius: 14px;
  gap: 12px;
}

.device-card:hover {
  background: var(--bg-card-hover);
}

.device-card.active {
  background: linear-gradient(90deg, rgba(16, 217, 129, 0.14), var(--bg-card));
}

.device-icon {
  width: 52px;
  height: 52px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.05);
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
}

.device-card.active .device-icon {
  background: rgba(16, 217, 129, 0.16);
  color: var(--accent-emerald);
}

.device-name {
  font-size: 17px;
  font-weight: 600;
}

.compact .device-name {
  font-size: 14px;
}

.device-sub {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 4px;
}
</style>
