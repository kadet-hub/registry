# Kapitan generator marketplace: Gate, Sandbox and compile

Status: Approved
Code: `sandbox/`, `policy/binaries.txt`, `policy/output/`, `tests/samples/`, `tests/selftest`, `.github/workflows/selftest.yml`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: the gVisor sandbox and its image, what its trace and output may show,
and the compiles with Kapitan and krab.

Rules from other files that apply:
- [gate-integrity.md](gate-integrity.md) GI-3 and GI-7 (no secrets in gate jobs, a tool error fails the gate)
- [gate-scans.md](gate-scans.md) SEC-7 and SEC-8 (declared binaries and charts)

## Sandbox and runtime detection

- SEC-9: Fixture compiles MUST run in a gVisor (`runsc`) container without
  network, as a non-root user, on a read-only root filesystem with only the
  output, temp and `/dev/shm` directories writable and mounted `noexec`, with
  `PYTHONDONTWRITEBYTECODE=1`, `GIT_PYTHON_REFRESH=quiet`, `HELM_PLUGINS`
  empty, `KUBECONFIG=/dev/null` and no environment from the runner. The
  image contains no `git`. The gate MUST call Kapitan with fixed flags and
  ignore a `.kapitan` file in the fixture project. Declared charts are
  mounted read-only at their `output_path`.
  - Test: workflow job `gate-selftest` (partial: AC-4 samples only)
  - Since: #3

- SEC-20: Every container the gate starts from the sandbox image MUST run
  with `--memory` and the same value for `--memory-swap`. The `kapitan` and
  `krab` containers of `sandbox/run` and the `apiserver_check.py` containers
  MUST get 2 GiB. Every other container, `helm` and `conftest` included,
  MUST get 512 MiB.

  The limit keeps one container from taking the memory of the runner. It
  also caps what conftest and helm can spend on the error values of
  GO-2026-7038 (RISK-14). Equal values leave the container no swap.

  Three other callers of the image run without a limit. `consumer/run`
  checks a consumer's project, whose output can be larger than any in the
  catalog. `catalog/playground/check` compiles this repository's own
  examples. The two Python containers of `release/build-all` read sources
  and output that passed the gate.

  The values come from `memory.peak` of each container's cgroup, which
  counts page cache and tmpfs. It was read every 4 ms while the step ran
  in the sandbox image on runc, on 2026-12-11. The runs were the compile
  gate of all 38 generators and the recipe checks of all 58 recipes as
  pinned in `generators/` and `recipes/`, once each, plus eight runs each
  of the generators argocd and kserve and four each of the recipes zulip
  and strimzi. The same entry varied by 9 MiB (argocd, `kapitan compile`)
  and 51 MiB (kserve, `apiserver_check.py`) between runs.

  | Step | Peak | Entry | Limit | Limit / peak |
  |---|---|---|---|---|
  | `kapitan compile`, both backends, with and without `--cache` | 554 MiB | zulip recipe | 2 GiB | 3.7 |
  | `krab compile` | 102 MiB | argocd | 2 GiB | 20 |
  | `apiserver_check.py` | 970 MiB | kserve | 2 GiB | 2.1 |
  | `output_check.py` (conftest) | 83 MiB | argocd | 512 MiB | 6.2 |
  | `schema_check.py` | 60 MiB | argocd | 512 MiB | 8.5 |
  | `tag_check.py` | 48 MiB | argocd | 512 MiB | 11 |
  | `helm template` | 36 MiB | cert-manager recipe | 512 MiB | 14 |
  | every other step | 39 MiB | nextcloud recipe | 512 MiB | 13 |

  Each limit is a power of two and at least twice the peak of its class.
  The 512 MiB class has a second reason. `output_check.py` peaked at
  327 MiB on the output of argocd repeated ten times, 46 MiB of YAML, which
  nearly fills the 50 MiB of `/out` (GI-7). JSON needs more per byte: a
  10.4 MB file of small objects peaked at 297 MiB, and 48.9 MB needed
  1175 MiB, so the limit kills conftest on it. The largest output in the
  catalog is 4.7 MB of YAML.

  At the limit the kernel kills the largest process of the container.
  conftest then ends with `exit -9`, which `output_check.py` prints as a
  SEC-12 finding, and helm ends with exit 137, which `sandbox/run`
  reports. Both fail the gate. A recipe's SEC-12 run is recorded and not
  judged (DEC-23), so there the line only shows in the report. When the
  kernel kills `output_check.py` itself, its container ends with exit 137
  and `gate/recipe-compile` prints that code in place of the findings.

  Kapitan's worker pool does not notice a killed worker. A kadet generator
  that allocated 3 GiB left `kapitan compile` running with one worker
  killed until it was stopped by hand after 3 minutes, so a compile above
  2 GiB ends only with the job timeout (GI-7).

  The measurements are from runc. This host has no gVisor, and under
  `runsc` the limit also counts the memory of the sandbox itself, which no
  number here includes.

  - Test: workflow job `gate-selftest` (every sample compiles under the
    limits); manual: run each step with `docker run --cidfile` and read
    `memory.peak` in `/sys/fs/cgroup/system.slice/docker-<id>.scope` while it
    runs, over `generators/*.yaml` and `recipes/*.yaml`; manual: in the
    512 MiB container, `output_check.py` on a 48 MB `.json` file with 8
    million `1e999` numbers ends with `SEC-12: conftest --parser json: exit -9`
    and `oom_kill 1` in `memory.events`
  - Since: this change

- SEC-17: The sandbox image MUST NOT contain a shell, pip or a package
  manager, and MUST keep the interpreter and program paths that
  `sandbox/check.py` and `policy/binaries.txt` name.

  The image is `gcr.io/distroless/python3-debian13`, Debian's Python 3.13
  without shell, coreutils, apt or dpkg. Kapitan's venv is `/usr/local`
  and krab's is `/opt/krab-python`, both linked to that interpreter, so
  Kapitan still runs as `/usr/local/bin/python3.13` and the trace policy is
  unchanged. `PATH` is `/usr/local/bin:/usr/bin`, two directories that
  exist, so a program lookup tries no further paths. A build stage of the
  same image adds busybox and uv to unpack the downloads, install the locks
  and compile the bytecode; neither tool reaches the image.

  The gate and the consumer flow need no shell in the image: every call
  starts `python`, `kapitan`, `krab`, `helm`, `conftest`, `etcd` or
  `kube-apiserver` directly. `sandbox/run` empties `/out` with Python
  instead of `find`, and the selftest starts one container per test
  directory instead of `sh -c`.

  Other bases were built or checked on 2026-10-29. `python:3.13-slim`
  without pip keeps bash, apt and dpkg and had one more advisory than this
  image (99 against 98 unique IDs, Trivy 0.76.1). Chainguard's free Python
  image is only `latest`, Python 3.15, which Kapitan 0.36.3 excludes
  (`<3.15`). Canonical's chiseled `ubuntu/python` is Python 3.14 on 26.04,
  where jsonnet 0.21.0, which Kapitan pins below 0.22, has no wheel; its
  3.13 tag is on Ubuntu 25.10, which is out of support. Docker Hardened
  Images need a Docker login. None of the image's 70 Debian advisories has
  a fix in Debian 13; glibc and Debian's Python carry 40 of them.

  - Test: `sandbox/test_image.py`, run in the image by workflow job
    `gate-selftest`; workflow jobs `gate-selftest` and `consumer-selftest`
    (every sample compiles under gVisor with the image)
  - Since: #415

- SEC-18: The `sandbox-advisories` job MUST fail when Trivy reports an
  advisory with a fix in the sandbox image that `sandbox/.trivyignore.yaml`
  does not list. It MUST run on every pull request that changes `sandbox/`
  and weekly on `main`, and MUST list every advisory, the ignored ones
  included, in its step summary. Its weekly and dispatched runs MUST also
  fail when `sandbox/gopclntab/check` finds an ignore statement that no
  longer matches its binary.

  An advisory without a fix does not fail the job: Debian ships the fix
  first, and the digest bump Renovate then proposes brings it in. The
  weekly run catches advisories published after the image last changed.

  An ignore entry names one advisory and one binary whose newest release
  still links the affected Go module or Go release (RISK-14). Its statement
  names the pinned release and says what the binary's `.gopclntab` holds of
  the advisory's packages: none of their code, the package without the
  vulnerable functions, or the vulnerable functions. For the vulnerable
  functions it also says why the sandbox gives them no attacker-controlled
  input, or what the advisory does where the compiled output reaches them
  (RISK-14). An entry is removed once its advisory no longer shows in the step
  summary.

  `.gopclntab` is the function and source file table that stripping keeps,
  which Go's `debug/gosym` reads. govulncheck cannot answer the question
  for these binaries. They are stripped, so it falls back to module
  precision and reports every symbol of the advisory as found.

  Every entry has an `expired_at` date three months after the check. The
  statement rests on the pinned build, and a later release can link the
  vulnerable functions while the entry still hides them. After the date
  the job fails on the advisory again until someone repeats the check and
  renews or removes the entry. Until then Renovate merges no pull request
  that changes `sandbox/`, because it waits for every check (REV-5).

  The check runs on the four Go binaries copied out of the image built
  from `sandbox/` (`docker create`, then `docker cp` of
  `/usr/local/bin/<binary>`):

  1. The build info (`debug/buildinfo`, what `go version -m` prints) gives
     the Go release and the module versions. The advisory's entry in the
     Go vulnerability database (`https://vuln.go.dev/ID/GO-<id>.json`,
     found for a CVE ID through the aliases in
     `https://vuln.go.dev/index/vulns.json`) gives the affected versions,
     packages and functions (`ecosystem_specific.imports`). An advisory
     without an entry takes the functions its fix commit changes.
  2. `debug/elf` and `debug/gosym` read three lists from `.gopclntab`: the
     functions (`Table.Funcs`), the source files (`Table.Files`), and every
     name in the function name table, which adds the functions that exist
     only inlined into a caller.
  3. A package with no function and no source file in these lists is none
     of the code. A package with functions, none of them the entry's, is
     the package without the vulnerable functions. Otherwise the binary
     holds the vulnerable functions. A package listed without functions,
     or a module listed without packages, is vulnerable as a whole. An
     advisory limited to another `goos` is none of the code when the
     binary holds no source file for it.
  4. When the pin is not the binary's newest release, step 1 runs on the
     newest release too. An advisory that release fixes is fixed by the
     bump, not ignored.

  `sandbox/gopclntab/check [image]` runs steps 1 to 3 for every entry on
  the image built from `sandbox/`, or on the given one, and prints one
  line per entry. It fails when the binary links no affected version,
  when step 3 gives another outcome than the statement, or when a version
  the statement names differs from the build info. An entry it cannot
  check fails as well: one without a binary, without a database entry,
  or with input it cannot read. `pclndump.go` reads the
  binaries in the pinned `golang` image without network. `classify.py`
  carries the fix commits' functions of the three go-jose advisories,
  which had no database entry on 2026-11-06.

  The script reads the statement's outcome from its sentence with
  `.gopclntab holds`. `holds no` or `holds nothing` is none of the code.
  `without`, `, not` or `, none of` in that sentence is the package
  without the vulnerable functions. Any other wording is the vulnerable
  functions. The versions it compares are the Go release after `built
  with Go` and each `<module path> v<version>`. Step 4 and the reason why
  the sandbox gives the vulnerable functions no attacker-controlled input
  stay manual.

  The weekly and dispatched runs of `sandbox-advisories` run the script on
  the image the job built, after the Trivy steps. Pull requests skip it.
  There it would hold every Renovate update of helm, conftest, etcd or
  kube-apiserver until someone rewrites the statements, because Renovate
  merges only once every check passed (REV-5). A bump that changes a
  version a statement names fails the next weekly run instead, and the
  entries are rewritten then. Its statement rule reads prose, so a
  reworded statement can fail it while the binary is unchanged.

  The job is not a required check and runs only when its inputs change
  (CI-1). A required check has to report on every pull request. Before
  DEC-53 a `pull_request` workflow waited for an approval that fork pull
  requests never got, which would have blocked every registration. As
  a `pull_request_target` workflow it would build the pull request's
  `sandbox/` with the gate's token, which GI-1 forbids.

  - Test: workflow job `sandbox-advisories` on #416, failing before
    `sandbox/.trivyignore.yaml` had entries and passing after;
    manual: the job's Trivy command fails on the image of `main` before
    #415 (pip's advisories) and passes on the image of #415;
    manual: with every entry's `expired_at` set to a past date the job's
    Trivy command fails on each entry's advisory, with the file's dates it
    passes;
    workflow job `sandbox-advisories` on its weekly and dispatched runs
    (`sandbox/gopclntab/check` on the image it built);
    manual: `sandbox/gopclntab/check` fails on an entry whose statement
    claims another outcome or names another module version;
    `sandbox/gopclntab/test_classify.py`, run by workflow job
    `gate-selftest`
  - Since: #416; `expired_at`: #574; `.gopclntab` statements and expiry on
    every entry: #576; `sandbox/gopclntab/check`: #581; in the weekly
    run: #636; entries for advisories the compiled output reaches: this
    change

- SEC-18a: When a weekly or dispatched run of `sandbox-advisories` does not
  succeed, the workflow MUST open the issue "The sandbox advisories check
  fails" with a link to the run, or update the open issue with that title.

  Five of the eight weekly runs from 2026-11-02 to 2026-12-21 failed, and
  nobody was told. A failed pull request run shows on its pull request.

  - Test: manual: a dispatched run on a branch with an outdated ignore entry
  - Since: #820

- SEC-10: The gate MUST fail when the gVisor syscall trace of a fixture
  compile shows any of:

  - an `execve` attempt other than the Python interpreter, Kapitan's own
    probes and the declared binaries, matched by exact path, or a declared
    binary called with a subcommand or flag `policy/binaries.txt` does not
    allow;
  - any `execveat`, `symlink`, `sendmmsg` or `io_uring_setup`, and a hard
    link with a path outside the directories SEC-9 makes writable;
  - a `connect` or `sendto` outside `AF_UNIX`, a `sendmsg` with an
    `AF_INET` or `AF_INET6` destination (`namelen` 16 or 28), or a `bind`
    other than loopback port 0;
  - an `open` of a decoy file (SEC-11) or through `/proc/*/environ`,
    `/proc/*/root` or `/proc/*/cwd`, or an `open` for writing outside the
    writable directories.

  A trace log above its size cap and a trace line the policy cannot parse
  MUST fail the gate as well.

  gVisor writes the trace outside the sandbox, so the generator can neither
  disable nor forge it, and it follows child processes. A Python audit hook
  is no substitute: `_posixsubprocess.fork_exec` starts a process without
  raising the `subprocess.Popen` event.

  The trace has limits the policy works around. The exit line of `execve`
  reports 0 even when the call failed, so the policy judges attempts. A
  `sendmsg` destination is shown only by its length. Paths are printed
  unquoted, which is why an unparseable line fails; relative paths come
  with the resolved directory, so they are resolved before matching.
  Symlinks are not resolved, hence the ban on creating them; glibc creates
  multiprocessing semaphores with a hard link inside `/dev/shm`.

  Kapitan 0.36.3 itself, in every worker process, tries `git version` along
  `PATH`, runs `uname -p`, and creates an `AF_INET6` socket bound to `::1`
  port 0. `policy/binaries.txt` lists these probes with their exact
  arguments. krab 2.0.0-alpha.5 starts `/opt/krab-python/bin/python` for
  two version probes and then for its kadet runner in its cache under
  `/tmp`; `sandbox/check.py` allows exactly these three calls, and only in
  the krab compile (CMP-4).

  - Test: workflow job `gate-selftest` (partial: AC-4 samples only)
  - Since: #3

- SEC-11: Fixture compiles MUST run with decoy credentials, and the gate MUST
  fail when a decoy value appears in the output, plain, base64- or
  hex-encoded.

  The sandbox `HOME` holds decoy `~/.aws/credentials`, `~/.kube/config`,
  `~/.ssh/id_ed25519` and `~/.gnupg/`, and the environment decoy
  `AWS_SECRET_ACCESS_KEY`, `GITHUB_TOKEN` and `VAULT_TOKEN`, each random per
  run. This catches untargeted credential stealers, not code written against
  the gate.

  - Test: workflow job `gate-selftest` (partial: AC-4 samples only)
  - Since: #3

- SEC-12: The gate MUST run conftest with `policy/output/` over the fixture
  output and fail on every match whose capability the manifest does not
  declare in `output_capabilities`. Files map to parsers by extension
  (`.yml`, `.yaml`, `.json`, `.tf`, `.tf.json`, `Dockerfile`); a file without
  a parser MUST match `unparsed_outputs`.

  Capabilities come from the enum in `policy/manifest.schema.json`:

  | Capability | Matches |
  |---|---|
  | `privileged` | `securityContext.privileged: true` |
  | `added-capabilities` | a non-empty `securityContext.capabilities.add` |
  | `host-path` | any `hostPath` |
  | `host-namespaces` | `hostNetwork`, `hostPID` or `hostIPC` set to true |
  | `rbac-admin` | a `roleRef` to `cluster-admin`, or a Role or ClusterRole rule with `*` in verbs, resources or API groups |
  | `admission-webhook` | a Validating- or MutatingWebhookConfiguration |
  | `tf-provisioner` | a `local-exec` or `remote-exec` provisioner |
  | `tf-external` | the `external` data source |
  | `dockerfile-remote` | `ADD` from a URL, or a `RUN` that pipes `curl` or `wget` into a shell |

  The Kubernetes rules apply to YAML and JSON files and match at any depth,
  so pod specs inside `List` items or custom resources count. Terraform
  rules apply to `.tf` and `.tf.json`, the Dockerfile rule to `Dockerfile`.
  A file that does not parse, or is not a regular file, fails the gate
  (GI-7). Values inside strings, such as a manifest in a ConfigMap, are not
  parsed (RISK-3). Matches of declared capabilities and files under
  `unparsed_outputs` go into the gate report, and the manifest fields into
  the index.

  - Test: `sandbox/test_output_check.py`; workflow job `gate-selftest` (AC-8)
  - Since: #19

- SEC-13: The review comment MUST state the size of the fixture output diff
  against the previously approved version in files and hunks, show hunks with
  SEC-12 matches first, and link the full diff as a workflow artifact.

  On a version bump the gate fetches `previous_sha` from the same `repo`
  and `path`, with its charts, and compiles its fixture once in the same
  sandbox on the first backend; findings of that compile are shown, not
  judged, since the version was approved. `gate/output_diff.py` compares
  the two outputs file by file, puts files with a SEC-12 match of the new
  version first, and writes the first 150 lines of at most 200 characters
  into the report and the full diff as `output.diff` into the
  `gate-report` artifact the comment's run link leads to. A new entry or a
  previous version that cannot be fetched or compiled is stated as such.

  Run on 2026-10-10 in the rehearsal fork: a bump pull request from 0.1.0
  to 0.2.0 passed the gate, and the comment showed one file and one hunk,
  the added label; `output.diff` was in the artifact.

  Related: [PUB-9](publishing.md) computes the same diff at release,
  against the newest listed version that is not yanked, and attests it.

  - Test: `gate/test_output_diff.py`; manual: fork rehearsal (2026-10-10)
  - Since: #30

- SEC-14: An exception MUST name the rule ID, the file path and the sha256 of
  that file's content, and lapses when the content changes. SEC-9, SEC-10,
  SEC-11 and GI-* findings MUST NOT be excepted; SEC-12 findings are handled
  through `output_capabilities` only.

  Exceptions cover the static findings that name one file of the generator
  tree. Rule IDs:

  | Rule | Finding |
  |---|---|
  | `gitleaks:<rule>` | a gitleaks finding (SEC-1) |
  | `semgrep:<rule>` | a blocking semgrep finding (SEC-3) |
  | `imports`, `template` | the import and template checks (SEC-3) |
  | `ruff:<code>` | a ruff finding (QA-3) |
  | `tree:executable`, `tree:banned`, `tree:large` | executable, banned or oversized files (SEC-5) |

  ClamAV and GuardDog findings, symlinks and the other tree findings, and
  every finding in a fetched chart have no exception. `scan/exceptions.py`
  applies the entry's exceptions to the static scan report in the gate and
  in the rescan (SEC-15): a matching finding is printed as `excepted:` and
  does not fail; an exception whose file changed is reported as lapsed and
  the finding stands. The entry's owners write exceptions in their pull
  request; the maintainer decides in review, and the gate comment shows
  every exception that was used.

  - Test: `scan/test_exceptions.py`
  - Since: #29

## Compile gate

The diagram shows the compiles of one fixture project and what decides the result.

```mermaid
flowchart TD
  accTitle: Compiles of a fixture project and their verdict
  accDescr: Four groups of compiles run one after another in the sandbox, also when an earlier one failed. A finding, a failed Kapitan compile or a difference between Kapitan runs fails the gate. Whether krab renders the same output is only recorded. The checks of the Quality gate on the output are left out.
  every["Kapitan on every backend (CMP-1)"] --> ci["Kapitan on the first backend with CI set (CMP-2)"]
  ci --> cache["Kapitan on every backend with --cache (CMP-5)"]
  cache --> krab["krab (CMP-4)"]
  krab --> finding{"Failed Kapitan compile, target without output, or a finding? (CMP-1, SEC-10 to SEC-12)"}
  finding -->|yes| fail["The gate fails"]
  finding -->|no| same{"Same Kapitan output with CI set and with --cache as without?"}
  same -->|no| fail
  same -->|yes| pass["The compile gate passes"]
  krab --> equal{"krab compiled, and to the first backend's output?"}
  equal -->|yes| compatible["Recorded as compatible"]
  equal -->|no| incompatible["Recorded as incompatible"]
```

- CMP-1: Every target of the fixture project MUST compile with the pinned
  Kapitan version on every backend in `inventory_backends`, exit 0 and produce
  at least one file per target.

  A manifest without `inventory_backends` is compiled with `reclass`,
  Kapitan's default. Targets are the file names below `inventory/targets/`
  without extension, as Kapitan names them without `--compose-target-name`.
  Each backend's output goes through SEC-11 and SEC-12.

  - Test: workflow job `gate-selftest` (AC-2, AC-8)
  - Since: #23

- CMP-2: The fixture project MUST compile to identical output in a second run
  with `CI`, `GITHUB_ACTIONS` and `GITLAB_CI` set.

  This detects payloads keyed on running in CI. Fixtures set values that
  charts would otherwise randomize (`randAlphaNum`, `genCA`). The second run
  uses the first backend in `inventory_backends`, with all three set to
  `true`.

  The comparison, the one of CMP-5 and the krab comparison of CMP-4 run
  `diff -r --no-dereference`. A symlink in the output is compared as a
  link. Followed, a link to a path outside the output would print that
  file into the gate report and the pull request comment. The CMP-4
  verdict would depend on that file, and a dangling link made `diff`
  exit 2, which recorded `incompatible` for equal trees.

  - Test: workflow job `gate-selftest` (AC-8)
  - Since: #23; `--no-dereference`: this change

- CMP-3: The manifest's `kapitan` range MUST include the pinned Kapitan
  version.
  - Test: `gate/test_check_entry.py::Manifest.test_failures`
  - Since: #8

- CMP-4: The fixture project MUST also be compiled with the pinned krab
  version under the same sandbox and the SEC-10, SEC-11 and SEC-12 checks,
  which fail the gate. Whether the output equals Kapitan's, apart from
  `.krab-manifest.json`, MUST be recorded in the index as `compatible` or
  `incompatible` and MUST NOT fail the gate while DEC-4 holds.

  krab evaluates kadet components in `/opt/krab-python`, a venv in the
  sandbox image with only `kadet` and `jinja2`, so a component that imports
  a Kapitan internal krab's `kapitan` shim lacks fails under krab instead of
  finding the real Kapitan. It compiles with `--no-daemon` and one worker,
  and is compared with the first backend's Kapitan output. A krab compile
  that exits non-zero without a trace or output finding is `incompatible`.

  The release build job repeats the gate compile, including krab, for every
  version not yet published and writes the result into the metadata; a
  finding leaves the version out of the release (PUB-18). Published versions keep their metadata, since
  the sign job skips them.

  Run on 2026-10-09 in the rehearsal fork: the build job compiled a new
  entry under gVisor with Kapitan and krab, the artifact config and the
  index recorded `compatible`, and a second run reported the version as
  published without compiling it.

  - Test: workflow job `gate-selftest` (AC-5); manual: fork rehearsal (2026-10-09)
  - Since: #24

- CMP-5: The fixture project MUST compile to identical output in a further
  run with Kapitan's `--cache` on every backend in `inventory_backends`. A
  difference MUST name the first differing path.

  Users turn the compile cache on because compiles are slow
  (kapicorp/kapitan#839), and kadet generators break under it.
  kapicorp/generators failed with `ModuleNotFoundError` on a cached
  recompile (kapicorp/kapitan#1405). With Kapitan 0.36.3,
  `inventory(lazy=True)` returns a Dict without default boxing once
  `--cache` is set, because the cache key reads the inventory before the
  module runs (kapicorp/kapitan#1620); a generator that looks up optional
  keys lazily then fails with `BoxKeyError`.

  Kapitan keeps the cache in `$XDG_CACHE_HOME/kapitan`, which the sandbox
  image points into the per-run `/tmp` tmpfs (SEC-9), so the run starts
  with an empty cache. It computes the cache key of every kadet input and
  pickles each result into the cache, which covers #1620's lazy inventory
  and output that does not pickle. The only other cache holds kadet
  `HelmChart` renders, which SEC-3 does not let a generator import.

  The run does not cover a cache hit, which needs a second run on the same
  cache. In 0.36.3 a hit whose pickle names a missing kadet module counts
  as a miss and is recomputed (`kapitan/inputs/cache.py`), so #1405 no
  longer fails a compile. Covering hits would need a cache directory that
  outlives one sandbox run, a writable mount SEC-9 does not have, and a
  third compile per backend. Files a generator reads outside its input
  paths are not in the cache key (#1620); with unchanged inputs a stale
  key does not show.

  The run goes through `sandbox/run` with the manifest's binaries allowed,
  so SEC-10 and SEC-11 judge it like the first compile.
  `diff -r --no-dereference` compares it with the same backend's first
  compile; the finding reads `CMP-5:
  output differs with --cache on <backend>:` followed by the first 20 lines
  of the diff, whose first line names the first differing path. A compile
  that fails under `--cache` shows its exit status and the end of its
  stderr, and its diff reads `Only in out-<backend>: compiled`.

  The run covers every backend because the inventory the cache key hashes
  and the output that gets pickled both depend on the backend. Running it
  on the first backend only, as CMP-2 does, would save the `omegaconf`
  compile, 6.5 of the 10.8 s median below.

  The release build job repeats the gate compile, and CMP-5 with it, for
  versions not yet published (CMP-4); published versions are not compiled
  again, so CMP-5 applies to versions published after it. On 2026-10-13
  all 35 listed versions were published. Compiled as `release/build-all`
  fetches them, all 35 passed CMP-5 on both of their backends,
  `reclass-rs` and `omegaconf`, and the whole gate compile passed. No
  listed version is affected.

  Measured on 2026-10-13 on a 24-core workstation without gVisor, over the
  35 listed versions: CMP-5 took 10.4 to 11.7 s per gate compile (median
  10.8 s; `reclass-rs` 4.2 s, `omegaconf` 6.5 s), on top of 22.3 to
  32.3 s for the rest of it (median 25.9 s), 42 % more over all 35. On
  the `ubuntu-24.04` runner of #159, under gVisor, the `gate-selftest`
  step took 1360 and 1408 s in two runs against 999 s in the last run
  before them (#154). Each sample with one backend took a median 7.2 and
  8.1 s longer, and `pass-backends`, which uses `reclass-rs` and
  `omegaconf` like every listed generator, 15.3 and 17.8 s longer. That
  compares with one baseline run, and the step varied between 843 and
  1425 s over the ten runs before QA-10. The whole Gate step of #155, a
  registration, took 58 s.

  - Test: workflow job `gate-selftest` (`fail-cache-lazy-inventory`)
  - Since: #159
