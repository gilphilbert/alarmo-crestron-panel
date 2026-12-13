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
        :class="[`kind-${dev.kind}`, { active: dev.isActive }]"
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
        <div class="device-switch" aria-hidden="true">
          <span class="switch-thumb" />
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
  --dev-accent: var(--ha-blue);
  --dev-accent-bg: rgba(var(--ha-blue-rgb), 0.16);
}

.device-card.active.kind-light {
  --dev-accent: var(--accent-amber);
  --dev-accent-bg: rgba(245, 158, 11, 0.16);
}

.device-card.active.kind-lock {
  --dev-accent: var(--accent-emerald);
  --dev-accent-bg: rgba(34, 197, 94, 0.16);
}

.device-icon {
  width: 52px;
  height: 52px;
  flex-shrink: 0;
  border-radius: 14px;
  background: var(--bg-soft);
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.compact .device-icon {
  width: 44px;
  height: 44px;
  border-radius: 12px;
}

.device-card.active .device-icon {
  background: var(--dev-accent-bg);
  color: var(--dev-accent);
}

.device-text {
  flex: 1;
  min-width: 0;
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

.device-card.active .device-sub {
  color: var(--dev-accent);
  font-weight: 500;
}

.device-switch {
  width: 44px;
  height: 26px;
  border-radius: 999px;
  background: var(--bg-soft);
  border: 1px solid var(--border-strong);
  padding: 2px;
  display: flex;
  align-items: center;
  flex-shrink: 0;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}

.switch-thumb {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--text-secondary);
  transition: transform 0.15s ease, background-color 0.15s ease;
}

.device-card.active .device-switch {
  background: var(--dev-accent);
  border-color: var(--dev-accent);
}

.device-card.active .switch-thumb {
  transform: translateX(18px);
  background: #ffffff;
}
</style>
