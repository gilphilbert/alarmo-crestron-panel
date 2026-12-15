import { ref } from 'vue';
import type { AlarmBackend, DuplicatePanelWarning } from './alarmBackend';
import { syncHaClock } from '../utils/haClock';
import type {
  AlarmoSnapshot,
  ArmMode,
  ArmOptions,
  ServiceResult,
} from '../types/alarmo';

export class HaWebSocketBackend implements AlarmBackend {
  public snapshot = ref<AlarmoSnapshot>({
    state: 'disarmed',
    targetMode: null,
    enabledModes: ['away', 'home', 'night'],
    delaySecondsRemaining: 0,
    delayTotalSeconds: 0,
    codeArmRequired: false,
    codeDisarmRequired: true,
    chimeEnabled: true,
    showPanicButton: true,
    triggeredBy: null,
    sensors: [],
    smartDevices: [],
    activity: [],
    connected: false,
  });

  public duplicatePanelWarning = ref<DuplicatePanelWarning | null>(null);
  public wakeSignal = ref(0);
  private ws: WebSocket | null = null;
  private reconnectTimer: number | null = null;
  private countdownTimer: number | null = null;
  private reqId = 1;
  private pendingRequests = new Map<number, (res: ServiceResult) => void>();
  private initialFrontendVersion: string | null = null;
  private disposed = false;

  constructor(
    private readonly panelId: string,
    private readonly token: string,
  ) {
    this.connect();
    this.countdownTimer = window.setInterval(() => {
      const s = this.snapshot.value;
      if ((s.state === 'arming' || s.state === 'pending') && s.delaySecondsRemaining > 0) {
        s.delaySecondsRemaining -= 1;
      }
    }, 1000);
  }

  private buildWsUrl(): string {
    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const q = new URLSearchParams({ panel: this.panelId, token: this.token });
    if (new URLSearchParams(window.location.search).get('ch5') === '1') {
      q.set('ch5', '1');
    }
    return `${proto}//${window.location.host}/api/alarmo_crestron_panel/ws?${q.toString()}`;
  }

  private connect(): void {
    if (this.disposed) return;

    try {
      this.ws = new WebSocket(this.buildWsUrl());
    } catch {
      this.scheduleReconnect();
      return;
    }

    this.ws.onopen = () => {
      this.snapshot.value.connected = true;
    };

    this.ws.onmessage = (evt) => {
      try {
        const msg = JSON.parse(evt.data);
        if (msg.type === 'snapshot' && msg.data) {
          const snap = msg.data as AlarmoSnapshot;
          const ver = snap.panelConfig?.frontendVersion;
          if (ver) {
            if (this.initialFrontendVersion === null) {
              this.initialFrontendVersion = ver;
            } else if (ver !== this.initialFrontendVersion) {
              const nextUrl = new URL(window.location.href);
              nextUrl.searchParams.set('_v', ver);
              window.location.replace(nextUrl.toString());
              return;
            }
          }
          syncHaClock(snap.panelConfig?.serverTimeMs, snap.panelConfig?.serverTzOffsetMin);
          this.snapshot.value = snap;
        } else if (msg.type === 'duplicate_panel' && msg.existingIp) {
          this.duplicatePanelWarning.value = {
            panelId: String(msg.panelId || this.panelId),
            existingIp: String(msg.existingIp),
            clientIp: msg.clientIp ? String(msg.clientIp) : undefined,
          };
        } else if (msg.type === 'wake_daydream') {
          this.wakeSignal.value += 1;
        } else if (msg.type === 'result' && typeof msg.id === 'number') {
          const resolver = this.pendingRequests.get(msg.id);
          if (resolver) {
            this.pendingRequests.delete(msg.id);
            resolver({
              ok: Boolean(msg.ok),
              reason: msg.reason,
              message: msg.message,
            });
          }
        }
      } catch {
        // Ignore malformed frames
      }
    };

    this.ws.onclose = () => {
      this.snapshot.value.connected = false;
      this.scheduleReconnect();
    };

    this.ws.onerror = () => {
      this.snapshot.value.connected = false;
    };
  }

  private scheduleReconnect(): void {
    if (this.disposed || this.reconnectTimer !== null) return;
    this.reconnectTimer = window.setTimeout(() => {
      this.reconnectTimer = null;
      this.connect();
    }, 3000);
  }

  private sendCommand(payload: Record<string, unknown>): Promise<ServiceResult> {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      return Promise.resolve({
        ok: false,
        message: 'Not connected to Home Assistant',
      });
    }

    const id = this.reqId++;
    return new Promise((resolve) => {
      this.pendingRequests.set(id, resolve);
      this.ws!.send(JSON.stringify({ id, ...payload }));
      window.setTimeout(() => {
        if (this.pendingRequests.has(id)) {
          this.pendingRequests.delete(id);
          resolve({ ok: true });
        }
      }, 4000);
    });
  }

  public async arm(mode: ArmMode, options: ArmOptions = {}): Promise<ServiceResult> {
    const snap = this.snapshot.value;
    const blockingSensors = snap.sensors.filter(
      (s) => s.modes.includes(mode) && (s.isOpen || s.unavailable) && !s.bypassed,
    );

    if (blockingSensors.length > 0 && !options.forceBypass) {
      return {
        ok: false,
        reason: 'open_sensors',
        message: `${blockingSensors.length} zone issues`,
        openSensors: blockingSensors,
      };
    }

    const res = await this.sendCommand({
      command: 'arm',
      mode,
      code: options.code,
      forceBypass: Boolean(options.forceBypass),
    });

    if (!res.ok && res.reason === 'open_sensors') {
      const updatedBlocking = this.snapshot.value.sensors.filter(
        (s) => s.modes.includes(mode) && (s.isOpen || s.unavailable) && !s.bypassed,
      );
      return {
        ...res,
        openSensors: updatedBlocking,
      };
    }

    return res;
  }

  public async disarm(code?: string): Promise<ServiceResult> {
    return this.sendCommand({ command: 'disarm', code });
  }

  public async triggerPanic(): Promise<void> {
    await this.sendCommand({ command: 'panic' });
  }

  public async toggleChime(): Promise<void> {
    await this.sendCommand({ command: 'toggle_chime' });
  }

  public async toggleBypass(entityId: string): Promise<void> {
    const sensor = this.snapshot.value.sensors.find((s) => s.entityId === entityId);
    if (sensor) {
      sensor.bypassed = !sensor.bypassed;
    }
  }

  public async toggleSmartDevice(entityId: string): Promise<void> {
    await this.sendCommand({ command: 'toggle_smart_device', entityId });
  }

  public async setDialogState(dialog: 'bypass_prompt' | 'none'): Promise<void> {
    await this.sendCommand({ command: 'ui_state', dialog });
  }

  public dispose(): void {
    this.disposed = true;
    if (this.reconnectTimer !== null) {
      window.clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.countdownTimer !== null) {
      window.clearInterval(this.countdownTimer);
      this.countdownTimer = null;
    }
    this.ws?.close();
    this.ws = null;
  }
}
