import { ref } from 'vue';
import type { AlarmBackend } from './alarmBackend';
import type {
  ActivityEntry,
  AlarmoSnapshot,
  AlarmState,
  ArmMode,
  ArmOptions,
  ServiceResult,
  ZoneSensor,
} from '../types/alarmo';

const INITIAL_SENSORS: ZoneSensor[] = [
  {
    entityId: 'binary_sensor.front_door',
    name: 'Front Door',
    area: 'Entryway',
    deviceClass: 'door',
    isOpen: false,
    bypassed: false,
    modes: ['away', 'home', 'night'],
    batteryLevel: 92,
    tamper: false,
    unavailable: false,
    lastChanged: new Date(Date.now() - 18 * 60_000).toISOString(),
  },
  {
    entityId: 'binary_sensor.back_patio_door',
    name: 'Back Patio Door',
    area: 'Kitchen',
    deviceClass: 'door',
    isOpen: false,
    bypassed: false,
    modes: ['away', 'home', 'night'],
    batteryLevel: 84,
    tamper: false,
    unavailable: false,
    lastChanged: new Date(Date.now() - 2 * 3600_000).toISOString(),
  },
  {
    entityId: 'binary_sensor.garage_entry_door',
    name: 'Garage Entry Door',
    area: 'Garage',
    deviceClass: 'door',
    isOpen: false,
    bypassed: false,
    modes: ['away', 'home', 'night'],
    batteryLevel: 12,
    tamper: false,
    unavailable: false,
    lastChanged: new Date(Date.now() - 45 * 60_000).toISOString(),
  },
  {
    entityId: 'binary_sensor.living_room_window',
    name: 'Living Room Window',
    area: 'Living Room',
    deviceClass: 'window',
    isOpen: false,
    bypassed: false,
    modes: ['away', 'home', 'night', 'vacation', 'custom'],
    batteryLevel: 76,
    tamper: false,
    unavailable: false,
    lastChanged: new Date(Date.now() - 6 * 3600_000).toISOString(),
  },
  {
    entityId: 'binary_sensor.hallway_motion',
    name: 'Hallway Motion',
    area: 'Entryway',
    deviceClass: 'motion',
    isOpen: false,
    bypassed: false,
    modes: ['away'],
    batteryLevel: 68,
    tamper: false,
    unavailable: false,
    lastChanged: new Date(Date.now() - 5 * 60_000).toISOString(),
  },
  {
    entityId: 'binary_sensor.living_room_motion',
    name: 'Living Room Motion',
    area: 'Living Room',
    deviceClass: 'motion',
    isOpen: false,
    bypassed: false,
    modes: ['away', 'night'],
    batteryLevel: 95,
    tamper: false,
    unavailable: false,
    lastChanged: new Date(Date.now() - 12 * 60_000).toISOString(),
  },
  {
    entityId: 'binary_sensor.kitchen_glassbreak',
    name: 'Kitchen Glassbreak',
    area: 'Kitchen',
    deviceClass: 'glass',
    isOpen: false,
    bypassed: false,
    modes: ['away', 'home', 'night'],
    batteryLevel: 8,
    tamper: false,
    unavailable: false,
    lastChanged: new Date(Date.now() - 24 * 3600_000).toISOString(),
  },
  {
    entityId: 'binary_sensor.hallway_smoke',
    name: 'Hallway Smoke & CO',
    area: 'Hallway',
    deviceClass: 'smoke',
    isOpen: false,
    bypassed: false,
    modes: ['away', 'home', 'night'],
    batteryLevel: null,
    tamper: false,
    unavailable: false,
    lastChanged: new Date(Date.now() - 72 * 3600_000).toISOString(),
  },
];

const INITIAL_ACTIVITY: ActivityEntry[] = [
  {
    id: 'evt-1',
    timestamp: new Date(Date.now() - 20 * 60_000).toISOString(),
    type: 'disarm',
    title: 'Disarmed via Keypad',
    detail: 'Front Door entry delay cleared (PIN accepted)',
  },
  {
    id: 'evt-2',
    timestamp: new Date(Date.now() - 52 * 60_000).toISOString(),
    type: 'warning',
    title: 'Low Battery Detected',
    detail: 'Kitchen Glassbreak reported 8% battery',
  },
  {
    id: 'evt-3',
    timestamp: new Date(Date.now() - 3 * 3600_000).toISOString(),
    type: 'arm',
    title: 'Armed Away',
    detail: 'All 8 zones closed',
  },
];

export class MockAlarmoBackend implements AlarmBackend {
  public snapshot = ref<AlarmoSnapshot>({
    state: 'disarmed',
    targetMode: null,
    enabledModes: ['away', 'home', 'night', 'vacation', 'custom'],
    delaySecondsRemaining: 0,
    delayTotalSeconds: 0,
    codeArmRequired: false,
    codeDisarmRequired: true,
    codeFormat: 'number',
    chimeEnabled: true,
    showPanicButton: true,
    triggeredBy: null,
    sensors: INITIAL_SENSORS.map((s) => ({ ...s })),
    smartDevices: [
      {
        entityId: 'lock.front_door',
        name: 'Front Door Lock',
        kind: 'lock',
        isActive: true,
        subtitle: 'Locked',
      },
      {
        entityId: 'light.porch',
        name: 'Front Porch Light',
        kind: 'light',
        isActive: false,
        subtitle: 'Off',
      },
      {
        entityId: 'light.entry_hall',
        name: 'Entry Hallway',
        kind: 'light',
        isActive: true,
        subtitle: 'On · 60%',
      },
      {
        entityId: 'cover.garage_door',
        name: 'Garage Door',
        kind: 'cover',
        isActive: false,
        subtitle: 'Closed',
      },
    ],
    activity: INITIAL_ACTIVITY.map((a) => ({ ...a })),
    connected: true,
  });

  public pinCode = '1234';
  public textPassword = 'password';
  public exitDelaySeconds = 15;
  public entryDelaySeconds = 15;

  private get activeCode(): string {
    return this.snapshot.value.codeFormat === 'text' ? this.textPassword : this.pinCode;
  }

  private countdownTimer: number | null = null;

  private modeToArmedState(mode: ArmMode): AlarmState {
    switch (mode) {
      case 'away':
        return 'armed_away';
      case 'home':
        return 'armed_home';
      case 'night':
        return 'armed_night';
      case 'vacation':
        return 'armed_vacation';
      case 'custom':
        return 'armed_custom_bypass';
    }
  }

  private modeLabel(mode: ArmMode): string {
    switch (mode) {
      case 'away':
        return 'Away';
      case 'home':
        return 'Home';
      case 'night':
        return 'Night';
      case 'vacation':
        return 'Vacation';
      case 'custom':
        return 'Custom';
    }
  }

  private pushActivity(
    type: ActivityEntry['type'],
    title: string,
    detail: string,
  ): void {
    this.snapshot.value.activity.unshift({
      id: `evt-${Date.now()}-${Math.random().toString(16).slice(2, 6)}`,
      timestamp: new Date().toISOString(),
      type,
      title,
      detail,
    });
    if (this.snapshot.value.activity.length > 50) {
      this.snapshot.value.activity.pop();
    }
  }

  private clearCountdown(): void {
    if (this.countdownTimer !== null) {
      window.clearInterval(this.countdownTimer);
      this.countdownTimer = null;
    }
    this.snapshot.value.delaySecondsRemaining = 0;
    this.snapshot.value.delayTotalSeconds = 0;
  }

  public async arm(mode: ArmMode, options: ArmOptions = {}): Promise<ServiceResult> {
    const snap = this.snapshot.value;

    if (snap.codeArmRequired && options.code !== this.activeCode) {
      this.pushActivity('warning', 'Arm Rejected', `Invalid code entered for ${this.modeLabel(mode)}`);
      return {
        ok: false,
        reason: 'invalid_code',
        message: snap.codeFormat === 'text' ? 'Incorrect password' : 'Incorrect PIN code',
      };
    }

    const blockingSensors = snap.sensors.filter(
      (s) => s.modes.includes(mode) && (s.isOpen || s.unavailable) && !s.bypassed,
    );

    if (blockingSensors.length > 0 && !options.forceBypass) {
      return {
        ok: false,
        reason: 'open_sensors',
        message: `${blockingSensors.length} zone${blockingSensors.length > 1 ? 's' : ''} open`,
        openSensors: blockingSensors,
      };
    }

    if (blockingSensors.length > 0 && options.forceBypass) {
      for (const s of blockingSensors) {
        s.bypassed = true;
      }
      this.pushActivity(
        'bypass',
        'Zones Bypassed',
        `Bypassed: ${blockingSensors.map((s) => s.name).join(', ')}`,
      );
    }

    this.clearCountdown();
    snap.triggeredBy = null;
    snap.targetMode = mode;

    const useDelay = !options.skipDelay && mode === 'away' && this.exitDelaySeconds > 0;
    if (!useDelay) {
      snap.state = this.modeToArmedState(mode);
      this.pushActivity('arm', `Armed ${this.modeLabel(mode)}`, 'Armed immediately');
      return { ok: true };
    }

    snap.state = 'arming';
    snap.delayTotalSeconds = this.exitDelaySeconds;
    snap.delaySecondsRemaining = this.exitDelaySeconds;
    this.pushActivity(
      'arm',
      `Arming ${this.modeLabel(mode)}`,
      `Exit delay started (${this.exitDelaySeconds}s)`,
    );

    this.countdownTimer = window.setInterval(() => {
      if (snap.delaySecondsRemaining > 1) {
        snap.delaySecondsRemaining -= 1;
      } else {
        this.clearCountdown();
        snap.state = this.modeToArmedState(mode);
        this.pushActivity('arm', `Armed ${this.modeLabel(mode)}`, 'Exit delay complete');
      }
    }, 1000);

    return { ok: true };
  }

  public async disarm(code?: string): Promise<ServiceResult> {
    const snap = this.snapshot.value;

    if (snap.codeDisarmRequired && code !== this.activeCode) {
      this.pushActivity('warning', 'Disarm Failed', 'Incorrect code entered');
      return {
        ok: false,
        reason: 'invalid_code',
        message: snap.codeFormat === 'text' ? 'Incorrect password' : 'Incorrect PIN code',
      };
    }

    this.clearCountdown();
    const prevState = snap.state;
    snap.state = 'disarmed';
    snap.targetMode = null;
    snap.triggeredBy = null;
    for (const s of snap.sensors) {
      s.bypassed = false;
    }

    this.pushActivity(
      'disarm',
      'System Disarmed',
      prevState === 'triggered' ? 'Alarm cleared by user PIN' : 'Disarmed from panel',
    );
    return { ok: true };
  }

  public async triggerPanic(): Promise<void> {
    this.clearCountdown();
    const snap = this.snapshot.value;
    snap.state = 'triggered';
    snap.triggeredBy = 'Manual Panic Button';
    this.pushActivity('trigger', 'PANIC TRIGGERED', 'Activated from front door control panel');
  }

  public async toggleChime(): Promise<void> {
    const snap = this.snapshot.value;
    snap.chimeEnabled = !snap.chimeEnabled;
    this.pushActivity(
      'system',
      snap.chimeEnabled ? 'Door Chime Enabled' : 'Door Chime Muted',
      'Updated from panel header',
    );
  }

  public async toggleBypass(entityId: string): Promise<void> {
    const sensor = this.snapshot.value.sensors.find((s) => s.entityId === entityId);
    if (!sensor) return;
    sensor.bypassed = !sensor.bypassed;
    this.pushActivity(
      'bypass',
      sensor.bypassed ? `Bypassed ${sensor.name}` : `Restored ${sensor.name}`,
      sensor.bypassed ? 'Excluded from next arming cycle' : 'Zone active again',
    );
  }

  public async toggleSmartDevice(entityId: string): Promise<void> {
    const dev = this.snapshot.value.smartDevices.find((d) => d.entityId === entityId);
    if (!dev) return;
    dev.isActive = !dev.isActive;
    if (dev.kind === 'lock') {
      dev.subtitle = dev.isActive ? 'Locked' : 'Unlocked';
    } else if (dev.kind === 'cover') {
      dev.subtitle = dev.isActive ? 'Open' : 'Closed';
    } else {
      dev.subtitle = dev.isActive ? 'On · 100%' : 'Off';
    }
  }

  // Simulator helpers for browser testing
  public setSensorOpen(entityId: string, isOpen: boolean): void {
    const snap = this.snapshot.value;
    const sensor = snap.sensors.find((s) => s.entityId === entityId);
    if (!sensor || sensor.isOpen === isOpen) return;

    sensor.isOpen = isOpen;
    sensor.lastChanged = new Date().toISOString();

    if (!isOpen) return;

    // Check if this sensor trips an armed alarm
    const activeMode = snap.targetMode;
    const isArmed =
      snap.state === 'armed_away' ||
      snap.state === 'armed_home' ||
      snap.state === 'armed_night' ||
      snap.state === 'armed_vacation' ||
      snap.state === 'armed_custom_bypass';

    if (isArmed && activeMode && sensor.modes.includes(activeMode) && !sensor.bypassed) {
      if (sensor.deviceClass === 'door' && this.entryDelaySeconds > 0) {
        this.clearCountdown();
        snap.state = 'pending';
        snap.triggeredBy = sensor.name;
        snap.delayTotalSeconds = this.entryDelaySeconds;
        snap.delaySecondsRemaining = this.entryDelaySeconds;
        this.pushActivity(
          'warning',
          `Entry Delay (${sensor.name})`,
          `Disarm within ${this.entryDelaySeconds}s`,
        );

        this.countdownTimer = window.setInterval(() => {
          if (snap.delaySecondsRemaining > 1) {
            snap.delaySecondsRemaining -= 1;
          } else {
            this.clearCountdown();
            snap.state = 'triggered';
            this.pushActivity(
              'trigger',
              'ALARM TRIGGERED',
              `Entry delay expired (${sensor.name})`,
            );
          }
        }, 1000);
      } else {
        this.clearCountdown();
        snap.state = 'triggered';
        snap.triggeredBy = sensor.name;
        this.pushActivity('trigger', 'ALARM TRIGGERED', `Instant trip: ${sensor.name}`);
      }
    }
  }

  public setSensorBattery(entityId: string, level: number | null): void {
    const sensor = this.snapshot.value.sensors.find((s) => s.entityId === entityId);
    if (!sensor) return;
    sensor.batteryLevel = level;
    if (level !== null && level < 20) {
      this.pushActivity(
        'warning',
        level < 10 ? 'Very Low Battery Detected' : 'Low Battery Detected',
        `${sensor.name} reported ${level}%`,
      );
    }
  }

  public setSensorTamper(entityId: string, tamper: boolean): void {
    const sensor = this.snapshot.value.sensors.find((s) => s.entityId === entityId);
    if (!sensor) return;
    sensor.tamper = tamper;
    if (tamper) {
      this.pushActivity('warning', 'Tamper Detected', `${sensor.name} tamper switch tripped`);
    }
  }

  public setCodeArmRequired(required: boolean): void {
    this.snapshot.value.codeArmRequired = required;
  }

  public setCodeFormat(format: 'number' | 'text' | null): void {
    this.snapshot.value.codeFormat = format;
    this.snapshot.value.codeDisarmRequired = format !== null;
    if (format === null) {
      this.snapshot.value.codeArmRequired = false;
    }
  }

  public setShowPanicButton(show: boolean): void {
    this.snapshot.value.showPanicButton = show;
  }

  public setEnabledModes(modes: ArmMode[]): void {
    this.snapshot.value.enabledModes = modes;
  }

  public setSensorUnavailable(entityId: string, unavailable: boolean): void {
    const sensor = this.snapshot.value.sensors.find((s) => s.entityId === entityId);
    if (!sensor) return;
    sensor.unavailable = unavailable;
    if (unavailable) {
      this.pushActivity('warning', 'Sensor Offline', `${sensor.name} is unavailable`);
    }
  }

  public setPinCode(pin: string): void {
    if (/^\d{4,8}$/.test(pin)) {
      this.pinCode = pin;
    }
  }

  public dispose(): void {
    this.clearCountdown();
  }
}
