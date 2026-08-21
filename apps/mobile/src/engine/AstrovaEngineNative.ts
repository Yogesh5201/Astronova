/**
 * Thin, safe accessor for the `AstrovaEngine` local native module (Kotlin +
 * Chaquopy). Kept isolated so the rest of the app never imports the native
 * module directly and never crashes when it is absent.
 *
 * The module is OPTIONAL on purpose: it only exists in a custom native build
 * (an EAS "preview"/"development" APK that ran prebuild with the Chaquopy
 * config plugin). In Expo Go — or any build without it — `getNativeEngine()`
 * returns null and the app falls back to the HTTP calculator, so development
 * on a simulator/Expo Go keeps working unchanged.
 *
 * Native surface (see AstrovaEngineModule.kt):
 *   isEngineAvailable(): boolean            // sync; is the Python runtime present in-process?
 *   probe(): Promise<string>                // JSON wrapper: engine + data self-check
 *   calculateReport(birthJson, optionsJson): Promise<string>  // JSON report wrapper
 *
 * Both async calls return the JSON STRING wrapper produced by
 * astrova_mobile_bridge.py:
 *   {"ok":true,"report":{...}} | {"ok":false,"error":{"code","message"}}
 */
import { requireOptionalNativeModule } from 'expo';

export interface AstrovaEngineNativeModule {
  /**
   * Synchronous, cheap: true only when the embedded Python runtime (Chaquopy)
   * is actually linked into this process. Does NOT prove Swiss Ephemeris loads
   * or that data is present — that's what `probe()` confirms. Used to decide
   * whether to select the offline engine at all (else fall back to HTTP).
   */
  isEngineAvailable(): boolean;
  /** Run the on-device engine. Resolves with the bridge's JSON wrapper string. */
  calculateReport(birthJson: string, optionsJson: string): Promise<string>;
  /** Cheap engine self-check (imports Swiss Ephemeris + checks data dir). */
  probe(): Promise<string>;
}

// `undefined` = not looked up yet; `null` = looked up, not present.
let cached: AstrovaEngineNativeModule | null | undefined;

/** The native engine module, or null if this build doesn't include it. */
export function getNativeEngine(): AstrovaEngineNativeModule | null {
  if (cached === undefined) {
    cached =
      requireOptionalNativeModule<AstrovaEngineNativeModule>('AstrovaEngine') ??
      null;
  }
  return cached;
}

/**
 * True when the fully-offline on-device engine can be used in this build.
 *
 * Requires BOTH that the native module is registered AND that the Python
 * runtime is actually present in-process. This is deliberately conservative:
 * if a build includes the module wrapper but not the Chaquopy runtime, we
 * report unavailable so ApiProvider falls back to the HTTP calculator instead
 * of routing every calculation into an engine that can only fail.
 */
export function isOnDeviceEngineAvailable(): boolean {
  const engine = getNativeEngine();
  if (!engine) return false;
  try {
    return engine.isEngineAvailable();
  } catch {
    // A throwing sync accessor means the runtime isn't usable — treat as absent.
    return false;
  }
}
