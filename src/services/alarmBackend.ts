import type { Ref } from 'vue';
import type { AlarmoSnapshot, ArmMode, ArmOptions, ServiceResult } from '../types/alarmo';

export interface DuplicatePanelWarning {
  panelId: string;
  existingIp: string;
  clientIp?: string;
}

export interface AlarmBackend {
  snapshot: Ref<AlarmoSnapshot>;
  duplicatePanelWarning?: Ref<DuplicatePanelWarning | null>;
  wakeSignal?: Ref<number>;
  arm(mode: ArmMode, options?: ArmOptions): Promise<ServiceResult>;
  disarm(code?: string): Promise<ServiceResult>;
  triggerPanic(): Promise<void>;
  toggleChime(): Promise<void>;
  toggleBypass(entityId: string): Promise<void>;
  toggleSmartDevice(entityId: string): Promise<void>;
  setDialogState?(dialog: 'bypass_prompt' | 'none'): Promise<void>;
  dispose(): void;
}
