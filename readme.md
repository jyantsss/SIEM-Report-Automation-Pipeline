# Logpoint Monthly Report Automation

Automates running Logpoint search queries for monthly client reports and
saves the results as table images, a line chart, and Excel files - ready
to drop into your Word report template.

This README covers running the packaged `main.exe`. No Python installation
is required on the machine running the `.exe`.

---

## 1. Folder structure required

`main.exe` needs these files/folders next to it to work:

```
Logpoint_Report_Automation/
├── main.exe              <- the packaged program (from dist/)
├── config/
│   └── acme_client.yaml  <- one YAML file per client
├── .env                  <- secret keys (see section 3)
└── output/                <- created automatically, don't touch
    logs/                  <- created automatically, don't touch
```

If you only have `main.exe` from the `dist/` folder, copy it up to the
project root (or copy `config/` and `.env` down into `dist/`) so they sit
side by side.

---

## 2. Running a report

Open PowerShell, navigate to the project root, then run:

```powershell
main.exe --config config\acme_client.yaml
```

Replace `acme_client.yaml` with whichever client's config file you want
to run. Each client should have their own config file in `config/`.

**Important:** run this command from the project root folder (where
`main.exe` and `config/` both live), not from inside `dist/`. If you get
a `FileNotFoundError` about the config file, check your current folder
with `pwd` and make sure it matches, or use the full absolute path to the
config file instead.

---

## 3. Setting up client credentials (`.env` file)

Secret keys are never stored in the YAML config directly - they're kept
in a separate `.env` file that stays local to your machine only.

1. Create a file named exactly `.env` in the project root (same folder
   as `main.exe`).
2. Add one line per client, matching the `secret_key_env` name used in
   that client's YAML config:

   ```
   ACME_CORP_SECRET_KEY=paste_the_real_secret_key_here
   ```

3. Never share, email, or commit this `.env` file anywhere. It should
   stay only on the machine running the reports.

---

## 4. Setting up a new client config

Copy an existing file in `config/` (e.g. `acme_client.yaml`), rename it
for the new client, and update:

- `client_name` - used for output folder naming
- `logpoint.host` - the client's Logpoint URL
- `logpoint.username` - API username
- `logpoint.secret_key_env` - name of the env var holding their key (add
  the matching line to `.env`)
- `logpoint.repos` - default repo list for this client
- `logpoint.verify_ssl` - `true` for a properly certificated instance,
  `false` only for internal/self-signed instances
- `report_items` - the list of queries to run for this client's report

See the comments inside any existing config file for the full pattern,
including per-query `repos`, `fields`, `viz` type (`table`, `line_chart`,
or `excel`), and optional overrides.

---

## 5. Time range behavior

By default, the script automatically uses the **full previous calendar
month** (e.g. running any day in August pulls July 1-31 data) - no need
to update dates each month.

If a client's Logpoint uses a non-midnight day boundary (e.g. a 12-hour
shift cutoff), set this under `defaults:` in that client's YAML:

```yaml
defaults:
  start_time: "06:00:00"
  end_time: "05:59:59"
```

Dates are still calculated automatically - only the time-of-day portion
changes. Leave these out entirely to use the standard `00:00:00` to
`23:59:59` boundary.

To override the whole time range for a one-off test run instead of the
automatic previous-month calculation, set `time_range:` directly under
`defaults:` (e.g. `time_range: "Last 7 days"`) - this takes priority over
the automatic calculation.

---

## 6. Output

Each run creates/updates:

```
output/<client_name>/<yyyy-mm>/
├── raw/       <- raw JSON response per query (for audit / re-render)
├── images/    <- PNG table images and line charts
└── excel/     <- .xlsx files, for queries with viz: "excel"

logs/<client_name>_<yyyy-mm>.log   <- full run log
```

`<yyyy-mm>` is the month the report actually covers (previous month), not
the date you ran the script.

---

## 7. Troubleshooting

**`FileNotFoundError` for the config file**
Check you're running the command from the project root, and that the
filename/path after `--config` is correct (`dir config` to list what's
actually there).

**`[Errno 13] Permission denied` on an Excel file**
The `.xlsx` file is open in Excel (or another program) already. Close it
and re-run.

**A query fails but others succeed**
Check the log file in `logs/` for the specific error under that query's
tag. The run continues through all other queries regardless - one
failure doesn't stop the rest.

**Empty table/chart image, "Empty DataFrame" warning in the log**
The query genuinely returned no matching results for that time range/
repo combination - not a script error. Verify the query and time range
directly in the Logpoint UI if the result is unexpected.

**SSL/certificate errors**
Check `verify_ssl` in that client's YAML. Set to `false` only for known
internal/self-signed instances (already the default in the sample
configs); set to `true` once a client's instance has a trusted
certificate.

---

## 8. Rebuilding `main.exe` (for whoever maintains this script)

If the Python source code changes, `main.exe` must be rebuilt for those
changes to take effect - editing a YAML config never requires a rebuild,
only changes to files inside `src/` or `main.py` do.

```powershell
pip install pyinstaller
pyinstaller --onefile --name main main.py
```

The new `main.exe` will be in the `dist/` folder - copy it to replace
the old one.

Made out of curiosity by Jayanti Thakur