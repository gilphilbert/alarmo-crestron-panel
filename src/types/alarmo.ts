export type AlarmState =
  | 'disarmed'
  | 'arming'
  | 'armed_away'
  | 'armed_home'
  | 'armed_night'
  | 'armed_vacation'
  | 'armed_custom_bypass'
  | 'pending'
  | 'triggered';

export type ArmMode = 'away' | 'home' | 'night' | 'vacation' | 'custom';

export type NavTab = 'security' | 'zones' | 'smart_home' | 'activity';

export type PanelResolution = 'full' | 'tsw-760' | 'tsw-560';

export type PanelTheme = 'dark' | 'light';

export type SensorDeviceClass =
  | 'door'
  | 'window'
  | 'garage_door'
  | 'opening'
  | 'motion'
  | 'occupancy'
  | 'presence'
  | 'glass'
  | 'vibration'
  | 'smoke'
  | 'gas'
  | 'carbon_monoxide'
  | 'moisture'
  | 'tamper';

export interface ZoneSensor {
  entityId: string;
  name: string;
  area: string;
  alarmoArea?: string | null;
  deviceClass: SensorDeviceClass;
  isOpen: boolean;
  bypassed: boolean;
  modes: ArmMode[];
  batteryLevel: number | null;
  tamper: boolean;
  unavailable: boolean;
  lastChanged: string;
}

export interface SmartDevice {
  entityId: string;
  name: string;
  kind: 'light' | 'lock' | 'cover';
  isActive: boolean;
  subtitle: string;
}

export interface ActivityEntry {
  id: string;
  timestamp: string;
  type: 'arm' | 'disarm' | 'trigger' | 'warning' | 'bypass' | 'system';
  title: string;
  detail: string;
}

export type SoundDelayStyle = 'classic_beep' | 'soft_pulse' | 'double_chirp' | 'off';

export type SoundChimeStyle = 'two_tone' | 'soft_bell' | 'triple_chime' | 'off';

export interface PanelSoundConfig {
  delay: SoundDelayStyle;
  chime: SoundChimeStyle;
  chimeSensors: string[];
  tapClicks: boolean;
  armBlocked: boolean;
  armedDisarmed?: boolean;
  quietModes?: ArmMode[];
}

export interface PanelConfig {
  daydreamActive: boolean;
  daydreamTimeoutSec: number;
  entrySensors: string[];
  theme?: PanelTheme;
  wifiConnected?: boolean | null;
  frontendVersion?: string;
  serverTimeMs?: number;
  serverTzOffsetMin?: number;
  lightbarPattern?: string;
  lightbarBrightness?: number;
  sounds?: PanelSoundConfig;
}

export interface AlarmoSnapshot {
  state: AlarmState;
  targetMode: ArmMode | null;
  enabledModes: ArmMode[];
  delaySecondsRemaining: number;
  delayTotalSeconds: number;
  codeArmRequired: boolean;
  codeDisarmRequired: boolean;
  codeFormat?: 'number' | 'text' | null;
  chimeEnabled: boolean;
  showPanicButton: boolean;
  triggeredBy: string | null;
  sensors: ZoneSensor[];
  smartDevices: SmartDevice[];
  activity: ActivityEntry[];
  connected: boolean;
  panelConfig?: PanelConfig;
}

export interface ArmOptions {
  code?: string;
  skipDelay?: boolean;
  forceBypass?: boolean;
}

export interface ServiceResult {
  ok: boolean;
  reason?: 'invalid_code' | 'open_sensors' | 'invalid_state';
  message?: string;
  openSensors?: ZoneSensor[];
}
