<script setup lang="ts">
import { X, Monitor, Sliders } from 'lucide-vue-next';
import type { ArmMode, PanelResolution, PanelTheme, ZoneSensor } from '../types/alarmo';

defineProps<{
  sensors: ZoneSensor[];
  codeArmRequired: boolean;
  codeFormat: 'number' | 'text' | null;
  showPanicButton: boolean;
  enabledModes: ArmMode[];
  resolution: PanelResolution;
  theme: PanelTheme;
  daydreamTimeoutSec: number;
  connected: boolean;
  wifiConnected: boolean | null;
}>();

const emit = defineEmits<{
  (e: 'close'): void;
  (e: 'toggle-sensor', entityId: string, isOpen: boolean): void;
  (e: 'toggle-offline', entityId: string, unavailable: boolean): void;
  (e: 'toggle-tamper', entityId: string, tamper: boolean): void;
  (e: 'toggle-low-battery', entityId: string, current: number | null): void;
  (e: 'toggle-code-arm', required: boolean): void;
  (e: 'set-code-format', format: 'number' | 'text' | null): void;
  (e: 'toggle-panic-button', show: boolean): void;
  (e: 'set-enabled-modes', modes: ArmMode[]): void;
  (e: 'set-resolution', res: PanelResolution): void;
  (e: 'set-theme', theme: PanelTheme): void;
  (e: 'set-daydream-timeout', seconds: number): void;
  (e: 'preview-daydream'): void;
  (e: 'toggle-connected', connected: boolean): void;
  (e: 'set-wifi', wifi: boolean | null): void;
}>();
</script>

<template>
  <div class="drawer-backdrop" @click.self="emit('close')">
    <aside class="drawer">
      <div class="drawer-header">
        <div class="title-row">
          <Sliders :size="18" />
          <h3>Alarmo Simulator</h3>
        </div>
        <button type="button" class="close-btn" @click="emit('close')">
          <X :size="18" />
        </button>
      </div>

      <div class="drawer-body">
        <section class="sim-section">
          <div class="sec-title">
            <Monitor :size="14" />
            <span>Panel Preview Size</span>
          </div>
          <div class="res-row">
            <button
              type="button"
              class="res-btn"
              :class="{ active: resolution === 'tsw-760' }"
              @click="emit('set-resolution', 'tsw-760')"
            >
              TSW-760 (1024x600 · 7")
            </button>
            <button
              type="button"
              class="res-btn"
              :class="{ active: resolution === 'tsw-560' }"
              @click="emit('set-resolution', 'tsw-560')"
            >
              TSW-560 (960x540 · 5")
            </button>
            <button
              type="button"
              class="res-btn"
              :class="{ active: resolution === 'full' }"
              @click="emit('set-resolution', 'full')"
            >
              Full Window
            </button>
          </div>
          <div class="res-row" style="flex-direction: row;">
            <button
              type="button"
              class="res-btn"
              style="flex: 1; text-align: center;"
              :class="{ active: theme === 'dark' }"
              @click="emit('set-theme', 'dark')"
            >
              Dark Theme
            </button>
            <button
              type="button"
              class="res-btn"
              style="flex: 1; text-align: center;"
              :class="{ active: theme === 'light' }"
              @click="emit('set-theme', 'light')"
            >
              Light Theme (White)
            </button>
          </div>
          <label class="toggle-row">
            <span>Home Assistant connected</span>
            <input
              type="checkbox"
              :checked="connected"
              @change="emit('toggle-connected', ($event.target as HTMLInputElement).checked)"
            />
          </label>
          <div class="res-row" style="flex-direction: row;">
            <button
              type="button"
              class="res-btn"
              style="flex: 1; text-align: center;"
              :class="{ active: wifiConnected === null }"
              @click="emit('set-wifi', null)"
            >
              Wired PoE
            </button>
            <button
              type="button"
              class="res-btn"
              style="flex: 1; text-align: center;"
              :class="{ active: wifiConnected === true }"
              @click="emit('set-wifi', true)"
            >
              x70 Wi-Fi On
            </button>
            <button
              type="button"
              class="res-btn"
              style="flex: 1; text-align: center;"
              :class="{ active: wifiConnected === false }"
              @click="emit('set-wifi', false)"
            >
              Wi-Fi Off
            </button>
          </div>
        </section>

        <section class="sim-section">
          <div class="sec-title">Alarmo Options (HA Integration Config)</div>
          <div class="res-row" style="flex-direction: row;">
            <button
              type="button"
              class="res-btn"
              style="flex: 1; text-align: center;"
              :class="{ active: enabledModes.length === 2 }"
              @click="emit('set-enabled-modes', ['away', 'home'])"
            >
              2 Modes
            </button>
            <button
              type="button"
              class="res-btn"
              style="flex: 1; text-align: center;"
              :class="{ active: enabledModes.length === 3 }"
              @click="emit('set-enabled-modes', ['away', 'home', 'night'])"
            >
              3 Modes
            </button>
            <button
              type="button"
              class="res-btn"
              style="flex: 1; text-align: center;"
              :class="{ active: enabledModes.length === 5 }"
              @click="emit('set-enabled-modes', ['away', 'home', 'night', 'vacation', 'custom'])"
            >
              5 Modes
            </button>
          </div>
          <div class="res-row" style="flex-direction: row;">
            <button
              type="button"
              class="res-btn"
              style="flex: 1; text-align: center;"
              :class="{ active: codeFormat === 'number' }"
              @click="emit('set-code-format', 'number')"
            >
              PIN (1234)
            </button>
            <button
              type="button"
              class="res-btn"
              style="flex: 1; text-align: center;"
              :class="{ active: codeFormat === 'text' }"
              @click="emit('set-code-format', 'text')"
            >
              Text (password)
            </button>
            <button
              type="button"
              class="res-btn"
              style="flex: 1; text-align: center;"
              :class="{ active: codeFormat === null }"
              @click="emit('set-code-format', null)"
            >
              No Code
            </button>
          </div>
          <label class="toggle-row">
            <span>Require code when arming</span>
            <input
              type="checkbox"
              :checked="codeArmRequired"
              :disabled="codeFormat === null"
              @change="emit('toggle-code-arm', ($event.target as HTMLInputElement).checked)"
            />
          </label>
          <label class="toggle-row">
            <span>Show Panic button (2s press-and-hold)</span>
            <input
              type="checkbox"
              :checked="showPanicButton"
              @change="emit('toggle-panic-button', ($event.target as HTMLInputElement).checked)"
            />
          </label>
          <div class="res-row" style="flex-direction: row;">
            <button
              type="button"
              class="res-btn"
              style="flex: 1; text-align: center;"
              :class="{ active: daydreamTimeoutSec === 0 }"
              @click="emit('set-daydream-timeout', 0)"
            >
              Daydream Off
            </button>
            <button
              type="button"
              class="res-btn"
              style="flex: 1; text-align: center;"
              :class="{ active: daydreamTimeoutSec === 10 }"
              @click="emit('set-daydream-timeout', 10)"
            >
              Auto 10s
            </button>
            <button
              type="button"
              class="res-btn"
              style="flex: 1; text-align: center;"
              @click="emit('preview-daydream')"
            >
              Preview Now
            </button>
          </div>
        </section>

        <section class="sim-section">
          <div class="sec-title">Simulate Sensors (Open / Low Battery)</div>
          <div class="sensor-sim-list">
            <div v-for="s in sensors" :key="s.entityId" class="sim-sensor-row">
              <div class="sim-sensor-name">{{ s.name }}</div>
              <div class="sim-controls">
                <button
                  type="button"
                  class="mini-btn"
                  :class="{ active: s.isOpen }"
                  @click="emit('toggle-sensor', s.entityId, !s.isOpen)"
                >
                  {{ s.isOpen ? 'Open' : 'Closed' }}
                </button>
                <button
                  type="button"
                  class="mini-btn"
                  :class="{ warn: s.unavailable }"
                  @click="emit('toggle-offline', s.entityId, !s.unavailable)"
                >
                  {{ s.unavailable ? 'Offline' : 'Online' }}
                </button>
                <button
                  type="button"
                  class="mini-btn"
                  :class="{ warn: s.tamper }"
                  @click="emit('toggle-tamper', s.entityId, !s.tamper)"
                >
                  {{ s.tamper ? 'Tamper' : 'OK' }}
                </button>
                <button
                  v-if="s.batteryLevel !== null"
                  type="button"
                  class="mini-btn"
                  :class="{ warn: s.batteryLevel < 10, active: s.batteryLevel >= 10 && s.batteryLevel < 20 }"
                  @click="emit('toggle-low-battery', s.entityId, s.batteryLevel)"
                >
                  {{ s.batteryLevel }}%
                </button>
              </div>
            </div>
          </div>
        </section>
      </div>
    </aside>
  </div>
</template>

<style scoped>
.drawer-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(5, 8, 12, 0.65);
  display: flex;
  justify-content: flex-end;
  z-index: 100;
}

.drawer {
  width: 360px;
  max-width: 92vw;
  height: 100%;
  background: #101620;
  border-left: 1px solid var(--border-strong);
  display: flex;
  flex-direction: column;
}

.drawer-header {
  padding: 18px 20px;
  border-bottom: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.title-row h3 {
  font-size: 16px;
  font-weight: 600;
}

.close-btn {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
}

.drawer-body {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.sim-section {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.sec-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-secondary);
}

.res-row {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.res-btn {
  padding: 9px 12px;
  border-radius: 10px;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  text-align: left;
  font-size: 13px;
  color: var(--text-secondary);
}

.res-btn.active {
  background: var(--bg-pill);
  border-color: var(--accent-blue);
  color: var(--text-primary);
}

.toggle-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 13px;
  padding: 10px 12px;
  background: var(--bg-card);
  border-radius: 10px;
  cursor: pointer;
}

.sensor-sim-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.sim-sensor-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 9px 12px;
  background: var(--bg-card);
  border-radius: 10px;
}

.sim-sensor-name {
  font-size: 13px;
  font-weight: 500;
}

.sim-controls {
  display: flex;
  gap: 6px;
}

.mini-btn {
  padding: 5px 9px;
  border-radius: 7px;
  font-size: 11px;
  font-weight: 600;
  background: rgba(255, 255, 255, 0.06);
  color: var(--text-secondary);
}

.mini-btn.active {
  background: rgba(245, 158, 11, 0.2);
  color: var(--accent-amber);
}

.mini-btn.warn {
  background: rgba(244, 63, 94, 0.18);
  color: var(--accent-red);
}
</style>
