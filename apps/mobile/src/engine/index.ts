/**
 * On-device engine layer barrel.
 *   import { OfflineEngineClient, isOnDeviceEngineAvailable } from '@/engine';
 *
 * This module is fully offline: it calculates via the embedded Python engine
 * (Chaquopy + Swiss Ephemeris). It exists only in a custom native build; the
 * app falls back to the HTTP calculator when the native module is absent.
 */
export {
  OfflineEngineClient,
  createOfflineEngineClient,
  ON_DEVICE_BASE_URL,
} from './OfflineEngineClient';
export {
  getNativeEngine,
  isOnDeviceEngineAvailable,
  type AstrovaEngineNativeModule,
} from './AstrovaEngineNative';
