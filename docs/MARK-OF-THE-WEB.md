# Mark-of-the-Web during extraction

On Windows, `zg -extract` (alias `-x`) propagates the source archive's
Internet or Restricted zone (`ZoneId=3` or `4`) to extracted files by default.
`HostUrl` and `ReferrerUrl` are retained. The source stream is read once per
extraction; an unreadable stream is an error, not an absent tag.

Use the extraction options `M0` and `M1` to disable or enable inheritance:

```text
zg -extract sample.zip output O0 M0
zg -extract sample.zip output O0 M1
```

`M1` is the default for every invocation. `M0` applies only to the current
operation and prints a warning even with `--silent`. It does not strip an
existing staged file's zone or modify skipped destination files. It does not
disable the independent ZIP bomb checks. No persistent preference is added.

The common extraction commit and the separate SQX commit use
`zgx/MarkOfWeb.cs`. Each file is copied to a unique sibling temporary file,
marked, given its extracted metadata, and then renamed to its final path.
Failures before publication preserve an existing destination and clean the
temporary. Only the read-only attribute is temporarily removed when needed
for marking or cleanup. Restricted is retained when archive and staging zones
differ. The native SQX `fSetZoneID` field is not relied on for final publication.

Publication is per file: an error on a later file does not roll back files
already published successfully. A filesystem that rejects ADS writes causes
an extraction error for a marked file; there is no silent fallback to publishing
it without its tag. Users can explicitly choose `M0` for that extraction.
Non-Windows platforms skip ADS reads and writes.

## Validation on Windows, 10 December 2026

```powershell
dotnet build zgx/zg.csproj --verbosity quiet
dotnet run --project Tests/MarkOfWeb/MarkOfWeb.Tests.csproj --verbosity quiet
python zgx/tests/motw_smoke.py
python zgx/tests/archive_format_regression.py
python zgx/tests/archive_test_smoke.py
$env:ZG_MANUAL_APP = (Resolve-Path zgx/bin/Debug/net10.0/zg.dll).Path
python zgx/tests/embedded_manuals_smoke.py
```

- Full build, including the portable SFX template preparation target: 0 errors,
  119 warnings in existing code and dependencies.
- Helper regression checks: 34 passed, including absent and duplicate zones,
  URL preservation, read-only/hidden attributes, timestamps, locked source ADS,
  locked destination ADS, failed rename, cancellation, cleanup, and preserving
  an existing destination's data and zone on failure.
- Integration checks: 127 successful assertions on command exit codes across
  13 formats, plus content/tag assertions: ZIP, TAR, TAR.GZ, TAR.BZ2, TAR.XZ,
  GZ, BZ2, XZ, DEB, 7z, CAB, SQX and WIM. Tests use harmless text only and cover
  default inheritance, zones 3/4, M0/M1, overwrite/skip, nested ZIPs, option
  lists, the `-x` alias, invalid options and an unreadable archive ADS.
- Existing archive-format, integrity and embedded-manual suites passed;
  resource XML and `git diff --check` passed.
- The new helper and integration suites are included in the build workflow.

Non-Windows runtime checks have not been executed locally: WSL has no installed
distribution. The tests include non-Windows cases for CI. A real destination
volume without ADS support has not been tested; blocked ADS writes are tested
on the local Windows filesystem. Hosted CI and published distributions have
not been tested for this change. This note does not identify a fixed release,
assign a CVE, or close issue #4.
