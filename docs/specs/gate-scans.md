# Kapitan generator marketplace: Gate, Static checks, dependencies and rescans

Status: Approved
Code: `scan/`, `gate/fetch-charts`, `.github/workflows/scheduled.yml`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: the scanners that read a generator tree without running it, its binaries
and charts, and the daily rescan of published versions.

Rules from other files that apply:
- [gate-sandbox.md](gate-sandbox.md) SEC-14 (exceptions from a finding)
- [gate-integrity.md](gate-integrity.md) GI-7 (a tool error fails the gate)

## Static checks

The gate fetches the source at `source.sha` without executing it. A finding
fails the gate, apart from exceptions under SEC-14. Findings marked for
review go into the review comment and do not fail the gate.

- SEC-1: The gate MUST fail on any gitleaks finding in the generator tree.

  `policy/gitleaks.toml` lets one kind of line pass: a pod template
  annotation `checksum/<name>:` with 64 hex digits, the SHA-256 a chart
  computes of a rendered Secret or ConfigMap. Recipes render the chart's
  annotations as they are, and gitleaks' `generic-api-key` reads such a
  line as a key: authentik, n8n, netbox and semaphore failed on it. The
  regex matches the whole line, so the same digits under any other key, or
  quoted, are still a finding.

  - Test: workflow job `gate-selftest` (`pass-recipe` holds such a line, `fail-recipe-hex-key` the same digits as `api_key`)
  - Since: #4; `checksum/` annotations: #505

- SEC-2: The gate MUST fail on any GuardDog `threat-*` finding from a local
  scan of the generator tree, and MUST list `capability-*` findings for
  review.

  `capability-process-spawn` matches every generator that wraps a declared
  binary, and `capability-filesystem-read` every generator that reads a
  template.

  - Test: workflow job `gate-selftest`
  - Since: #4

- SEC-3: The gate MUST fail when a Python file in the generator tree does not
  parse, imports a module or name `policy/imports.txt` does not allow, or
  matches a rule in `policy/semgrep/blocking/`, and when a non-Python file
  contains `__globals__`, `__builtins__`, `__subclasses__`, `__mro__`,
  `__base__` or `__class__`. Matches of `policy/semgrep/review/` are listed
  for review.

  The import allowlist is checked on the syntax tree, because a semgrep
  pattern cannot express "nothing else". It holds a stdlib subset, `yaml`
  with its safe functions, `jinja2.sandbox`'s sandboxed environments,
  `omegaconf`, `box` and `jsonschema`, and from `kapitan.inputs.kadet` only
  `BaseObj`, `BaseModel`, `Dict`, `CompileError`, `inventory`,
  `inventory_global`, `current_target`, `search_paths`, `topics` and
  `load_from_search_paths`. That module also exposes `cached` (the ref
  revealer), `os`, `sys` and `module_from_spec`. `subprocess` is allowed
  only when the manifest declares a binary. Relative imports and absolute
  imports of a module in the importing file's directory or the tree root
  are in-tree and allowed.

  Blocking semgrep rules cover what the allowlist cannot see: calls of
  `eval`, `exec`, `compile`, `__import__` and `breakpoint`, the process
  functions of `os` (`system`, `popen`, `exec*`, `spawn*`, `posix_spawn*`,
  `fork*`), the attributes `__globals__`, `__builtins__`, `__subclasses__`,
  `__mro__`, `__bases__` and `__code__`, and `yaml` loading without a safe
  loader. Review rules flag `getattr` and `setattr` with computed names,
  `globals()` and `vars()`, `os.environ` and `os.getenv` reads, file
  access through absolute or home paths, and
  `kapitan.utils.render_jinja2_file`, which renders without a sandbox.

  - Test: workflow job `gate-selftest`
  - Since: #4

- SEC-4: Every scanner MUST run with its configuration from `main` and with
  in-tree suppressions disabled: gitleaks with `--config`,
  `--gitleaks-ignore-path` outside the tree and `--ignore-gitleaks-allow`;
  semgrep with `--disable-nosem`, `--no-git-ignore`,
  `--max-target-bytes=0` and every Python file passed as an explicit
  target; ruff with `--isolated --ignore-noqa`.

  Without explicit targets semgrep skips `tests/` and `vendor/` directories
  and files above 1,000,000 bytes, so a payload in the fixture tree would go
  unseen.

  - Test: workflow job `gate-selftest`
  - Since: #4

- SEC-5: The generator tree MUST NOT contain symlinks, git submodules, LFS
  pointers, `.gitattributes`, compiled Python (`.pyc`, `.so`, `.pyd`),
  executables, `sitecustomize.py`, `usercustomize.py`, `*.pth`,
  `.gitleaks.toml`, `.gitleaksignore`, `.semgrepignore`, files above 1 MiB,
  non-ASCII paths, or paths that collide after case folding or Unicode
  normalization.
  - Test: workflow job `gate-selftest`
  - Since: #4

- SEC-6: The gate MUST fail when ClamAV `clamscan` reports a detection in the
  generator tree. A signature database older than two days MUST produce a
  warning for review, not a failure.

  The gate runs `freshclam` in the digest-pinned `clamav/clamav` image,
  which updates incrementally from the database the image ships. When the
  update fails, for example because ClamAV rate limits cloud IP ranges, the
  scan uses the database it has and the age check warns. The Docker volume
  `clamav-db` keeps the updated database for the next scan on the same
  machine, so a rescan of all entries downloads the update once.

  - Test: workflow job `gate-selftest`
  - Since: #4

## Dependencies, binaries and charts

- SEC-7: The manifest's `dependencies` MUST be empty (DEC-10), and every
  declared binary with its subcommand MUST be on `policy/binaries.txt`.

  `binaries.txt` lists allowed subcommands and forbidden flags: `helm
  template` without `--post-renderer`, `--post-renderer-args` or `plugin`,
  `helm version`, and `cue export`, `cue eval`, `cue vet`.

  - Test: `gate/test_check_entry.py::Manifest.test_failures`
  - Since: #8

- SEC-8: Every declared chart MUST be fetched by the gate with `helm pull`,
  match its `sha256`, and pass SEC-1, SEC-2, SEC-5 and SEC-6; the index lists
  the digests.

  `gate/fetch-charts` pulls with the sandbox image's pinned helm, the only
  step besides the source fetch that has network, compares the `.tgz` with
  `sha256` and unpacks it at `output_path` below the fixture project, which
  replaces whatever the fixture holds there. The static scan runs over the
  unpacked charts as over the tree. The release build job fetches and
  compares again before its compile (CMP-4), without scanning: the digest
  pins the bytes the gate scanned.

  - Test: workflow job `gate-selftest` (`pass-declared-chart`, `fail-chart-sha`)
  - Since: #26

## Rescans

- SEC-15: A scheduled workflow MUST re-run SEC-1, SEC-2, the blocking rules of
  SEC-3, SEC-5 and SEC-6 against the latest version of every listed generator
  daily and open or update one issue per finding rule. A finding does not
  yank automatically (INC-1).

  `scheduled.yml` runs `scan/rescan` for every entry on `main` whose
  version is not yanked: it fetches `source.sha:source.path` without
  checkout and runs `scan/static-scan`, which adds QA-3; review and warning
  lines are not findings. A rule is the tool and, for gitleaks, semgrep and
  GuardDog, the rule ID; `tree`, `imports`, `template`, `ruff` and `clamav`
  findings group by tool. The issue title is `rescan: <name> <version>:
  <rule>`; an open issue with that title gets the current finding lines,
  otherwise a new one is opened.

  The scan job has `contents: read` only and writes its findings to a file.
  A second job with `issues: write` reads nothing else and renders finding
  lines in a code fence, as the gate comment does (GI-4).

  Run on 2026-10-10 in the rehearsal fork with a clean entry and one whose
  `sha` the tag does not point to: the first run opened `tag drift:` and
  `rescan: ... fetch` issues and none for the clean entry, the second run
  updated both instead of opening new ones.

  - Test: `scan/test_rescan_issues.py`; manual: fork rehearsal (2026-10-10)
  - Since: #28

- SEC-15a: When a job of the scheduled workflow fails or is cancelled, the
  workflow MUST open the issue "The daily rescan fails" with a link to the
  run, or update the open issue with that title.

  GitHub may count a job stopped by its time limit as cancelled. The
  `rescan` job took 54.3 of its 60 minutes on 2026-12-21, so its limit is
  now 120 minutes.

  - Test: manual: a dispatched run with the `rescan` limit set to 1 minute
  - Since: #815

- SEC-16: The scheduled workflow MUST open an issue when an entry's
  `source.tag` no longer resolves to `source.sha`.

  The scan job compares with `git ls-remote`, as REG-1 does, and the issue
  title is `tag drift: <name> <tag>`.

  - Test: `scan/test_rescan_issues.py`; manual: fork rehearsal (2026-10-10)
  - Since: #28

- SEC-16a: When `git ls-remote` itself fails, the rescan MUST report
  `tag lookup: could not check <tag>` with git's last error line, under
  `rescan: <name> <version>: tag lookup`, and MUST NOT report a tag drift.

  An outage of the source's host used to open the same issue as a deleted
  tag, "resolves to nothing", which looks like an attack.

  - Test: `scan/test_rescan.py::Rescan.test_failed_tag_lookup_is_no_drift`
  - Since: #838

- SEC-19: The scheduled workflow MUST scan, once a day, every image that
  CAT-39a lists for a version it rescans and for every recipe at `main`
  of kadet-hub/recipes, with Trivy, and MUST upload the result as the
  artifact `security-report`. A finding MUST NOT fail the run, open an
  issue or yank a version.

  Images are reported, not gated (DEC-30). `scan/rescan` writes one line
  per version it fetched, with the catalog page, the version and its
  images, next to the findings. It then resolves `main` of
  kadet-hub/recipes, fetches that commit once with `gate/fetch_tree.py
  --recipe`, which writes every recipe directory, and writes one line per
  recipe with the version `main@<commit>`. A failed fetch of `main` leaves
  those pages unscanned and the rest of the rescan as it was.

  The job `images` with `contents: read` installs Trivy by sha256 from
  `.github/actions/setup-trivy`, downloads the vulnerability database
  once and scans each image once, with `--scanners vuln`.
  `scan/image_report.py` keeps the advisory ID, severity, package,
  installed version and fixed version of every vulnerability and the
  digest Trivy scanned, which for a reference by tag is the tag's at that
  moment. For an image that failed it keeps the last line of Trivy's error
  and whether the registry reported `MANIFEST_UNKNOWN`. The file also
  holds the scan time, Trivy's version and the database's update time.

  The job is separate from the rescan, so a failed database download or
  scan leaves the issues of SEC-15 and SEC-16 to their own job. The Trivy
  GitHub actions are not used: their tags were moved in the March 2026
  compromise (GHSA-69fq-xp46-6x23).

  - Test: `scan/test_rescan.py` (`Rescan.test_recipe_entry`, the images file and the recipes at `main`), `scan/test_image_report.py`; manual: the first scheduled run after the merge
  - Since: #417
