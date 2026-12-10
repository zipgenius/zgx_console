# Releasing

## Automated builds

`.github/workflows/build-release.yml` runs on pushes to `main`, pull requests,
version tags (`v*`) and manual dispatch. It builds six portable packages for
Windows, Linux and macOS (x64 and ARM64), Windows x64 MSI/setup, and Linux x64
DEB/RPM packages. Smoke tests verify embedded manuals and archive-integrity
commands on native runners; the cross-built Windows ARM64 package is not executed.
Build artifacts are retained for 14 days.

The reusable `linux-extra.yml` workflow also builds Arch, Snap and Flatpak
packages on every run, using the same build number. It does not publish to stores.

## Versions and tags

The current product version is `10.0.3`. CI allocates a shared build revision as
`github.run_number * 10 + github.run_attempt`, producing `10.0.3.BUILD`.
The workflow accepts up to nine attempts per run and revisions up to 65534;
it fails explicitly if either limit is exceeded.

Release tags must be `v10.0.3` or `v10.0.3.BUILD`. In the four-field form,
`BUILD` must equal the revision allocated to that tag's workflow run.
An unsupported tag fails validation.

Pushing a supported tag creates a GitHub release after all package jobs succeed.
The release contains all distribution packages and `SHA256SUMS`. Manual runs with an existing release tag can also publish. Branch pushes,
pull requests and manual runs without a release tag create build artifacts only.
Only the release job has repository write permission; pull requests cannot publish.

## Third-party components

Before publishing a release, review [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md),
including the source obligations for the inherited 7-Zip binaries.

## Ubuntu build dependencies

Linux packaging jobs use `build/install-ubuntu-tools.sh` to install their tools.
For amd64 the helper tries HTTPS Ubuntu mirrors in order (MIT, kernel.org, then the Ubuntu
archive); arm64 uses Ubuntu Ports. Both use bounded timeouts and retries. Each mirror must provide all required
release indexes before package installation starts. APT verifies the normal Ubuntu
archive signatures. The helper uses temporary source/list files and leaves the
runner's existing APT sources unchanged. It is also used inside the Snap container.
`ZG_UBUNTU_MIRRORS` can override the mirror list with one HTTPS URL per line.

The Arch builder explicitly installs `libarchive-tools` for `bsdtar`. The minimal
Snap container mounts the runner's trusted CA bundle read-only and passes it to
APT through `ZG_APT_CA_BUNDLE` while installing `ca-certificates` and other tools.
HTTPS certificate validation remains enabled.

## Preparing 10.0.3

The 10.0.3 sources include the Windows Mark-of-the-Web extraction fix and the
M0/M1 extraction options. Release notes are in [RELEASE_NOTES.md](RELEASE_NOTES.md);
local validation and remaining platform checks are in
[MARK-OF-THE-WEB.md](MARK-OF-THE-WEB.md).

Push the preparation commit to `main` and wait for every package and regression
job in **Build packages and release** to succeed. A branch push only builds
artifacts; it does not publish a release. Do not tag an older commit or publish
packages from an unsuccessful run.

Once the preparation commit passes CI, create and push its release tag:

```powershell
git tag -a v10.0.3 <validated-commit-sha> -m "ZipGenius X Console 10.0.3"
git push origin v10.0.3
```

The tag starts a fresh build and publishes the release only after all package
jobs succeed. The exact four-field binary version comes from that tag run's CI
revision. Verify the release assets and `SHA256SUMS` after publication. This
preparation does not itself assign a CVE or close the security issue.
