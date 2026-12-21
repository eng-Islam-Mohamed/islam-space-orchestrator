# Direct write exercise

`invoice.py` has a missing colon. Copy this folder first, so the example in the repository stays untouched:

```powershell
Copy-Item -Recurse examples\disk-edit $env:TEMP\disk-edit
islam space orchestrator workspace link "$env:TEMP\disk-edit"
islam space orchestrator run --project PROJECT_ID
islam space orchestrator workspace preview RUN_ID
islam space orchestrator workspace apply RUN_ID --preview PREVIEW_ID
Get-Content $env:TEMP\disk-edit\invoice.py
islam space orchestrator workspace rollback TRANSACTION_ID --dry-run
islam space orchestrator workspace rollback TRANSACTION_ID --preview ROLLBACK_PREVIEW_ID
Get-FileHash $env:TEMP\disk-edit\invoice.py
```

Type `Write 1 file to disk-edit` at the apply prompt and `Restore 1 file in disk-edit` at the rollback prompt. After the rollback, the hash matches the original file again.

The automated end-to-end version is `tests/test_disk_interfaces.py::test_cli_link_preview_cancel_apply_and_rollback`. It runs the same commands on a temporary folder and compares file hashes directly.
