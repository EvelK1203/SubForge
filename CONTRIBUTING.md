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

## Publishing a Windows release

1. Merge the versioned application, matching PDF, installation and user guides, tests and newest changelog entry into `main`. The first level-two changelog heading must start with the version number followed by a space.
2. Open [Publish Release](https://github.com/EvelK1203/SubForge/actions/workflows/publish-release.yml) and choose **Run workflow**. Select `main` and enter the version without a leading v, for example `1.8.23`.
3. Leave **Publish a preview** clear for a stable release. A preview uses a separate tag such as `v1.8.23-preview` and leaves the latest stable release unchanged. Use each tag only once.
4. Wait for both jobs to succeed. The build job checks version labels, builds the ZIP and tests its extracted contents. The publish job verifies SHA-256 checksums, then creates the release with the Windows ZIP, PDF and checksum file. Confirm the assets on [Releases](https://github.com/EvelK1203/SubForge/releases).
5. For a failed build, open the failed step and correct the underlying issue. If publishing stops, inspect existing tags and drafts before retrying. The workflow refuses to replace existing tags or releases.

The workflow uses GitHub's temporary token. Only the publishing job requests repository contents write access. No personal access token, model downloads or private media are required.
