package expo.modules.astrovaengine

import android.content.Context
import expo.modules.kotlin.exception.Exceptions
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition
import org.json.JSONObject
import java.io.File

/**
 * AstrovaEngine — the JS <-> Python boundary for fully-offline calculation.
 *
 * It runs the EXACT, unmodified deterministic engine (astrova_ephemeris) inside
 * the app via Chaquopy (embedded CPython) + Swiss Ephemeris (pyswisseph). It
 * performs NO astrology itself: it only
 *   1. makes sure the Swiss Ephemeris .se1 data is on a real filesystem path
 *      (extracted from the APK's assets to filesDir on first use), and
 *   2. calls astrova_mobile_bridge.py, returning the bridge's JSON wrapper
 *      string verbatim to JS.
 *
 * Swiss Ephemeris stays the single source of truth. The bridge hard-fails (and
 * we surface that failure honestly) rather than ever fabricating a result.
 *
 * ── Why reflection for Chaquopy? ─────────────────────────────────────────────
 * Chaquopy's Gradle plugin is applied to the APPLICATION module by the Expo
 * config plugin (withAstrovaChaquopy), which is what puts the CPython runtime
 * and the com.chaquo.python.* classes into the app process. This local Expo
 * module is a separate Gradle library, so it must NOT hard-depend on those
 * classes at compile time (that would couple it to a specific Chaquopy Maven
 * coordinate and break `expo prebuild` on any build that doesn't apply the
 * plugin). Reflection keeps this module compilable everywhere and simply
 * reports the engine as unavailable when the runtime isn't linked in — which
 * makes the JS layer fall back to the HTTP calculator. Once you've confirmed
 * Chaquopy in the feasibility spike you may switch these calls to direct
 * `import com.chaquo.python.*` for readability; the behavior is identical.
 *
 * ── Error handling invariant (READ THIS before editing) ──────────────────────
 * Every code path that can throw — resolving the React context, extracting the
 * .se1 assets, and the reflected Chaquopy call — MUST run inside `guarded { }`.
 * If anything throws OUTSIDE that guard (e.g. as an argument expression), it
 * escapes as a raw native promise rejection and the JS layer can only show a
 * useless generic "engine failed to run" with no cause. A previous version
 * extracted the ephemeris assets in the AsyncFunction argument list — i.e.
 * outside the guard — and `AssetManager.openFd()` throws on Android's
 * (default-compressed) assets, which surfaced as exactly that opaque failure.
 * Keep ALL fallible work inside guarded(), and never use openFd() on assets.
 */
class AstrovaEngineModule : Module() {

  override fun definition() = ModuleDefinition {
    Name("AstrovaEngine")

    // Cheap, synchronous: is the embedded Python runtime actually in-process?
    // Does not import Swiss Ephemeris or touch data — that is probe()'s job.
    Function("isEngineAvailable") {
      Chaquopy.isPresent()
    }

    // Engine + data self-check. Returns the bridge's JSON wrapper string.
    // ephemerisDir() runs INSIDE guarded so a data/asset problem becomes a
    // clean {"ok":false,...} wrapper, never a raw native throw.
    AsyncFunction("probe") {
      guarded {
        Chaquopy.call(context, "probe", ephemerisDir().absolutePath)
      }
    }

    // Compute one report on-device. `optionsJson` may be "" for engine defaults.
    // Returns the bridge's JSON wrapper string ({"ok":true,"report":{…}} | error).
    // NOTE: ephemerisDir() is evaluated INSIDE guarded (not as an argument to a
    // helper), so its extraction can never escape the error guard.
    AsyncFunction("calculateReport") { birthJson: String, optionsJson: String ->
      guarded {
        Chaquopy.call(
          context,
          "calculate_report_json",
          birthJson,
          ephemerisDir().absolutePath,
          optionsJson,
        )
      }
    }
  }

  // ── boundary plumbing ──────────────────────────────────────────────────────

  private val context: Context
    get() = appContext.reactContext ?: throw Exceptions.ReactContextLost()

  /**
   * Run `body` and ALWAYS return a JSON wrapper string — never throw across the
   * JS boundary. The Python bridge is already total (it returns a wrapper), so
   * this exists to catch failures on the KOTLIN side too: a missing runtime,
   * a lost React context, an asset-extraction IOException, or a reflection/JNI
   * error. Every one of those becomes {"ok":false,"error":{code,message}} with
   * a real, human-readable message, so the JS OfflineEngineClient can render a
   * meaningful reason instead of a generic failure.
   */
  private fun guarded(body: () -> String): String {
    if (!Chaquopy.isPresent()) {
      return errorWrapper(
        "engine_unavailable",
        "The embedded Python runtime is not present in this build.",
      )
    }
    return try {
      body()
    } catch (t: Throwable) {
      errorWrapper("engine_error", describeThrowable(t))
    }
  }

  /**
   * Ensure the Swiss Ephemeris .se1 files exist on disk and return their dir.
   *
   * They ship inside the APK under assets/astrova-ephe/ (placed there by the
   * config plugin) but Swiss Ephemeris needs a real C `fopen` path, so we copy
   * them to filesDir once.
   *
   * IMPORTANT: we stream via `assets.open()`, which works for BOTH compressed
   * and uncompressed assets. We must NEVER use `assets.openFd()` here: it throws
   * FileNotFoundException ("… it is probably compressed") on any asset AAPT
   * compressed, and Android compresses assets by default. (The config plugin
   * also marks .se1 as noCompress, but this code stays correct either way.)
   *
   * If no .se1 assets are bundled at all, we return the (empty) directory and
   * let the Python engine report `ephemeris_data_missing` with its precise code
   * — matching the server's error taxonomy — rather than inventing an error here.
   */
  private fun ephemerisDir(): File {
    val outDir = File(context.filesDir, EPHE_DIR_NAME)
    if (!outDir.exists()) outDir.mkdirs()

    val assets = context.assets
    val names = assets.list(EPHE_DIR_NAME)?.filter { it.endsWith(".se1") } ?: emptyList()

    for (name in names) {
      val target = File(outDir, name)
      // Already extracted on a previous launch — .se1 data is static, so a
      // present, non-empty file is trusted (cheap idempotency).
      if (target.exists() && target.length() > 0L) continue

      val assetPath = "$EPHE_DIR_NAME/$name"
      // Copy to a temp file then atomically rename, so a half-written file is
      // never mistaken for a complete extraction if we're interrupted.
      val tmp = File(outDir, "$name.download")
      assets.open(assetPath).use { input ->
        tmp.outputStream().use { output -> input.copyTo(output) }
      }
      if (!tmp.renameTo(target)) {
        tmp.copyTo(target, overwrite = true)
        tmp.delete()
      }
    }
    return outDir
  }

  private fun errorWrapper(code: String, message: String): String =
    JSONObject()
      .put("ok", false)
      .put("error", JSONObject().put("code", code).put("message", message))
      .toString()

  /**
   * Build a readable message from a throwable and its cause chain, e.g.
   * "PyException: ModuleNotFoundError: No module named 'swisseph'" or
   * "FileNotFoundException: astrova-ephe/sepl_18.se1". Walks up to a few causes
   * so the on-screen error names the real culprit instead of a wrapper type.
   */
  private fun describeThrowable(t: Throwable): String {
    val parts = ArrayList<String>()
    var cur: Throwable? = t
    var depth = 0
    while (cur != null && depth < 4) {
      val msg = cur.message?.takeIf { it.isNotBlank() }
      parts.add(if (msg != null) "${cur.javaClass.simpleName}: $msg" else cur.javaClass.simpleName)
      val next = cur.cause
      cur = if (next === cur) null else next
      depth++
    }
    return parts.joinToString(" ← ").ifBlank {
      "The on-device engine failed unexpectedly."
    }
  }

  companion object {
    private const val EPHE_DIR_NAME = "astrova-ephe"
  }
}

/**
 * Minimal reflection wrapper over Chaquopy so this module never compile-depends
 * on com.chaquo.python.*. All methods are no-throw-friendly at the call site.
 */
private object Chaquopy {
  private const val PYTHON = "com.chaquo.python.Python"
  private const val PY_OBJECT = "com.chaquo.python.PyObject"
  private const val PLATFORM = "com.chaquo.python.Platform"
  private const val ANDROID_PLATFORM = "com.chaquo.python.android.AndroidPlatform"

  /** True if the Chaquopy runtime classes are linked into this process. */
  fun isPresent(): Boolean = try {
    Class.forName(PYTHON)
    true
  } catch (t: Throwable) {
    false
  }

  /** Start CPython if it isn't already (safe to call repeatedly). */
  private fun ensureStarted(context: Context) {
    val pythonClass = Class.forName(PYTHON)
    val started = pythonClass.getMethod("isStarted").invoke(null) as Boolean
    if (!started) {
      val androidPlatform = Class.forName(ANDROID_PLATFORM)
        .getConstructor(Context::class.java)
        .newInstance(context.applicationContext)
      val platformInterface = Class.forName(PLATFORM)
      pythonClass.getMethod("start", platformInterface).invoke(null, androidPlatform)
    }
  }

  /**
   * Call `astrova_mobile_bridge.<function>(*args)` and return its str() result.
   * Assumes isPresent() is true; callers guard with it.
   */
  fun call(context: Context, function: String, vararg args: String): String {
    ensureStarted(context)
    val pythonClass = Class.forName(PYTHON)
    val py = pythonClass.getMethod("getInstance").invoke(null)
    val module = pythonClass
      .getMethod("getModule", String::class.java)
      .invoke(py, "astrova_mobile_bridge")

    val pyObjectClass = Class.forName(PY_OBJECT)
    // PyObject.callAttr(String name, Object... args)
    val callAttr = pyObjectClass.getMethod("callAttr", String::class.java, Array<Any>::class.java)
    val callArgs: Array<Any?> = Array(args.size) { args[it] } // becomes Object[]
    val result = callAttr.invoke(module, function, callArgs)
    return result?.toString() ?: ""
  }
}
