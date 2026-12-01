<script setup lang="ts">
import { Shield, ShieldOff, AlertTriangle, Siren, Info } from 'lucide-vue-next';
import type { ActivityEntry } from '../types/alarmo';

defineProps<{
  entries: ActivityEntry[];
  compact?: boolean;
}>();

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString('en-US', {
    hour: 'numeric',
    minute: '2-digit',
    second: '2-digit',
  });
}
</script>

<template>
  <div class="activity-view" :class="{ compact }">
    <div class="view-header">
      <h2>Activity Log</h2>
      <span class="hint">Recent Alarmo events</span>
    </div>

    <div class="activity-list">
      <div v-for="entry in entries" :key="entry.id" class="activity-row" :class="`type-${entry.type}`">
        <div class="row-icon">
          <Siren v-if="entry.type === 'trigger'" :size="18" />
          <AlertTriangle v-else-if="entry.type === 'warning'" :size="18" />
          <ShieldOff v-else-if="entry.type === 'bypass' || entry.type === 'disarm'" :size="18" />
          <Shield v-else-if="entry.type === 'arm'" :size="18" />
          <Info v-else :size="18" />
        </div>

        <div class="row-body">
          <div class="row-title">{{ entry.title }}</div>
          <div class="row-detail">{{ entry.detail }}</div>
        </div>

        <div class="row-time">{{ formatTime(entry.timestamp) }}</div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.activity-view {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 14px;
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

.activity-list {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-right: 4px;
}

.activity-row {
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  border-radius: 14px;
  padding: 12px 16px;
  display: flex;
  align-items: center;
  gap: 14px;
}

.compact .activity-row {
  padding: 8px 12px;
  border-radius: 10px;
}

.row-icon {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.05);
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.type-trigger .row-icon {
  background: rgba(244, 63, 94, 0.16);
  color: var(--accent-red);
}

.type-warning .row-icon {
  background: rgba(245, 158, 11, 0.15);
  color: var(--accent-amber);
}

.type-arm .row-icon {
  background: rgba(var(--ha-blue-rgb), 0.15);
  color: var(--ha-blue);
}

.type-disarm .row-icon {
  background: rgba(16, 217, 129, 0.14);
  color: var(--accent-emerald);
}

.row-body {
  flex: 1;
  min-width: 0;
}

.row-title {
  font-size: 14px;
  font-weight: 600;
}

.row-detail {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 2px;
}

.row-time {
  font-size: 12px;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
  flex-shrink: 0;
}
</style>
