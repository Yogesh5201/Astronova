# Prebuilt native wheels

Drop your Chaquopy-compatible **`pyswisseph`** Android wheel here, then commit
it. The offline build (`eas build --profile offline`) picks up every `*.whl` in
this folder and installs it via `pip --find-links`, so Chaquopy never tries to
compile the C extension from source (which it cannot do).

Expected filename shape (tags must match your app's Chaquopy runtime):

```
pyswisseph-2.10.3.2-cp312-cp312-android_21_arm64_v8a.whl
```

To produce it, see [`../pyswisseph-wheel/README.md`](../pyswisseph-wheel/README.md).

Notes:
- These `.whl` files are binary build inputs and **are** committed (they are not
  ignored by `.gitignore`/`.easignore`, so EAS uploads them).
- One wheel per ABI. If you add `x86_64` (emulator) to `ABI_FILTERS` in
  `plugins/withAstrovaChaquopy.js`, also drop the `x86_64` wheel here.
- If this folder has no wheel, the offline build will fail at the pip step with a
  reminder pointing back to the build guide.
