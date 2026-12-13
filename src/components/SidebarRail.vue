<script setup lang="ts">
import { onUnmounted, ref } from 'vue';
import { Shield, LayoutGrid, Home, History, Siren } from 'lucide-vue-next';
import type { NavTab } from '../types/alarmo';

const props = defineProps<{
  activeTab: NavTab;
  zoneIssueCount: number;
  showPanicButton: boolean;
  compact?: boolean;
}>();

const emit = defineEmits<{
  (e: 'select', tab: NavTab): void;
  (e: 'panic'): void;
}>();

const HOLD_MS = 2000;
const holdProgress = ref(0);
const isHolding = ref(false);
let holdRaf: number | null = null;
let holdStart = 0;

function stopHold(): void {
  if (holdRaf !== null) {
    cancelAnimationFrame(holdRaf);
    holdRaf = null;
  }
  isHolding.value = false;
  holdProgress.value = 0;
}

function startHold(): void {
  if (!props.showPanicButton || isHolding.value) return;
  isHolding.value = true;
  holdStart = performance.now();

  const tick = (now: number) => {
    const elapsed = now - holdStart;
    holdProgress.value = Math.min(1, elapsed / HOLD_MS);
    if (elapsed >= HOLD_MS) {
      stopHold();
      emit('panic');
      return;
    }
    holdRaf = requestAnimationFrame(tick);
  };

  holdRaf = requestAnimationFrame(tick);
}

onUnmounted(stopHold);

const navItems: Array<{ id: NavTab; label: string }> = [
  { id: 'security', label: 'Security' },
  { id: 'zones', label: 'Zones' },
  { id: 'smart_home', label: 'Smart Home' },
  { id: 'activity', label: 'Activity' },
];
</script>

<template>
  <aside class="rail" :class="{ compact }">
    <div class="brand" title="Home Assistant Alarmo Panel">
      <svg
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        class="brand-svg"
        aria-hidden="true"
      >
        <path d="M12 2.5 4 6v5.5c0 5 3.4 9.5 8 10.5 4.6-1 8-5.5 8-10.5V6l-8-3.5Z" />
        <path d="M9 12.5 11 14.5 15 10.5" />
      </svg>
    </div>

    <nav class="nav-list">
      <button
        v-for="item in navItems"
        :key="item.id"
        type="button"
        class="nav-item"
        :class="{ active: activeTab === item.id }"
        @click="emit('select', item.id)"
      >
        <div class="icon-wrap">
          <Shield v-if="item.id === 'security'" :size="compact ? 23 : 28" />
          <LayoutGrid v-else-if="item.id === 'zones'" :size="compact ? 23 : 28" />
          <Home v-else-if="item.id === 'smart_home'" :size="compact ? 23 : 28" />
          <History v-else :size="compact ? 23 : 28" />
          <span v-if="item.id === 'zones' && zoneIssueCount > 0" class="badge">
            {{ zoneIssueCount }}
          </span>
        </div>
        <span class="nav-label">{{ item.label }}</span>
      </button>
    </nav>

    <button
      v-if="showPanicButton"
      type="button"
      class="panic-btn"
      :class="{ holding: isHolding }"
      title="Press and hold 2 seconds to trigger panic"
      @pointerdown="startHold"
      @pointerup="stopHold"
      @pointerleave="stopHold"
      @pointercancel="stopHold"
      @contextmenu.prevent
    >
      <span class="panic-fill" :style="{ height: `${holdProgress * 100}%` }" />
      <Siren :size="compact ? 22 : 26" class="panic-content" />
      <span class="panic-content">{{ isHolding ? 'Hold...' : 'Panic' }}</span>
    </button>
  </aside>
</template>

<style scoped>
.rail {
  width: 104px;
  background: var(--bg-rail);
  border-right: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 16px 10px 18px;
  gap: 14px;
  flex-shrink: 0;
}

.rail.compact {
  width: 80px;
  padding: 10px 6px 12px;
  gap: 8px;
}

.brand {
  width: 44px;
  height: 44px;
  border-radius: 13px;
  background: rgba(var(--ha-blue-rgb), 0.12);
  color: var(--ha-blue);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 2px;
}

.compact .brand {
  width: 36px;
  height: 36px;
  border-radius: 11px;
  margin-bottom: 0;
}

.brand-svg {
  width: 24px;
  height: 24px;
  display: block;
}

.compact .brand-svg {
  width: 20px;
  height: 20px;
}

.nav-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 100%;
  flex: 1;
}

.compact .nav-list {
  gap: 4px;
}

.nav-item {
  width: 100%;
  padding: 12px 6px;
  border-radius: 14px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  color: var(--text-secondary);
  transition: background-color 0.15s ease, color 0.15s ease;
}

.compact .nav-item {
  padding: 7px 4px;
  border-radius: 10px;
  gap: 3px;
}

.nav-item:hover {
  background: rgba(255, 255, 255, 0.04);
  color: var(--text-primary);
}

.nav-item.active {
  background: var(--bg-pill);
  color: var(--ha-blue);
}

.icon-wrap {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}

.badge {
  position: absolute;
  top: -6px;
  right: -10px;
  min-width: 17px;
  height: 17px;
  padding: 0 4px;
  border-radius: 999px;
  background: var(--accent-amber);
  color: #0b0f17;
  font-size: 10px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}

.nav-label {
  font-size: 12px;
  font-weight: 500;
  line-height: 1.15;
  text-align: center;
}

.compact .nav-label {
  font-size: 11px;
}

.panic-btn {
  position: relative;
  overflow: hidden;
  width: 100%;
  padding: 10px 6px;
  border-radius: 14px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  color: var(--accent-red);
  font-size: 12px;
  font-weight: 600;
  touch-action: none;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.panic-fill {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(var(--ha-red-rgb), 0.35);
  pointer-events: none;
}

.panic-content {
  position: relative;
  z-index: 1;
}

.panic-btn.holding {
  color: #ffffff;
}

.compact .panic-btn {
  padding: 6px 4px;
  font-size: 10px;
  gap: 2px;
}

.panic-btn:hover {
  background: rgba(var(--ha-red-rgb), 0.12);
}
</style>
