# C-RENDER-001: FAILED (script bug), superseded by C-RENDER-001-r2

`render_memo.py` passed LibreOffice `-env:UserInstallation=file://submission/...`, a relative path that is
not a valid file URL; `soffice` hung and the run was stopped after about 5 minutes (processes killed by the
lead). The four WeasyPrint PDFs in `render/` completed before the hang and are kept, but `report.json` was
never written. Fix: resolve the profile directory to an absolute path. Kept per the evidence rules (IDs are
never reused; failed runs are recorded).
No `run.json` was written: the harness writes it when the command exits, and it was killed.
