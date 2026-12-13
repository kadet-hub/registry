# Kapitan generator marketplace: Gate, Quality

Status: Approved
Code: `gate/check_entry.py`, `sandbox/tag_check.py`, `sandbox/schema_check.py`, `sandbox/apiserver_check.py`, `policy/`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: what a generator must bring (license, tests, README, tags) and the
checks of its output against schemas and a kube-apiserver.

Rules from other files that apply:
- [gate-sandbox.md](gate-sandbox.md) SEC-9 and CMP-1 (the sandbox and the compile the output comes from)
- [gate-sandbox.md](gate-sandbox.md) SEC-14 (exceptions from a finding)

## Quality gate

- QA-1: The generator tree MUST contain `README.md` with at least one
  inventory example and `CHANGELOG.md` with an entry for the tagged version,
  and the tree or the repository root MUST contain `LICENSE`.

  An inventory example is a fenced code block containing `parameters:`. An
  entry is a Markdown heading that contains the version from `source.tag`
  as a whole word, such as `## 1.4.0` or `## [1.4.0] - 2026-10-09`. The
  repository root is read from the fetched commit, without checkout.

  - Test: `gate/test_check_entry.py` (`Quality`)
  - Since: #25

- QA-1a: When the generator tree's `__init__.py` assigns `__version__` at
  module level, the value MUST be the version from `source.tag` as a string
  literal.

  When this check was added, three listed versions shipped a stale value:
  cloudnative-pg 1.1.0 sets `1.0.1`, kubernetes 1.9.0 sets `1.1.1` and
  kubevirt 1.3.1 sets `1.1.1`. The kubernetes value has not changed since
  1.2.0, the kubevirt value since 1.1.2. The check runs when an entry is
  gated, so these three fail on their next bump until the value is fixed.

  The gate parses the file with `ast` and runs nothing from it. Every
  top-level `__version__ = ...` statement counts, and the first one that
  differs is the only finding. Quoting a value in a finding reads the whole
  file again, so a finding per statement takes time quadratic in the file
  size: 128 KB of `__version__=1;` took 18 s on Python 3.13, and SEC-5's
  limit of 1 MiB applies after this step. A value other than a string
  literal is a finding, because the gate does not evaluate expressions.
  Assignments inside a block, annotated assignments and imports are not
  seen. A tree without such a statement passes: mutate and the four
  terraform generators define no `__version__`. An `__init__.py` that does
  not parse is a finding.

  - Test: `gate/test_check_entry.py` (`Quality.test_version_matches_the_tag`)
  - Since: #373; one finding: #388

- QA-2: `license` MUST be the SPDX identifier of an OSI-approved license
  (`policy/licenses.txt`), and `LICENSE` MUST match it.

  `policy/licenses.txt` lists Apache-2.0, MIT, BSD-2-Clause, BSD-3-Clause,
  ISC, MPL-2.0 and the `-only` and `-or-later` forms of LGPL-3.0, GPL-3.0
  and AGPL-3.0; a maintainer pull request adds more. Each line carries a
  pattern for the license's own wording, matched against the first 4 KiB
  of `LICENSE` with whitespace collapsed. This catches a mismatched or
  missing license, not an edited text. The `-only` and `-or-later` forms
  share a text and are not told apart.

  - Test: `gate/test_check_entry.py` (`Quality`)
  - Since: #25

- QA-3: `ruff check` with the pinned version and `policy/ruff.toml` MUST pass
  on the generator tree.

  `policy/ruff.toml` selects `E9` and `F`: syntax errors and pyflakes
  findings such as undefined names and unused imports, no style rules. It
  excludes nothing; the tree's own ruff configuration and `noqa` comments
  are ignored.

  - Test: workflow job `gate-selftest` (`fail-ruff-undefined-name`)
  - Since: #25

- QA-4: The fixture project MUST contain a `minimal` target.
  - Test: workflow job `gate-selftest` (`fail-no-minimal`)
  - Since: #25

- QA-5: The manifest MUST validate against `policy/manifest.schema.json` and
  the entry against `policy/entry.schema.json`.
  - Test: `gate/test_check_entry.py` (`Entry`, `Manifest`)
  - Since: #8

- QA-5a: The manifest's `description` MUST NOT contain control or
  bidirectional formatting characters.

  The catalog shows the description on cards and pages, in `llms.txt`
  and in the Atom feed. A C0 control character such as ESC makes the
  feed invalid XML, and bidirectional overrides can make a description
  read differently from what reviewers saw. The set is the one the
  catalog strips from submitter text (CAT-27), so versions listed before
  this rule still render; the feed strips them as well (CAT-18).

  - Test: `gate/test_check_entry.py` (`Manifest.test_description_without_control_characters`)
  - Since: #232

- QA-6: The gate MUST fail when the manifest carries `kubernetes`, `helm` or
  `terraform` without the evidence `policy/tags.yaml` names for it, and
  MUST list every other tag for review.

  `kubernetes` needs a document with `apiVersion` and `kind` in the
  compiled output, `terraform` a `*.tf.json` or `*.tf` file there, `helm`
  a chart in `charts` or `helm template` in `binaries`. The check runs on
  the first backend's output in the sandbox image without network, like
  SEC-12. The other tags describe purpose, which no file shows; the gate
  comment names them as `review:` lines, and the reviewer checks them
  against `/tags/` (CAT-13). Evidence for a tag the manifest does not
  carry is a `review:` line, not a finding. With `--kinds` the check also
  writes the group, version and kind of every document with `apiVersion`
  and `kind`, which the release records (PUB-10).

  - Test: `sandbox/test_tag_check.py`; workflow job `gate-selftest`
    (`fail-tag-without-evidence`)
  - Since: #49, #235

- QA-7: When the manifest names a `schemas` directory, every document with
  `apiVersion` and `kind` in the compiled output for which it holds a
  schema MUST validate against it, and the result MUST name the software
  and version of each schema group used.

  The directory holds JSON Schemas as `<group>/<kind>_<version>.json`
  (`core` for the core group), the layout of the
  [kubernetes-json-schema](https://github.com/yannh/kubernetes-json-schema)
  and CRD extracts, and `sources.yaml`, which maps each group to the
  software, its version and the upstream URL the schemas come from:

  ```yaml
  external-secrets.io:
    software: External Secrets Operator
    version: 2.11.0
    source: https://github.com/external-secrets/external-secrets/tree/v2.11.0/config/crds/bases
  ```

  An entry keyed `<group>/<version>` applies to that version of the
  group and takes precedence over the `<group>` entry. Talos machine
  config documents carry `apiVersion: v1alpha1` without a group, so their
  schemas sit under `core/` next to Kubernetes ones; `core/v1alpha1`
  names Talos, `core` names Kubernetes, and each shows with its own
  source and licence.

  The check runs on the first backend's output in the sandbox image
  without network, like SEC-12 and QA-6. A document of a group without
  schemas is a `review:` line, a group without a `sources.yaml` entry is
  a finding. The schemas are part of the reviewed tree, so they pass the
  same scans and the reviewer sees the pinned source. Kapitan's own
  `kapitan validate` was considered, but it downloads schemas at compile
  time, which the sandbox does not allow.

  `pattern` is matched with the `regex` module, which Kapitan already
  installs, not with Python's `re`: CRDs use Unicode property classes such
  as `^\PC*$` (Cilium's `spec.log.value`), which `re` cannot compile, so
  the check crashed on any output that set such a field.

  The schemas live in the generator's tree, so each version is validated
  against the schemas of its own commit and the catalog shows each
  version's own result. A version that moves to a newer upstream release
  must bring the newer schemas in the same commit; on a bump the gate
  report lists every group's software and version before and after
  (`gate/schema_diff.py`), so the reviewer sees schemas that stayed behind
  the code.

  - Test: `sandbox/test_schema_check.py`, `gate/test_schema_diff.py`;
    workflow job `gate-selftest` (`fail-schema-invalid`)
  - Since: #50, #110, #139

- QA-8: When the manifest names a `schemas` directory that holds a
  Terraform provider schema, every provider block, resource and data
  source of that provider in the compiled `*.tf.json` MUST validate
  against it, and the result MUST name the provider and version.

  QA-7 covers only documents with `apiVersion` and `kind`, so Terraform
  output was checked only for its file names (QA-6). The terraform
  generators (kadet-hub/generators#3) were validated with `terraform
  validate` by their author, which the gate cannot reproduce.

  The schema is the output of `terraform providers schema -json` for the
  version the generator pins, reduced to the provider configuration and
  the resource and data source types its output uses, stored as
  `schemas/terraform/<namespace>_<type>_<version>.json`, for example
  `schemas/terraform/hashicorp_aws_6.68.0.json`. The full schema exceeds
  the 1 MiB file limit (SEC-5): for `hashicorp/aws` 6.68.0 it is 19.7 MB,
  the extract of the 15 resource types terraform-aws emits 56 KB (both
  measured with Terraform 1.16.5). `sandbox/tf_schema.py extract` produces
  the extract from the full schema and the compiled output. `sources.yaml`
  gets one entry per provider, keyed `terraform/<namespace>/<type>`, with
  `software`, `version` and `source` (the registry page of that version).

  Each directory of `*.tf.json` files is one Terraform module. The check
  takes the provider pins from its `required_providers`; a provider
  without an exact version (`6.68.0` or `= 6.68.0`) or without a schema
  for that version is a `review:` line, as a kind without schema is under
  QA-7. A resource or data source belongs to the provider named by its
  `provider` argument, otherwise to the local name before the first `_`
  of its type. The check reports: a type missing from the schema, an
  unknown argument or nested block, a missing required argument or block,
  a read-only (computed) attribute that is set, a block given more often
  than `max_items` or less often than `min_items`, and a literal whose
  type does not convert to the attribute type, including missing or
  unknown attributes of object values. Values containing `${` are not
  type-checked, and meta-arguments (`count`, `for_each`, `depends_on`,
  `provider`, `lifecycle`, `dynamic`) are skipped. It runs with QA-7 on
  the first backend's output in the sandbox image without network and
  without Terraform or provider binaries.

  Running `terraform validate` in the gate was considered. It needs the
  provider binary, which means a download per provider version and
  executing a third-party plugin next to submitted code; the schema
  extract gives the same argument-level check without either. What it
  does not cover is provider-side validation (value ranges, regular
  expressions, conflicts between arguments); that stays with the
  author's `terraform validate` and with plan time.

  The catalog's "Built for" (CAT-15) lists the provider from the same
  result, for example "hashicorp/aws 6.68.0". On a bump the gate report lists
  each provider's version before and after, as QA-7 does for schema
  groups (`gate/schema_diff.py`).

  - Test: `sandbox/test_tf_schema.py`, `gate/test_schema_diff.py`;
    workflow job `gate-selftest` (`fail-tf-schema-invalid`)
  - Since: #72

- QA-9: A maintainer MUST be able to check, before approving, that every
  Terraform schema extract (QA-8) in a pull request's generator equals the
  schema of the provider version it names.

  QA-8 trusts the extract the author ships, as QA-7 trusts CRD extracts,
  and an extract that was edited by hand would let wrong arguments pass.
  The `tf-schema-verify` workflow takes a pull request number, is started
  by hand (`workflow_dispatch`) and runs with `contents: read` and no
  secrets. Like the gate (GI-1) it reads the entry through the API and
  fetches the generator tree as data with `gate/fetch_tree.py`; it never
  runs generator code. For each extract it runs `terraform init` for the
  named provider and version, which downloads the provider from its
  registry and checks the release signature, then `terraform providers
  schema -json`, and compares the provider block and every resource and
  data source type in the extract with the original
  (`sandbox/tf_schema.py compare`). A difference fails the run and names
  the type. The provider binary runs here, but in a job without the
  submitted code and without write permissions.

  A required check on every pull request was considered; it would put a
  network download and a third-party binary into every gate run, which
  the gate avoids by design (QA-8), while the extract only changes when a
  generator raises its pin.

  - Test: `sandbox/test_tf_schema.py` (compare); manual: workflow run on
    a bump pull request
  - Since: #80

- QA-10: Every document of a built-in Kubernetes kind in the first
  backend's compiled output MUST be accepted by a real kube-apiserver of
  the pinned version on create with `dryRun=All`. Each rejection is a
  finding.

  QA-7 checks the output against JSON Schemas, which describe types and
  required fields but not the API server's validation and decoding code.
  A generator of about 4000 lines passed QA-7, and a Kubernetes 1.37 API
  server rejected every workload it rendered: probes without a handler, a
  Service without ports, Secret `data` that was not base64.

  The sandbox image carries kube-apiserver and etcd, pinned in
  `sandbox/Dockerfile`: kube-apiserver v1.37.2 copied from the
  registry.k8s.io image pinned by digest, etcd v3.7.4 from the etcd GitHub
  release pinned by sha256. Kubernetes 1.37.2 names etcd 3.7.0 in
  `build/dependencies.yaml`; 3.7.4 is the newest patch of that minor.
  Renovate proposes both versions independently, with their digests
  (REG-7), and the reviewer of a bump keeps etcd on the minor the
  Kubernetes release names. envtest from kubernetes-sigs/controller-tools
  was considered: one archive instead of two, but it publishes 1.37.0 only
  and ships kubectl, which the check does not need.

  `sandbox/apiserver_check.py` starts etcd and kube-apiserver on loopback
  in the sandbox image without network, like SEC-12, QA-6 and QA-7, with
  their state in a 512 MiB tmpfs at `/tmp`. The client is Python's
  `http.client`, authenticated with a random static token as a member of
  `system:masters` under `AlwaysAllow` authorization, so RBAC escalation
  checks pass. Each document is POSTed to its collection with
  `dryRun=All&fieldValidation=Strict`, the request `kubectl create
  --dry-run=server` sends with kubectl's default `--validate=strict`, so
  unknown fields are rejected as well. An output without any document
  with `apiVersion` and `kind` starts no server.

  A kind is built in when the server, which runs without CRDs or
  aggregated APIs, serves it in some version; discovery at the start of
  the check decides. That covers the core group and the `*.k8s.io` groups
  kube-apiserver serves itself, including CustomResourceDefinitions and
  APIServices. Custom resources are skipped; QA-7 covers them when the
  generator ships their schemas. A built-in kind in a version the server
  no longer serves, such as `batch/v1beta1` CronJob, is a finding. A kind
  the server does not serve in any version is skipped: removed kinds such
  as `policy/v1beta1` PodSecurityPolicy and `extensions/v1beta1` Ingress,
  client-side kinds such as `v1` Config and `v1` List, and Talos machine
  config with `apiVersion: v1alpha1`.

  Nothing of the output is persisted, so admission that looks up other
  objects would reject references the output itself satisfies.
  Namespaces are therefore created for real, without labels, before the
  first object in them: NamespaceLifecycle and PodSecurity look them up,
  and PodSecurity admits everything in an unlabelled namespace. The
  ServiceAccount, Priority and RuntimeClass plugins are disabled; with
  1.37.1 each rejects a Pod whose service account, priority class or
  runtime class does not exist in the server. A `409 AlreadyExists`, for
  objects the server creates itself such as `kube-system` or
  `cluster-admin`, counts as accepted, because the server validates before
  it looks for an existing object. The server runs with
  `--allow-privileged`, as kubeadm configures it; without it every
  privileged container is rejected. Service IPs come from `10.96.0.0/12`
  and `fd00:10:96::/108`, the kubeadm IPv4 default plus an IPv6 range, so
  a fixed `clusterIP` outside them is a finding, as on a cluster with
  these ranges.

  A finding reads `QA-10: <file>: <kind> <name>: <message>` with the
  server's message cut at 1000 characters. The result line reads `QA-10:
  validated against kube-apiserver v1.37.2: <n> built-in documents, <m>
  skipped`. A server that is not ready within 90 seconds fails the gate
  with the last ten lines of its log (GI-7).

  The release build job repeats the gate compile, and QA-10 with it, for
  versions not yet published (CMP-4); published versions are not compiled
  again, so a later Kubernetes bump applies to versions published after
  it. On 2026-10-12 all 30 listed versions were published. Compiled as
  `release/build-all` fetches them, all 30 passed QA-10: 13 documents of
  built-in kinds in prometheus-operator 1.1.0 (9), rabbitmq 1.0.0 (3) and
  talos 1.0.0 (1) were accepted; the other 27 render only custom
  resources or no Kubernetes documents. No listed version is affected.

  Measured on 2026-10-12 on a 24-core workstation without gVisor: the
  check took 2.9 to 4.3 s per gate compile on outputs with Kubernetes
  documents and 0.8 to 0.9 s on outputs without, over the 30 listed
  versions. On the `ubuntu-24.04` runner of #154, the unit test that
  starts the server and sends 13 documents took 2.4 s; the
  `gate-selftest` step took 1341 s, within the 843 to 1425 s of the ten
  runs before it, so its total does not resolve the check's share. The
  image's unpacked root filesystem grew from 599.7 MB to
  720.6 MB (kube-apiserver 95.9 MB, etcd 24.9 MB), its layers compressed
  with `docker save | gzip -6` from 230.9 MB to 292.0 MB, which includes
  the etcd archive that stays in its `ADD` layer. The consumer sandbox
  (CON-1) uses the same image. Generator code that starts either binary in
  the compile sandbox fails SEC-10 like any undeclared program.

  - Test: `sandbox/test_apiserver_check.py`; workflow job `gate-selftest`
    (`fail-service-without-ports`)
  - Since: #154

- QA-11: Every custom resource in the first backend's compiled output
  whose kind a CRD shipped with the generator (QA-12) defines MUST be
  accepted on create with `dryRun=All` by the QA-10 kube-apiserver with
  the shipped CRDs installed. Each rejection is a finding, and so is a
  custom resource in a version its CRD does not serve.

  QA-7 validates custom resources against JSON Schemas taken from the
  CRDs' `openAPIV3Schema`. A JSON Schema validator does not evaluate what
  only the API server evaluates: CEL rules (`x-kubernetes-validations`),
  the uniqueness of `x-kubernetes-list-type` `set` and `map` lists, and
  the server's metadata checks. The schemas of 21 of the 28 listed
  versions that ship Kubernetes schemas carry 850 CEL rules QA-7 skips.
  Reviews of flux, crossplane and kyverno found output that passed QA-7
  and that the API server rejects. With the upstream CRDs installed in
  the prototype measured below, the server rejects three documents QA-7
  accepts: a HelmRelease that sets
  both `chart` and `chartRef` ("either chart or chartRef must be set"), a
  Crossplane Provider whose `package` names no registry ("must be a fully
  qualified image name") and a Composition in `Pipeline` mode without
  `pipeline`. A `helm.toolkit.fluxcd.io/v2beta1` HelmRelease, a version
  the CRD of helm-controller 1.6.5 no longer defines, gets only a
  `review:` line from QA-7.

  The check extends `sandbox/apiserver_check.py` and uses QA-10's server
  in the same container without network; `sandbox/gate-compile` mounts the
  `schemas` directory into it read-only. Discovery decides which kinds are
  built in before any CRD exists, as under QA-10. The check then creates
  every shipped CRD for real, waits until each is `Established` and
  discovery lists its served versions, and POSTs each custom resource of a
  kind and version a shipped CRD serves to its collection with
  `dryRun=All&fieldValidation=Strict`, creating its namespace first as
  QA-10 does. Strict field validation rejects unknown fields, as QA-7's
  closed schemas do. Transition rules, which compare with `oldSelf`, do
  not run on create; the immutable `compositeTypeRef` of a Composition is
  one.

  Each CRD is installed with `spec.conversion` set to `strategy: None`. A
  conversion webhook cannot run in the sandbox, and with `None` a custom
  resource in any served version is validated against the schema and
  rules of its own version. None of the 147 upstream CRDs measured below
  declares a webhook; KServe adds one to LLMInferenceService and
  LLMInferenceServiceConfig through patch files next to the CRDs, which
  are not CRDs and are not shipped.

  Validation in an operator's admission webhooks and controllers is not
  covered, for example CloudNativePG's validating webhook, cert-manager's
  webhook, Kyverno's admission controller and KubeVirt's virt-api.
  Running them would mean executing the operator next to submitted
  output, which QA-8 rejects for Terraform providers for the same reason.
  That stays with the author's own tests, such as the Kyverno CLI, and
  with the cluster.

  A document that is neither built in nor of a kind a shipped CRD defines
  is skipped and counted. That covers generators that ship no CRD, kinds
  of aggregated API servers such as IronCore's, which have no CRD, and
  documents no API server serves: Talos machine config (`v1alpha1`; a CRD
  group needs a dot), k3d's `Simple` and kind's `Cluster`. Each
  `apiVersion` with skipped documents gets one line `review: QA-11:
  <apiVersion>: no CRD, <n> documents skipped`, which puts the question
  whether a CRD is missing to the reviewer; a bump that drops a CRD the
  previous version shipped shows the same line. Requiring the CRD of every
  kind with a JSON Schema, with an opt-out such as `crds: none` and a
  reason in the group's `sources.yaml` entry, was considered; it moves the
  argument about exemptions into a field the gate has to validate.

  Decided in #170 (OQ-6): kinds without a shipped CRD are skipped with one
  `review:` line per `apiVersion`.

  A finding reads `QA-11: <file>: <kind> <name>: <message>`, with the
  server's message cut at 1000 characters as under QA-10; for a version
  the CRD does not serve, the message reads `<apiVersion> <kind> is not
  served by CRD <crd name>`. When the generator ships CRDs, the result
  line reads `QA-11: validated against <n> CRDs: <m> custom resources,
  <k> skipped`, with `<n>` the established CRDs. QA-10's line keeps
  counting every document of a kind that is not built in as skipped. The
  CRDs share their group's `sources.yaml` entry, so the "Built for" of
  CAT-15 does not change.

  Measured on 2026-10-13 on a 24-core workstation without gVisor, with a
  prototype of the check in the sandbox image (kube-apiserver v1.37.1),
  over the first backend's output of the 35 listed versions, each with the
  upstream CRDs of the kinds it ships JSON Schemas for. All 147 CRDs of 23
  generators were accepted, and each generator's set was established 0.2
  to 4.0 s after its first create (KServe's 11 CRDs took the 4.0 s). The
  server accepted all 302 custom
  resources. 114 documents of seven generators had no CRD (Talos 51,
  IronCore 17, KubeVirt and CDI 15, Linkerd 14, Loki 11, k3d 3, kind 3)
  and 57 were built in. A run of the check, container start included, took
  5.7 to 10.4 s (median 6.2 s) for the 23 versions with CRDs and 2.9 to
  4.5 s (median 3.6 s) for the 12 without. QA-10 and QA-11 share the
  server, so QA-11 adds the difference, 2.6 s at the median and 6.8 s for
  kserve.

  Measured again with the implementation on the same host and outputs,
  with the 147 CRDs as QA-12 lays them out (123 upstream files, 24 compact
  JSON) next to the generators' `sources.yaml`: all 147 were established
  and all 302 custom resources accepted, without a finding. A run of
  `sandbox/apiserver_check.py` as `sandbox/gate-compile` starts it took
  5.8 to 11.0 s (median 6.4 s), 2.4 to 8.0 s (median 3.1 s) more than the
  same version without CRD files; kserve's 11 CRDs make the 8.0 s. On the
  versions as they are, without CRD files, the run took a median 0.04 s
  longer than QA-10 alone, and its QA-10 lines did not change.

  On the `ubuntu-24.04` runner of #170, under gVisor, the `gate-selftest`
  step took 1630 s against 1614 s in the last run of #159. The 45 samples
  both runs share took a median 0.4 s less each, `fail-cr-cel` added
  38.4 s, and the unit tests of `sandbox/test_apiserver_check.py` took
  9.2 s instead of 2.4 s.

  The release build job repeats the gate compile, and QA-11 with it, for
  versions not yet published (CMP-4); published versions are not compiled
  again. The listed versions ship no CRD files, so QA-11 skips their
  custom resources until a later version brings them, and the measurement
  above shows that none of those custom resources would be rejected. Over
  the 35 versions measured above with their own `schemas` directories,
  the check found nothing and printed 58 `review: QA-11` lines for 30 of
  them. The versions `main` listed after that are bumps built from
  kadet-hub/generators 9166cb3, which has no CRD files; the 22 of them on
  `main` at cb64712 pass the whole gate compile of #170 with review lines
  of the same kind. No listed version is affected.

  Evaluating the CEL rules in the JSON Schemas within QA-7 with a Python
  CEL implementation was considered. It adds a dependency, lacks the
  Kubernetes CEL libraries (quantities, IP addresses, CIDRs, formats) and
  still misses list types, defaulting and the metadata checks, while the
  server that runs all of them is already in the image for QA-10.
  Building CRDs from the shipped JSON Schemas was considered too: scope,
  names and the other versions of a CRD are not in them, and QA-7's
  closing would have to be undone.

  - Test: `sandbox/test_apiserver_check.py`
    (`test_custom_resources_against_shipped_crds`); workflow job
    `gate-selftest` (`fail-cr-cel`)
  - Since: #170

- QA-12: Every file under `<group>/crds/` in the manifest's `schemas`
  directory MUST hold exactly one `apiextensions.k8s.io/v1`
  CustomResourceDefinition of `<group>`, named `<plural>.yaml` or
  `<plural>.json` after its `spec.names.plural`. Its group MUST have a
  `sources.yaml` entry and MUST NOT be one kube-apiserver serves without
  CRDs. A file that breaks this, or whose CRD the server rejects or does
  not establish within 60 seconds, is a finding, and QA-11 does not use it.

  The CRDs sit next to the JSON Schemas of their group, so one
  `sources.yaml` entry names software, version, source and licence for
  both, and the reviewer finds them where QA-7 already points. A flat
  `schemas/crds/` with files named `<plural>.<group>.yaml` would separate
  a CRD from the schemas and the `sources.yaml` entry of its group; a
  `crds/` directory at the generator root would need a new key in
  `policy/manifest.schema.json` and a second provenance file for the same
  upstream source.

  Decided in #170 (OQ-4): CRD files live in `schemas/<group>/crds/`.

  A file holds one CRD because upstream files often hold several, or other
  documents: Calico's `v3_projectcalico_org.yaml` holds every
  projectcalico.org CRD in 3.5 MB, Rook's `crds.yaml` every Rook CRD,
  Multus's `multus-daemonset-thick.yml` its DaemonSet too, and the VPA's
  file two CRDs. The file name follows from the CRD, so the reviewer and
  `tools/upstream.py` of kadet-hub/generators find each CRD without a
  mapping.

  `<plural>.yaml` is the upstream file byte for byte, when that file holds
  only this CRD and is at most 1 MiB (SEC-5). Otherwise `<plural>.json`
  holds the CRD document as compact JSON with keys in upstream order: the
  data are unchanged, the encoding is not. Of the 147 CRDs measured
  under QA-11, 123 are upstream files as they are and 24 need the JSON
  form, 17 because their file holds other documents and 7 because they
  exceed 1 MiB as YAML: Argo CD's ApplicationSet (1.39 MB), Tigera's
  Installation (1.55 MB), KServe's InferenceService, LLMInferenceService
  and LLMInferenceServiceConfig (1.96 to 2.75 MB) and Kyverno's
  ClusterPolicy and Policy (1.42 MB each). The largest as compact JSON is
  LLMInferenceService with 879 KB, which also stays below the 1.5 MiB
  request limit of the server's etcd. The 147 CRDs add 26.2 MB to the
  trees of the 23 generators, whose JSON Schemas take 27.2 MB; the most is
  prometheus-operator's 4.6 MB next to 4.3 MB of schemas.

  Always compact JSON would be one rule, but then no file can be compared
  with upstream by checksum or read in review. Dropping the `description`
  fields, 6.8 MB instead of 26.2 MB for the 147, changes the content for
  size alone, and the reproduction in kadet-hub/generators would have to
  repeat it. A `tree:large` exception (SEC-14) per file above 1 MiB lapses
  on every bump, a higher SEC-5 limit under `schemas/` loosens a scan rule
  for size, and neither handles files with several documents.

  Decided in #170 (OQ-5): the upstream file byte for byte when it holds
  only this CRD and fits 1 MiB, compact JSON otherwise.

  A CRD file copies a CRD document that exists as a YAML file at the
  group's `source`. KubeVirt's virt-operator assembles its CRDs in Go
  (`crds.go`) from the schemas in `validations_generated.go` (2.0 MB), CDI
  keeps its 12 CRDs as YAML in Go string literals (`crds_generated.go`),
  and Linkerd's are Helm templates in `charts/linkerd-crds`. These
  generators ship no CRDs, and their kinds, 29 of the 114 skipped
  documents measured under QA-11, stay with QA-7. Deriving CRDs
  mechanically, CDI's literals extracted or Linkerd's chart rendered with
  `helm template` at the tag and its default values, with the derivation
  named in the `sources.yaml` comment and reproduced by
  `tools/upstream.py`, is a later change in kadet-hub/generators; the gate
  treats a derived file like any other. KubeVirt has no such path short of
  running virt-operator.

  Decided in #170 (OQ-7): only CRD documents that exist as YAML files at
  the `source` for now.

  Only the CRDs of kinds the output uses need shipping, as with JSON
  Schemas: Crossplane's provider-upjet-aws 2.9.0 has 2131 CRD files with
  107 MB, of which the crossplane generator uses ProviderConfig and
  ClusterProviderConfig.

  The gate reads CRD files with the safe YAML loader, extended so that a
  plain `=` is a string, as `tools/upstream.py` does. Prometheus
  Operator's AlertmanagerConfig lists `=` among its matcher types, and
  PyYAML's safe loader reads it as the YAML 1.1 value key and fails.

  A CRD of a group the server serves before any CRD is installed, such as
  `rbac.authorization.k8s.io` or `apiextensions.k8s.io`, would let a
  generator add a version or kind to a built-in group, which the check
  would then treat as served.
  Groups under `k8s.io` that kube-apiserver does not serve, such as
  `gateway.networking.k8s.io` and `autoscaling.k8s.io`, are allowed; their
  upstream CRDs carry the `api-approved.kubernetes.io` annotation the
  server requires there.

  A file that breaks the layout is a finding that names the rule, with
  `<file>` its path in the `schemas` directory, for example `QA-12:
  example.com/crds/widget.yaml: not named example.com/crds/widgets.yaml or
  .json`. A CRD the pinned server rejects, for example for a CEL rule
  above the cost limit, is a finding `QA-12: <file>: <message>` with the
  server's message. A CRD whose names another shipped CRD already holds
  (`NamesAccepted` is `False`) is a finding at once, and one that is not
  `Established` 60 seconds after the CRDs were created is one then; both
  read `QA-12: <file>: not established within 60 s:` followed by the
  condition's message. The generator then ships a
  CRD the pinned server accepts, or none, which leaves its kinds to QA-7.
  All 147 measured CRDs were accepted by v1.37.1. CRDs in the compiled
  output are not installed; QA-10 dry-runs them as built-in documents, and
  no listed version emits one.

  The CRD files are part of the tree and pass the static scans, as the
  JSON Schemas do, whose descriptions they repeat. gitleaks 8.30.1 with
  `policy/gitleaks.toml` found nothing in the 147 CRDs as JSON, and none
  contains a string SEC-3 bans in non-Python files. The gate does not
  check the licence of schema files. A CRD file is a copy under the
  licence of its group's `sources.yaml` entry (Apache-2.0, MPL-2.0 for
  rabbitmq.com); for the JSON form the `sources.yaml` comment states the
  re-encoding, as it does today for JSON Schemas written without
  indentation.

  The gate does not compare a CRD file with upstream, as it does not for
  JSON Schemas: the reviewer checks the `sources.yaml` entry, and the
  reproduction of UPD-2 in kadet-hub/generators covers its own
  generators. An edited CRD only loosens or tightens the check of its own
  generator, as an edited JSON Schema does, and consumers do not apply it.
  Fetching upstream in the gate would put network into it. A
  maintainer-started workflow like `tf-schema-verify` (QA-9) that fetches
  each `source` at its ref and compares every CRD file as data follows
  once a generator from outside kadet-hub/generators ships CRDs.

  Decided in #170 (OQ-8): CRD files get the same trust as JSON Schemas.

  - Test: `sandbox/test_apiserver_check.py`
    (`test_crd_files_that_break_the_layout_are_findings`; the `=` loader
    and conversion `None` in `test_custom_resources_against_shipped_crds`)
  - Since: #170

  QA-11 and QA-12 need no change to `./check` in kadet-hub/generators,
  which runs `sandbox/gate-compile` from the registry's `main` (CHK-3).
  Follow-ups outside this repository:

  - kadet-hub/generators `tools/upstream.py` and its spec (UPD-2 to
    UPD-4): regenerate each `schemas/<group>/crds/` file from the source
    at the new release, trusted only if regenerating at the current ref
    reproduces the committed file byte for byte; a CRD missing at the new
    release becomes an issue. Go code and Helm templates stay not
    regenerable.
  - kadet-hub/generators: CRD files for the 23 generators whose sources
    hold CRD files, in their next versions.
  - kadet-hub/generator-template `AGENTS.md`: the "Schemas" rule names the
    CRD files, their location and their form.
