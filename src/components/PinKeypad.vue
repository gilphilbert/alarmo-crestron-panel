<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue';
import { Delete, Eye, EyeOff, X } from 'lucide-vue-next';

const props = defineProps<{
  title: string;
  subtitle?: string;
  accentTone?: 'red' | 'blue' | 'purple' | 'teal' | 'amber' | null;
  errorMessage?: string;
  clearSeq?: number;
  codeFormat?: 'number' | 'text' | null;
  showDemoHint?: boolean;
  allowCancel?: boolean;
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

watch(
  () => props.clearSeq,
  () => {
    code.value = '';
  },
);

function pressChar(ch: string): void {
  if (!isTextMode.value && code.value.length >= 8) return;
  code.value += ch;
}

function backspace(): void {
  code.value = code.value.slice(0, -1);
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
  } else if (e.key === 'Escape' && props.allowCancel) {
    emit('cancel');
  }
}

onMounted(() => window.addEventListener('keydown', onKeyDown));
onUnmounted(() => window.removeEventListener('keydown', onKeyDown));
</script>

<template>
  <div
    class="pin-card"
    :class="{
      compact,
      'text-mode': isTextMode,
      shake: Boolean(props.errorMessage),
    }"
  >
    <div v-if="isTextMode" class="text-top-row">
      <div class="text-header-copy">
        <h3 :class="accentTone ? `tone-${accentTone}` : undefined">{{ title }}</h3>
        <p v-if="subtitle || showDemoHint" class="sub">
          {{ subtitle || 'Demo: password' }}
        </p>
      </div>

      <div class="text-input-row">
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
          <EyeOff v-if="showPassword" :size="20" />
          <Eye v-else :size="20" />
        </button>
      </div>

      <button
        v-if="allowCancel"
        type="button"
        class="cancel-pill"
        @click="emit('cancel')"
      >
        <X :size="18" />
        <span>Cancel</span>
      </button>
    </div>

    <template v-else>
      <div class="pin-header">
        <div class="pin-header-copy">
          <h3 :class="accentTone ? `tone-${accentTone}` : undefined">{{ title }}</h3>
          <p v-if="subtitle || showDemoHint" class="sub">
            {{ subtitle || 'Default PIN: 1234' }}
          </p>
        </div>
        <button
          v-if="allowCancel"
          type="button"
          class="cancel-pill"
          @click="emit('cancel')"
        >
          <X :size="16" />
          <span>Cancel</span>
        </button>
      </div>

      <div class="dots">
        <span
          v-for="i in 6"
          :key="i"
          class="dot"
          :class="{ filled: i <= code.length }"
        />
      </div>
    </template>

    <p v-if="errorMessage" class="err-msg">{{ errorMessage }}</p>

    <div v-if="isTextMode" class="qwerty">
      <div v-for="(row, rIdx) in textRows" :key="rIdx" class="qwerty-row">
        <button
          v-for="ch in row"
          :key="ch"
          type="button"
          class="q-key"
          @pointerdown.prevent="pressChar(ch)"
        >
          {{ ch }}
        </button>
      </div>
      <div class="qwerty-row">
        <button type="button" class="q-key wide muted" @pointerdown.prevent="backspace" aria-label="Backspace">
          <Delete :size="20" />
        </button>
        <button
          type="button"
          class="q-key wide confirm"
          :disabled="code.length === 0"
          @pointerdown.prevent="submit"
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
        @pointerdown.prevent="pressChar(d)"
      >
        {{ d }}
      </button>
      <button type="button" class="key muted" @pointerdown.prevent="backspace" aria-label="Backspace">
        <Delete :size="24" />
      </button>
      <button type="button" class="key" @pointerdown.prevent="pressChar('0')">0</button>
      <button
        type="button"
        class="key confirm"
        :disabled="code.length === 0"
        @pointerdown.prevent="submit"
      >
        OK
      </button>
    </div>
  </div>
</template>

<style scoped>
.pin-card {
  flex: 1;
  min-height: 0;
  background: var(--bg-card);
  border: 1px solid var(--border-subtle);
  box-shadow: var(--shadow-card);
  border-radius: 22px;
  padding: 18px 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.pin-card.compact {
  border-radius: 16px;
  padding: 12px 14px;
  gap: 8px;
}

.pin-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.pin-header-copy {
  min-width: 0;
}

h3 {
  font-size: 20px;
  font-weight: 600;
}

h3.tone-red {
  color: var(--ha-red);
}

h3.tone-blue {
  color: var(--ha-blue);
}

h3.tone-purple {
  color: var(--accent-purple);
}

h3.tone-teal {
  color: #14b8a6;
}

h3.tone-amber {
  color: var(--accent-amber);
}

.compact h3 {
  font-size: 16px;
}

.sub {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 2px;
}

.compact .sub {
  font-size: 12px;
}

.cancel-pill {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 8px 12px;
  border-radius: 10px;
  background: var(--bg-soft);
  color: var(--text-secondary);
  font-size: 13px;
  font-weight: 600;
  flex-shrink: 0;
}

.cancel-pill:hover {
  background: var(--bg-soft-hover);
  color: var(--text-primary);
}

.dots {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 14px;
  padding: 8px 0 4px;
}

.compact .dots {
  gap: 12px;
  padding: 4px 0 2px;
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
  font-weight: 600;
  text-align: center;
}

.keypad {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  grid-template-rows: repeat(4, minmax(0, 1fr));
  gap: 10px;
}

.compact .keypad {
  gap: 8px;
}

.key {
  min-height: 52px;
  border-radius: 14px;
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
  min-height: 44px;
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
  font-size: 18px;
}

.key.confirm:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* Text / QWERTY full-width mode */
.text-top-row {
  display: flex;
  align-items: center;
  gap: 14px;
}

.text-header-copy {
  flex-shrink: 0;
}

.text-input-row {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--bg-app);
  border: 1.5px solid rgba(var(--ha-blue-rgb), 0.5);
  border-radius: 12px;
  padding: 8px 14px;
}

.compact .text-input-row {
  padding: 6px 10px;
}

.text-code-input {
  flex: 1;
  min-width: 0;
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
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.compact .qwerty {
  gap: 6px;
}

.qwerty-row {
  flex: 1;
  min-height: 0;
  display: flex;
  justify-content: center;
  gap: 8px;
}

.compact .qwerty-row {
  gap: 6px;
}

.q-key {
  flex: 1;
  max-width: 96px;
  min-height: 44px;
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
  border-radius: 10px;
  font-size: 18px;
}

.q-key:hover:not(:disabled) {
  background: var(--bg-key-hover);
}

.q-key:active:not(:disabled) {
  transform: scale(0.96);
}

.q-key.muted {
  color: var(--text-secondary);
}

.q-key.wide {
  max-width: 240px;
}

.q-key.confirm {
  background: rgba(16, 217, 129, 0.18);
  color: var(--accent-emerald);
}

.q-key.confirm:disabled {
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
