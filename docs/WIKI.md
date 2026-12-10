# Maintaining the GitHub Wiki

User documentation is maintained in `docs/wiki/*.md` and published to the separate [GitHub Wiki repository](https://github.com/zipgenius/zgx_console/wiki). Keep the English and Italian guides consistent. `_Sidebar.md` supplies navigation; `Home.md` is the entry point.

Review commands against `zgx/man`, platform code and packaging scripts. Use version placeholders in installation examples so documentation does not direct users to obsolete builds. Verify examples in a disposable working directory without modifying the host PATH or installing packages just to test documentation.

After committing documentation changes to the main repository, publish the same Markdown files to an existing wiki checkout:

```powershell
git clone https://github.com/zipgenius/zgx_console.wiki.git .build/wiki
Copy-Item docs/wiki/*.md .build/wiki/
git -C .build/wiki add -- '*.md'
git -C .build/wiki commit -m "Update installation and usage documentation"
git -C .build/wiki push
```

For subsequent updates, use `git -C .build/wiki pull --ff-only` instead of cloning. Inspect differences before committing, especially if Wiki pages were edited on GitHub. This is a manual publishing workflow: changing `docs/wiki` alone does not update the live Wiki. No automatic Wiki synchronization is configured.

## HTML, complete Wiki guides, PDFs and console help

Maintain the Italian and English HTML in `zgx/help/it/index.html` and
`zgx/help/en/index.html`. Keep their version/date stamps aligned with
`zgx/zg.csproj`. After editing, regenerate the complete Wiki guides and PDFs:

```powershell
python tools/export_guides.py
```

The exporter requires Beautiful Soup, markdownify, and Playwright with Chromium
installed. `ZG_GUIDE_CHROMIUM` can select an existing Chromium executable. It
reads the release stamp from the HTML and checks its version against the project.
It writes `docs/wiki/Guida-completa.md`, `docs/wiki/Command-reference.md`, and both
PDFs under `output/pdf`. Render and visually inspect every PDF page before
committing. The practical Wiki pages are maintained separately.

Update the corresponding UTF-8 TXT pages in `zgx/man` and `zgx/man/it-IT`, then
rebuild and run `zgx/tests/embedded_manuals_smoke.py` with `ZG_MANUAL_APP` pointing
to the new build. Console help is embedded at compilation time.

Publish the updated PDFs to the Wiki as well as the Markdown pages:

```powershell
New-Item -ItemType Directory -Force .build/wiki/downloads
Copy-Item output/pdf/*.pdf .build/wiki/downloads/
git -C .build/wiki add -- '*.md' 'downloads/*.pdf'
```

## Documentation validation - 10 December 2026

Updated both HTML guides, both complete Wiki exports, both practical usage pages,
platform troubleshooting, and TXT extraction/general help for 10.0.3. They cover
default Mark-of-the-Web inheritance, M0/M1, ADS failures, skipped files and the
Windows-only scope. Both PDFs were regenerated and every page rendered for
visual review. The console build and embedded-help regression suite passed.
Existing local MotW regression results are documented in
[MARK-OF-THE-WEB.md](MARK-OF-THE-WEB.md).

## Documentation validation — 12 November 2026

Checked links between all seven Wiki Markdown files and balanced fenced code blocks. Ran 16 command examples against the existing Windows x64 self-contained `10.0.1.6` payload in a temporary directory: ZIP creation/addition, list, integrity test, extraction, filters, AES-256 creation/test, timestamped and updating backups, SHA-256/SHA-512, TAR.GZ conversion, SFX target listing and Windows terminal SFX creation. Verified nested extraction, temporary-file exclusions and SHA-256 against Python. The created SFX was not launched. No host PATH changes or package installations were performed.

An additional ZIP-to-7Z conversion failed with code 99 on a directory entry. The usage pages document that observed limitation and use the passing TAR.GZ example. Linux/macOS examples and installation commands were reviewed against source and packaging documentation, not executed during this documentation update. This validation does not replace platform/package test suites.
