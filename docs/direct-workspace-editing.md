# Direct workspace editing

Version 0.4.0 adds an opt-in way to write a reviewed, verified run back to the local folder it came from. Ordinary imports, runs, missions, reports, snapshot `apply` and snapshot `rollback` are unchanged and never write to disk.

## How it works

1. **Link** an existing local folder. This takes a fresh snapshot, records raw-byte hashes, the folder identity, BOM and line endings. It never writes.
2. **Run** an analysis or approve a mission on the linked project as usual.
3. **Preview**. The service checks the folder against its manifest, rebuilds the candidate from the run's approved diff, runs syntax checks, the quality gate and the isolated test suite on that exact candidate, and returns a short-lived preview. A check or suite that passed on the original files and fails on the candidate, a new high severity finding, or a grade that gets worse and ends under 80 blocks the write. High severity findings and failing checks that were already in the folder do not, and neither do a language without a check or a suite that could not run: the preview names them. Targets that are never written are left out of the plan and named, and the other files are still written. Nothing on disk changes.
4. **Write** after a second, separate confirmation that names the folder and file count. Every target is backed up first, each file is staged, flushed and replaced individually, every final hash is verified, and only then does the snapshot advance.
5. **Roll back** the latest write with its own preview and confirmation. Files the write created are removed only while unchanged, and folders only while empty.

## Commands

```powershell
islam space orchestrator workspace link "D:\My Shop"
islam space orchestrator workspace status PROJECT_ID
islam space orchestrator run --project PROJECT_ID --all --full
islam space orchestrator workspace preview RUN_ID
islam space orchestrator workspace apply RUN_ID --preview PREVIEW_ID
islam space orchestrator workspace history PROJECT_ID
islam space orchestrator workspace rollback TRANSACTION_ID --dry-run
islam space orchestrator workspace rollback TRANSACTION_ID --preview ROLLBACK_PREVIEW_ID
islam space orchestrator workspace refresh PROJECT_ID [--replace-snapshot]
islam space orchestrator workspace recover PROJECT_ID [--resolve]
islam space orchestrator workspace unlink PROJECT_ID
islam space orchestrator workspace pair
islam space orchestrator workspace deps PROJECT_ID [--build]
islam space orchestrator create "add an invoice function with tests" --folder "D:\My Shop" --model
```

`link`, `apply`, `rollback --preview`, `unlink`, `pair`, `deps --build` and `create` refuse to run without an interactive terminal. There is no `--yes`. Writes require typing the exact phrase shown, for example `Write 2 files to My Shop`; pressing Enter cancels.

`preview`, `status` and `history` accept `--json`.

| Exit code | Meaning |
|---|---|
| 0 | Success |
| 3 | Invalid input or unknown item |
| 4 | Conflict: something changed, a preview expired or was already used |
| 5 | Verification failed or the write is blocked |
| 6 | Approval denied, cancelled or not interactive |
| 7 | Recovery required |

### `create`

`create` links the folder if needed, then asks three separate questions: send one paid planning request, approve the plan, and type the disk confirmation. It uses hosted AI, so it needs `--model`, a signed-in token and budget. Without Docker the new tests cannot run. The command says that nothing proves the result, and the final decision stays with the person. The folder needs at least one supported source file.

### Packages for tests (`deps`)

When `requirements.txt` lists packages, the default `python:3.12-slim` test image lacks them and the tests fail. `workspace deps PROJECT_ID` shows the exact list. `--build` asks for approval, then builds a Docker image named after a hash of that list. Packages are installed only in the image, never on the computer, and the network is used only during that build. Tests for the same list then run in that image with `--network none`. Accepted lines are package names with optional extras and version pins. URLs, paths, `-r`, `-e` and index options are refused. `ISLAM_PYTHON_TEST_IMAGE` still overrides everything.

## Terminal and web

- **Terminal**: press `8` (Save to folder). Check and link a folder, press **Preview changes**, then press the button labelled with the exact confirmation, for example `Write 1 file to shop`. Cancel has focus by default. The folder field stays available, so you can link another folder at any time. Linking a folder that is already linked selects its project.
- **Web**: after a run, the card at the top of Overview offers **Save to my folder**, and after saving **Undo this save**. Overview → Proposed changes has the same actions in the *Your folder* group, with **Open another folder**, **Read the folder again**, **Recover** and **Past saves**. **Keep in workspace** changes only the stored copy. Disabled buttons show why.
- **Open project → Folder → open it with saving** in the web dashboard asks for a paired session, then the local engine reads the typed path on this computer: **Check folder** shows what will be read, and **Open** creates the project and switches to it. Uploads, ZIPs and Git URLs are always opened as copies.
- Disk routes live under `/api/workspace/`. They need a pairing code from `workspace pair` (also printed by `--web`), exchanged for a 15-minute in-memory session sent in the `X-Disk-Session` header. They also require the dashboard `Origin` and JSON bodies, and they are disabled in the container dashboard. A hosted-AI token grants no disk permission. Five wrong codes lock pairing for five minutes.

## What is protected

- Only explicitly linked, existing local folders. Drive roots, the home folder or anything containing it, system folders, network shares, junctions, symbolic links, aliased paths and the application's own state folder are refused.
- Only source and test files in a [supported language](../website/src/content/docs/reference/languages.md), including CSS and HTML, can be created or modified. Hidden folders, `.github`, `.vscode`, `node_modules`, migrations, `setup.py`, `conftest.py`, `manage.py`, configuration and documentation are never written. Deletions, renames and binary edits are not supported.
- Every path component is rechecked without following links right before each write. Hard-linked targets, case-only collisions, non-NFC names, device names and alternate data streams are refused.
- New files are created with no-clobber semantics. A file that appeared after the preview is never overwritten.
- A preview is bound to the profile, link, folder manifest, project revision, run, active project rules and exact candidate bytes. It expires after 10 minutes and can be used once. Repeating a submission returns the original transaction.
- Disk operations are serialized per drive with a cross-process lock shared by all profiles.
- UTF-8 BOM, CRLF or LF, and executable bits are preserved. Files with mixed line endings keep each ending. Text in an older encoding is read and written in that encoding, and a change that this encoding cannot hold is refused.

The lock cannot stop other programs. Save or close affected files in your editor first: unsaved editor buffers are invisible to these checks.

## Storage, retention and recovery

State lives in the current profile's directory (`%LOCALAPPDATA%\IslamSpaceOrchestrator` or `ISLAM_ORCHESTRATOR_HOME`), never inside the linked folder:

- New SQLite tables: `ws_meta`, `ws_bindings`, `ws_previews`, `ws_transactions`, `ws_pairing`. The migration is additive and idempotent, and existing tables and records are not rewritten.
- Restore points: `workspace-backups\TRANSACTION_ID\N.bak`, created with user-only permissions on POSIX. On Windows they inherit the profile folder's access rules.
- Restore points are kept indefinitely. To reclaim space, delete folders for transactions whose status is `committed` or `restored` after you no longer need them. Never delete a restore point while `workspace status` reports *Recovery required*.

Transaction states: `prepared → writing → verifying → committed`. Any failure after the first change runs `restoring`, which ends in `restored`, or in `recovery_required` when a file holds content that neither the old nor the new version explains. `recover` undoes interrupted transactions in reverse order. Content written by other programs is kept and listed. After you review it, `recover --resolve` marks the transaction resolved; then run `refresh`.

## Turning it off, unlinking and downgrading

- Set `ISLAM_DISABLE_DISK_WRITES=1` to refuse new links, previews and writes. Status, history and recovery keep working, and no data is removed.
- `workspace unlink` stops disk actions for a project. Files, snapshots and restore points are kept.
- Before downgrading to a version without this feature: finish or recover pending transactions, set `ISLAM_DISABLE_DISK_WRITES=1`, and keep the profile's `workspace-backups` folder. Older versions ignore the new tables and cannot read the disk journal.

## Verification status

This section records the checks of version 0.4.0, which introduced the feature. Verified on Windows 11 with Python 3.12 and 3.13: 113 automated tests (78 existing and 35 new). Hosted AI and the Docker runner are mocked in the automated tests.

An end-to-end run on a real project (a Python and Next.js monorepo with tests in `*/tests/`) used a live hosted mission (6 requests, USD 0.0035) and Docker Desktop 4.103 with the WSL2 engine:

- `deps --build` built an image from two `requirements.txt` files plus pytest and Chromium.
- The baseline suite exposed a missing `markdown` requirement in that project. After that one-line fix, 10 of 10 tests passed in the sandbox.
- The mission created a SymPy step checker and its tests. The candidate passed 15 of 15 tests in isolation.
- The web dashboard previewed and wrote both files. Hashes showed 588 of 588 existing files unchanged, and the full suite passed again from the written folder.

Not verified: Linux and macOS filesystem behaviour.

Projects keep their own layout: new tests may live in any `tests` folder, `pytest.ini`, `setup.cfg` and `tox.ini` are included in snapshots, and OAuth token, client-secret and service-account JSON files are excluded from every import.
