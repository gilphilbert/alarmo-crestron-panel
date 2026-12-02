<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';
import { Delete, X } from 'lucide-vue-next';

const props = defineProps<{
  title: string;
  subtitle?: string;
  errorMessage?: string;
  countdownSeconds?: number;
  urgentState?: 'pending' | 'triggered' | null;
  showDemoHint?: boolean;
  compact?: boolean;
}>();

const emit = defineEmits<{
  (e: 'submit', code: string): void;
  (e: 'cancel'): void;
}>();

const code = ref('');

function pressDigit(digit: string): void {
  if (code.value.length >= 8) return;
  code.value += digit;
  if (code.value.length === 4) {
    // Allow 4-digit auto-submit feel or user can press Enter/Check
  }
}

function backspace(): void {
  code.value = code.value.slice(0, -1);
}

function clearCode(): void {
  code.value = '';
}

function submit(): void {
  if (!code.value) return;
  emit('submit', code.value);
}

function onKeyDown(e: KeyboardEvent): void {
  if (/^\d$/.test(e.key)) {
    pressDigit(e.key);
  } else if (e.key === 'Backspace') {
    backspace();
  } else if (e.key === 'Enter') {
    submit();
  } else if (e.key === 'Escape') {
    emit('cancel');
  }
}

onMounted(() => window.addEventListener('keydown', onKeyDown));
onUnmounted(() => window.removeEventListener('keydown', onKeyDown));

defineExpose({ clearCode });
</script>

<template>
  <div
    class="modal-backdrop"
    :class="{
      'backdrop-pending': urgentState === 'pending',
      'backdrop-triggered': urgentState === 'triggered',
    }"
    @click.self="emit('cancel')"
  >
    <div
      class="pin-modal"
      :class="{
        compact,
        shake: Boolean(props.errorMessage),
      }"
    >
      <button type="button" class="close-btn" @click="emit('cancel')">
        <X :size="20" />
      </button>

      <div v-if="urgentState" class="urgent-banner" :class="urgentState">
        <span v-if="urgentState === 'pending'">
          Entry Delay · {{ countdownSeconds ?? 0 }}s
        </span>
        <span v-else>ALARM TRIGGERED</span>
      </div>

      <h3>{{ title }}</h3>
      <p class="sub">
        {{ subtitle || (showDemoHint ? 'Enter PIN (default: 1234)' : 'Enter your PIN') }}
      </p>

      <div class="dots">
        <span
          v-for="i in 6"
          :key="i"
          class="dot"
          :class="{ filled: i <= code.length }"
        />
      </div>

      <p v-if="errorMessage" class="err-msg">{{ errorMessage }}</p>

      <div class="keypad">
        <button
          v-for="d in ['1', '2', '3', '4', '5', '6', '7', '8', '9']"
          :key="d"
          type="button"
          class="key"
          @click="pressDigit(d)"
        >
          {{ d }}
        </button>
        <button type="button" class="key muted" @click="backspace" aria-label="Backspace">
          <Delete :size="20" />
        </button>
        <button type="button" class="key" @click="pressDigit('0')">0</button>
        <button
          type="button"
          class="key confirm"
          :disabled="code.length === 0"
          @click="submit"
        >
          OK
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

.modal-backdrop.backdrop-pending {
  box-shadow: inset 0 0 95px 22px rgba(245, 158, 11, 0.55);
}

.modal-backdrop.backdrop-triggered {
  box-shadow: inset 0 0 115px 28px rgba(var(--ha-red-rgb), 0.72);
  animation: backdrop-pulse 1.2s ease-in-out infinite;
}

@keyframes backdrop-pulse {
  0%, 100% {
    box-shadow: inset 0 0 100px 22px rgba(var(--ha-red-rgb), 0.6);
  }
  50% {
    box-shadow: inset 0 0 130px 34px rgba(var(--ha-red-rgb), 0.85);
  }
}

.pin-modal {
  width: 340px;
  background: var(--bg-elevated);
  border-radius: 24px;
  padding: 24px;
  text-align: center;
  position: relative;
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35);
}

.pin-modal.compact {
  width: 280px;
  padding: 16px;
  border-radius: 18px;
}

.close-btn {
  position: absolute;
  top: 14px;
  right: 14px;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary);
}

.close-btn:hover {
  background: rgba(255, 255, 255, 0.06);
  color: var(--text-primary);
}

h3 {
  font-size: 20px;
  font-weight: 600;
}

.compact h3 {
  font-size: 16px;
}

.urgent-banner {
  display: inline-block;
  padding: 5px 12px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.03em;
  text-transform: uppercase;
  margin-bottom: 10px;
  font-variant-numeric: tabular-nums;
}

.urgent-banner.pending {
  background: rgba(245, 158, 11, 0.16);
  border: 1px solid rgba(245, 158, 11, 0.4);
  color: var(--accent-amber);
}

.urgent-banner.triggered {
  background: rgba(244, 63, 94, 0.2);
  border: 1px solid rgba(244, 63, 94, 0.5);
  color: var(--accent-red);
}

.sub {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 4px;
}

.dots {
  display: flex;
  justify-content: center;
  gap: 12px;
  margin: 18px 0 10px;
}

.compact .dots {
  margin: 10px 0 6px;
}

.dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  border: 2px solid var(--border-strong);
  transition: background-color 0.12s ease, border-color 0.12s ease;
}

.dot.filled {
  background: var(--accent-emerald);
  border-color: var(--accent-emerald);
}

.err-msg {
  font-size: 13px;
  color: var(--accent-red);
  margin-bottom: 8px;
  font-weight: 600;
}

.keypad {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  margin-top: 14px;
}

.compact .keypad {
  gap: 6px;
  margin-top: 10px;
}

.key {
  height: 58px;
  border-radius: 14px;
  background: var(--bg-key);
  border: 1px solid var(--border-subtle);
  font-size: 22px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background-color 0.1s ease, transform 0.08s ease;
}

.compact .key {
  height: 44px;
  font-size: 17px;
  border-radius: 10px;
}

.key:hover:not(:disabled) {
  background: var(--bg-key-hover);
}

.key:active:not(:disabled) {
  transform: scale(0.96);
}

.key.muted {
  color: var(--text-secondary);
}

.key.confirm {
  background: rgba(16, 217, 129, 0.18);
  color: var(--accent-emerald);
  font-size: 16px;
}

.key.confirm:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

@keyframes shake {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-6px); }
  75% { transform: translateX(6px); }
}

.shake {
  animation: shake 0.24s ease;
}
</style>
