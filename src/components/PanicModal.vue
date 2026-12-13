<script setup lang="ts">
import { Siren, X } from 'lucide-vue-next';

const emit = defineEmits<{
  (e: 'confirm'): void;
  (e: 'cancel'): void;
}>();
</script>

<template>
  <div class="modal-backdrop" @click.self="emit('cancel')">
    <div class="dialog">
      <button type="button" class="close-btn" @click="emit('cancel')">
        <X :size="18" />
      </button>

      <div class="icon-badge">
        <Siren :size="28" />
      </div>

      <h3>Trigger Panic Alarm?</h3>
      <p class="desc">
        This will immediately sound the siren and send emergency alerts.
      </p>

      <div class="actions">
        <button type="button" class="btn secondary" @click="emit('cancel')">Cancel</button>
        <button type="button" class="btn danger" @click="emit('confirm')">
          Trigger Panic
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.modal-backdrop {
  position: absolute;
  inset: 0;
  background: rgba(5, 8, 12, 0.8);
  backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 50;
}

.dialog {
  width: 360px;
  max-width: 92%;
  background: var(--bg-elevated);
  border: none;
  border-radius: 20px;
  padding: 22px;
  text-align: center;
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
  width: 54px;
  height: 54px;
  border-radius: 16px;
  background: rgba(244, 63, 94, 0.16);
  color: var(--accent-red);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 12px;
}

h3 {
  font-size: 19px;
  font-weight: 600;
}

.desc {
  font-size: 13px;
  color: var(--text-secondary);
  margin: 8px 0 20px;
}

.actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.btn {
  padding: 12px;
  border-radius: 12px;
  font-size: 14px;
  font-weight: 600;
}

.btn.secondary {
  background: var(--bg-soft);
  color: var(--text-primary);
}

.btn.danger {
  background: var(--accent-red);
  color: #ffffff;
}
</style>
