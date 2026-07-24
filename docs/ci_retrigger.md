# CI retrigger markers

This file exists only to produce `push` events on `rebrand/umbra` when a run has
to be restarted. It is inert: no build step, patch script, or evidence gate
reads it.

| UTC | Reason | Workflow version |
| --- | --- | --- |
| 2026-07-24T17:30Z | Run `30109737515` (commit `5d536c2`) was cancelled manually at 22m27s, during the final tasks of `Build arm64-v8a release` (19m40s). The build step was aborted, so `steps.build.outputs.apk_name` was empty and `Umbra device test` was skipped by its own guard. The v9.5.2 liveness gate was never exercised. Restarting to obtain a complete run. | build.yml v9.5.2 (unchanged, as in `5d536c2`) |

## Notes for the next run

- Expected duration: roughly 25-30 minutes end to end. `Build arm64-v8a release`
  alone normally takes about 20 minutes (full Telegram release build with R8
  minification plus native code). This is normal - do not cancel it.
- ccache is warm from the cancelled run, so the native portion should be faster.
- The device test target must stay reachable for the whole run: Tecno Pova 5 at
  `192.168.0.60:5555`, Wi-Fi ON.
- Sanity check before starting:
  `adb -s 192.168.0.60:5555 shell getprop ro.product.model` must print
  `TECNO LH7n`.
