/**
 * Local Expo module entry for `AstrovaEngine`.
 *
 * The app does NOT import from here — it accesses the native module through
 * `src/engine/AstrovaEngineNative.ts` via `requireOptionalNativeModule`, so the
 * whole feature degrades gracefully when this module isn't in the build.
 *
 * This file exists only so the local module has a JS entry point and can be
 * imported directly if ever needed (e.g. debugging). It is Android-only.
 */
import { requireOptionalNativeModule } from 'expo';

export interface AstrovaEngineNativeModule {
  isEngineAvailable(): boolean;
  probe(): Promise<string>;
  calculateReport(birthJson: string, optionsJson: string): Promise<string>;
}

/** The native module, or null when not present (e.g. iOS, Expo Go). */
export default requireOptionalNativeModule<AstrovaEngineNativeModule>('AstrovaEngine') ?? null;
