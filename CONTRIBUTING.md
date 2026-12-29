# Contributing to SubForge

Community fixes, translation improvements, documentation and noncommercial forks are welcome. Read the [license](LICENSE), [required notice](NOTICE) and [third-party notices](THIRD_PARTY_NOTICES.md) before contributing. By submitting original changes for inclusion, you agree to make those changes available under the project's PolyForm Noncommercial License 1.0.0. Submit only material you have permission to contribute.

## Report a problem

Follow the [reporting checklist](docs/INSTALL.md#reporting-a-problem). Include the version, processing profile, expected result, actual result and a minimal reproduction. Use the [sample captions](TESTS.txt) where possible. Remove personal paths, media names, private dialogue and credentials from public posts.

## Submit a change

1. Fork the repository and create a branch from the latest main branch. Keep unrelated changes separate.
2. Preserve local processing, original media and existing user settings. Explain any new downloads or network access. Include upstream terms for new dependencies.
3. Run the [verification checklist](TESTS.txt) for the affected workflow. For code changes, run the automated tests from the application directory after preparing the runtime.

   ```bat
   "%LOCALAPPDATA%\EvelK\Subtitles-v11\Scripts\python.exe" -m unittest discover -s tests -v
   ```

4. Update the [installation guide](docs/INSTALL.md) or [user guide](docs/USER-GUIDE.md) if setup or controls changed.
5. Open a pull request describing the change, tests performed and anything still untested. Keep personal media, logs, model caches and generated outputs out of the pull request.

## Release checklist

For future source ZIPs, include LICENSE, NOTICE, THIRD_PARTY_NOTICES.md and the complete vendor directory with its original licenses and notices. Run the packaging tests against a clean extraction. Check the release links and record the archive checksum. Keep downloaded runtimes and model weights separate unless their redistribution terms have been reviewed.
