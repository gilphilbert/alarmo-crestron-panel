<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { Shield, Lock, ShieldAlert } from 'lucide-vue-next';
import type { AlarmState } from '../types/alarmo';

const props = defineProps<{
  state: AlarmState;
  compact?: boolean;
}>();

const emit = defineEmits<{
  (e: 'wake'): void;
}>();

const now = ref(new Date());
let timer: number | null = null;
let wakeTimer: number | null = null;

function scheduleWake(): void {
  if (wakeTimer !== null) return;
  // Delay unmount slightly past pointerup/click so the tap never falls through to underlying cards
  wakeTimer = window.setTimeout(() => {
    wakeTimer = null;
    emit('wake');
  }, 150);
}

onMounted(() => {
  timer = window.setInterval(() => {
    now.value = new Date();
  }, 1000);
});

onUnmounted(() => {
  if (timer !== null) {
    window.clearInterval(timer);
  }
  if (wakeTimer !== null) {
    window.clearTimeout(wakeTimer);
  }
});

const timeText = computed(() =>
  now.value.toLocaleTimeString('en-US', {
    hour: 'numeric',
    minute: '2-digit',
    hour12: true,
  }),
);

const dateText = computed(() =>
  now.value.toLocaleDateString('en-US', {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
  }),
);

const stateLabel = computed(() => {
  switch (props.state) {
    case 'disarmed':
      return 'Disarmed';
    case 'arming':
      return 'Arming';
    case 'armed_away':
      return 'Armed Away';
    case 'armed_home':
      return 'Armed Home';
    case 'armed_night':
      return 'Armed Night';
    case 'armed_vacation':
      return 'Armed Vacation';
    case 'armed_custom_bypass':
      return 'Armed Custom';
    case 'pending':
      return 'Entry Delay';
    case 'triggered':
      return 'Triggered';
  }
});
</script>

<template>
  <div
    class="daydream"
    :class="{ compact }"
    role="button"
    tabindex="0"
    aria-label="Wake screen"
    @pointerdown.stop.prevent
    @touchstart.stop.prevent
    @pointerup.stop.prevent="scheduleWake"
    @touchend.stop.prevent="scheduleWake"
    @click.stop.prevent="scheduleWake"
    @keydown.enter.space.prevent="emit('wake')"
  >
    <div class="dd-clock">{{ timeText }}</div>
    <div class="dd-date">{{ dateText }}</div>

    <div class="dd-status">
      <ShieldAlert v-if="state === 'triggered' || state === 'pending'" :size="16" />
      <Shield v-else-if="state === 'disarmed'" :size="16" />
      <Lock v-else :size="16" />
      <span>{{ stateLabel }}</span>
    </div>

    <div class="dd-hint">Tap anywhere to wake</div>
  </div>
</template>

<style scoped>
.daydream {
  position: absolute;
  inset: 0;
  background: #000000;
  color: #8b929e;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  z-index: 80;
  cursor: pointer;
}

.dd-clock {
  font-size: 84px;
  font-weight: 300;
  letter-spacing: -0.03em;
  color: #b8bec8;
  font-variant-numeric: tabular-nums;
  line-height: 1;
}

.compact .dd-clock {
  font-size: 64px;
}

.dd-date {
  font-size: 18px;
  font-weight: 400;
  color: #666d78;
  margin-bottom: 12px;
}

.compact .dd-date {
  font-size: 15px;
  margin-bottom: 8px;
}

.dd-status {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  border-radius: 999px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  color: #9ca3af;
  font-size: 14px;
  font-weight: 500;
}

.dd-hint {
  position: absolute;
  bottom: 22px;
  font-size: 12px;
  color: #3f4550;
}
</style>
