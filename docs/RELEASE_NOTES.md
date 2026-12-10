# ZipGenius X Console 10.0.3

## Italiano

- **Sicurezza su Windows:** `-extract` e il suo alias `-x` propagano per impostazione predefinita il Mark-of-the-Web dell'archivio ai file estratti, per le zone Internet (`3`) e Restricted (`4`), conservando `HostUrl` e `ReferrerUrl`. La correzione comprende i percorsi di pubblicazione comuni e SQX.
- I file vengono marcati su un temporaneo nella cartella di destinazione prima della pubblicazione del nome definitivo. Se la lettura o scrittura del tag fallisce, l'operazione segnala un errore; un errore prima della pubblicazione preserva la destinazione preesistente per quel file e rimuove il temporaneo.
- Le nuove opzioni di estrazione `M1` (predefinita) e `M0` consentono di attivare o disattivare la propagazione per la singola operazione. `M0` mostra un avviso anche con `--silent` e non rimuove i tag dai file di staging già marcati né modifica i file saltati.
- Le piattaforme non Windows continuano a estrarre senza operazioni ADS. Le guide italiana e inglese e i test di regressione sono stati aggiornati.

Esempio di disattivazione esplicita: `zg -extract archivio.zip destinazione M0`. I controlli ZIP contro gli archivi pericolosi restano attivi.

## English

- **Windows security:** `-extract` and its `-x` alias now propagate the archive's Mark-of-the-Web to extracted files by default for Internet (`3`) and Restricted (`4`) zones, retaining `HostUrl` and `ReferrerUrl`. The fix covers the common publication paths and SQX.
- Files receive their origin tag on a temporary file in the destination directory before the final filename is published. Tag read/write failures are reported as errors; a failure before publication preserves that file's existing destination and removes the temporary.
- New extraction options `M1` (default) and `M0` enable or disable inheritance for the current operation. `M0` displays a warning even with `--silent` and does not strip already marked staged files or modify skipped files.
- Non-Windows platforms continue extracting without ADS operations. Italian and English help and regression tests have been updated.

Explicit opt-out example: `zg -extract archive.zip destination M0`. ZIP bomb checks remain enabled.

Reported by [Enis Aksu](https://github.com/EnisAksu). Tracking: [issue #4](https://github.com/zipgenius/zgx_console/issues/4) and [GHSA-rwg2-ffq3-x3wx](https://github.com/EnisAksu/Argonis/security/advisories/GHSA-rwg2-ffq3-x3wx).
