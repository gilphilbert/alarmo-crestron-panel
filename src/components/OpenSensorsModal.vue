<script setup lang="ts">
import { AlertTriangle, X } from 'lucide-vue-next';
import type { ArmMode, ZoneSensor } from '../types/alarmo';

defineProps<{
  mode: ArmMode;
  openSensors: ZoneSensor[];
}>();

const emit = defineEmits<{
  (e: 'bypass-and-arm'): void;
  (e: 'cancel'): void;
}>();

let pointerDownOnBackdrop = false;

function onBackdropPointerDown(e: PointerEvent): void {
  pointerDownOnBackdrop = e.target === e.currentTarget;
}

function onBackdropClick(e: MouseEvent): void {
  if (pointerDownOnBackdrop && e.target === e.currentTarget) {
    emit('cancel');
  }
  pointerDownOnBackdrop = false;
}
</script>

<template>
  <div
    class="modal-backdrop"
    @pointerdown="onBackdropPointerDown"
    @click="onBackdropClick"
  >
    <div class="dialog">
      <button type="button" class="close-btn" @click="emit('cancel')">
        <X :size="18" />
      </button>

      <div class="icon-badge">
        <AlertTriangle :size="26" />
      </div>

      <h3>Open Sensors Detected</h3>
      <p class="desc">
        Cannot arm {{ mode === 'home' ? 'Home' : mode }} while these sensors are active or offline:
      </p>

      <ul class="sensor-list">
        <li v-for="s in openSensors" :key="s.entityId">
          <span>{{ s.name }}</span>
          <span class="area">{{ s.unavailable ? 'Offline' : 'Active' }} · {{ s.area }}</span>
        </li>
      </ul>

      <div class="actions">
        <button type="button" class="btn secondary" @click="emit('cancel')">Cancel</button>
        <button type="button" class="btn primary" @click="emit('bypass-and-arm')">
          Bypass & Arm
        </button>
      </div>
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
  z-index: 50;
}

.dialog {
  width: 390px;
  max-width: 92%;
  background: var(--bg-elevated);
  border: none;
  border-radius: 20px;
  padding: 22px;
  position: relative;
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35);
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
  background: rgba(245, 158, 11, 0.15);
  color: var(--accent-amber);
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
  justify-content: space-between;
  padding: 10px 12px;
  border-radius: 10px;
  background: var(--bg-soft);
  font-size: 13px;
  font-weight: 500;
}

.area {
  color: var(--text-secondary);
}

.actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.btn {
  padding: 11px;
  border-radius: 12px;
  font-size: 14px;
  font-weight: 600;
}

.btn.secondary {
  background: var(--bg-soft);
  color: var(--text-primary);
}

.btn.primary {
  background: var(--accent-amber);
  color: #090d13;
}
</style>
