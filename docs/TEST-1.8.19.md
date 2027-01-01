# SubForge 1.8.19 test

Follow the [1.8.18 profile and export instructions](TEST-1.8.18.md). This build keeps the same settings and primary speech cache.

1. Close SubForge and extract this release into the existing installation directory beside your current launchers. Keep the environment, model files and caches.
2. Select the original movie, Ultimate Accuracy, Full movie, External SRT and Normal / resume. Enable Japanese SRT export for comparison. Turn off Japanese transcript only.
3. Check the local log for Targeted speech recovery and Speech consensus. A Large-v3 cache hit can shorten the run. Secondary and final speech checks still run after a primary cache hit.
4. Confirm both subtitle files open. A warning about incomplete final gap checks means earlier speech results were retained. Save the Speech and Local logs for investigation.

A Japanese SRT can also be selected directly to test translation alone. This bypasses speech recognition and cannot verify the fix.
