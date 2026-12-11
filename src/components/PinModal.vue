<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { Delete, Eye, EyeOff, X } from 'lucide-vue-next';

const props = defineProps<{
  title: string;
  subtitle?: string;
  errorMessage?: string;
  countdownSeconds?: number;
  urgentState?: 'pending' | 'triggered' | null;
  codeFormat?: 'number' | 'text' | null;
  showDemoHint?: boolean;
  compact?: boolean;
}>();

const emit = defineEmits<{
  (e: 'submit', code: string): void;
  (e: 'cancel'): void;
}>();

const code = ref('');
const showPassword = ref(false);
const isTextMode = computed(() => props.codeFormat === 'text');

const textRows = [
  ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0'],
  ['q', 'w', 'e', 'r', 't', 'y', 'u', 'i', 'o', 'p'],
  ['a', 's', 'd', 'f', 'g', 'h', 'j', 'k', 'l'],
  ['z', 'x', 'c', 'v', 'b', 'n', 'm'],
];

function pressChar(ch: string): void {
  if (!isTextMode.value && code.value.length >= 8) return;
  code.value += ch;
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
  if (isTextMode.value ? e.key.length === 1 && !e.ctrlKey && !e.metaKey : /^\d$/.test(e.key)) {
    pressChar(e.key);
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
        'text-mode': isTextMode,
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
        {{
          subtitle ||
          (isTextMode
            ? showDemoHint
              ? 'Enter password (demo: password)'
              : 'Enter your alarm password'
            : showDemoHint
              ? 'Enter PIN (default: 1234)'
              : 'Enter your PIN')
        }}
      </p>

      <div v-if="isTextMode" class="text-input-row">
        <input
          v-model="code"
          :type="showPassword ? 'text' : 'password'"
          class="text-code-input"
          placeholder="Password"
          autocomplete="off"
          inputmode="none"
          readonly
        />
        <button type="button" class="eye-btn" @click="showPassword = !showPassword">
          <EyeOff v-if="showPassword" :size="18" />
          <Eye v-else :size="18" />
        </button>
      </div>

      <div v-else class="dots">
        <span
          v-for="i in 6"
          :key="i"
          class="dot"
          :class="{ filled: i <= code.length }"
        />
      </div>

      <p v-if="errorMessage" class="err-msg">{{ errorMessage }}</p>

      <div v-if="isTextMode" class="qwerty">
        <div v-for="(row, rIdx) in textRows" :key="rIdx" class="qwerty-row">
          <button
            v-for="ch in row"
            :key="ch"
            type="button"
            class="q-key"
            @click="pressChar(ch)"
          >
            {{ ch }}
          </button>
        </div>
        <div class="qwerty-row">
          <button type="button" class="q-key wide muted" @click="backspace">
            <Delete :size="17" />
          </button>
          <button
            type="button"
            class="q-key wide confirm"
            :disabled="code.length === 0"
            @click="submit"
          >
            OK
          </button>
        </div>
      </div>

      <div v-else class="keypad">
        <button
          v-for="d in ['1', '2', '3', '4', '5', '6', '7', '8', '9']"
          :key="d"
          type="button"
          class="key"
          @click="pressChar(d)"
        >
          {{ d }}
        </button>
        <button type="button" class="key muted" @click="backspace" aria-label="Backspace">
          <Delete :size="20" />
        </button>
        <button type="button" class="key" @click="pressChar('0')">0</button>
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
  width: 420px;
  max-width: 92%;
  max-height: 96%;
  overflow-y: auto;
  background: var(--bg-elevated);
  border-radius: 24px;
  padding: 20px 24px;
  text-align: center;
  position: relative;
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35);
}

.pin-modal.compact {
  width: 360px;
  padding: 14px 20px;
  border-radius: 20px;
}

.pin-modal.text-mode {
  width: min(880px, 94%);
  padding: 18px 22px;
  max-height: 96%;
  overflow-y: auto;
}

.pin-modal.compact.text-mode {
  width: 94%;
  padding: 14px 16px;
}

.text-input-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 10px 0 6px;
  background: var(--bg-key);
  border-radius: 12px;
  padding: 6px 12px;
}

.compact .text-input-row {
  margin: 8px 0 4px;
  padding: 4px 10px;
}

.text-code-input {
  flex: 1;
  background: transparent;
  border: none;
  color: var(--text-primary);
  font-size: 18px;
  outline: none;
}

.eye-btn {
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  padding: 4px;
}

.qwerty {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 8px;
}

.compact .qwerty {
  gap: 6px;
  margin-top: 6px;
}

.qwerty-row {
  display: flex;
  justify-content: center;
  gap: 8px;
}

.compact .qwerty-row {
  gap: 6px;
}

.q-key {
  flex: 1;
  max-width: 78px;
  height: 58px;
  border-radius: 12px;
  background: var(--bg-key);
  border: 1px solid var(--border-subtle);
  font-size: 20px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background-color 0.1s ease, transform 0.08s ease;
}

.compact .q-key {
  max-width: 82px;
  height: 52px;
  border-radius: 10px;
  font-size: 18px;
}

.q-key:hover:not(:disabled) {
  background: var(--bg-key-hover);
}

.q-key:active:not(:disabled) {
  transform: scale(0.96);
}

.q-key.wide {
  max-width: 200px;
}

.compact .q-key.wide {
  max-width: 180px;
}

.q-key.confirm {
  background: rgba(16, 217, 129, 0.18);
  color: var(--accent-emerald);
}

.q-key.confirm:disabled {
  opacity: 0.4;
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
  width: 14px;
  height: 14px;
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
  gap: 12px;
  margin-top: 14px;
}

.compact .keypad {
  gap: 8px;
  margin-top: 10px;
}

.key {
  height: 74px;
  border-radius: 16px;
  background: var(--bg-key);
  border: 1px solid var(--border-subtle);
  font-size: 26px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background-color 0.1s ease, transform 0.08s ease;
}

.compact .key {
  height: 68px;
  font-size: 22px;
  border-radius: 12px;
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
