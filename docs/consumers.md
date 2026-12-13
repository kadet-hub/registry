# Using marketplace generators

A marketplace generator is an OCI artifact `ghcr.io/kadet-hub/<name>`. You
pin it by version and digest in your inventory and compile with the
reusable consumer workflow, which verifies what it fetches and runs Kapitan
in the gVisor sandbox the gate uses.

## Kapitan's `--fetch` is not enough

Kapitan 0.36.3 checks neither attestations nor digests when it fetches
dependencies, and runs generator code with your environment, your
credentials and network access. `kapitan compile --fetch` therefore gives no
integrity check and no sandbox. Use the workflow below, or perform its steps
yourself.

For a local compile, install Kapitan the way the sandbox does:

```sh
uv tool install --python 3.13 --with omegaconf==2.4.0.dev4 'kapitan[omegaconf,reclass-rs]==0.36.3'
```

Python 3.13 is the sandbox's version. Kapitan 0.36.3 requires
`regex<2025`, and regex 2024.11.6 has no wheel for Python 3.14, so uv
would build it from source there, which fails without a C compiler and
Python's headers (`fatal error: Python.h: No such file or directory`).

omegaconf 2.4.0 removed `ListMergeMode`, so without the pin the OmegaConf
backend fails with `ImportError: cannot import name 'ListMergeMode'`
(kapicorp/kapitan#1621). The `omegaconf` and `reclass-rs` extras do not
install `oras`, which Kapitan's `oci` dependencies need;
`kapitan compile --fetch` then stops with `The 'oras' package is required
for OCI dependencies`. Rather than adding the `oci` extra, fetch by digest
after verifying (see Verifying by hand) and compile without `--fetch`:

```sh
oras pull -o "$tmp" "ghcr.io/kadet-hub/<name>@sha256:<digest>"
mkdir -p lib/<name> && tar -xf "$tmp/<name>.tar" -C lib/<name> --no-same-owner
```

## Inventory

Copy the entry from the generator's page on the catalog, or take name,
version and digest from the index (see Verifying by hand):

```yaml
parameters:
  kapitan:
    dependencies:
      - type: oci
        source: ghcr.io/kadet-hub/<name>:<version>@sha256:<digest>
        output_path: lib/<name>
```

The digest decides what is fetched and verified. The tag must be the version
the index lists for that digest, otherwise the workflow fails; without a tag,
`ghcr.io/kadet-hub/<name>@sha256:<digest>` still works. Consumer workflow
commits before kadet-hub/registry#234 reject the tag with `source must be
<host>/<repository>@sha256:<digest>`, so move your workflow pin to a later
commit before you add tags.

## Workflow

```yaml
# .github/workflows/compile.yml
on: [pull_request]
permissions: {}
jobs:
  compile:
    permissions:
      contents: read
      packages: read
      attestations: read
    uses: kadet-hub/registry/.github/workflows/consumer.yml@<commit sha>
```

Pin the workflow by commit SHA; the scripts and the sandbox image it uses
belong to that commit. [CHANGELOG.md](../CHANGELOG.md) says what changes
when you move the pin and what you have to do, and each index release
repeats the sections added since the previous one. The workflow compiles the Kapitan project at the
repository root; a project in a subdirectory needs its own repository. The compiled output is uploaded as the artifact
`compiled`. Review it before you apply it.

The workflow reads the policy `.kapitan-sandbox.yaml` at the repository root
(schema: [`policy/consumer.schema.json`](../policy/consumer.schema.json)):

```yaml
index_serial: 12              # lowest index serial you accept
inventory_backend: omegaconf  # optional; default reclass
hosts:                        # dependency hosts you allow, per type
  oci: [ghcr.io]
  helm: [charts.example.org]
  git: [github.com]
  https: []
binaries: ["helm template"]   # programs your own inputs run
output_capabilities:          # output you accept, per path below the output dir
  "compiled/logging/*": [host-path]
```

It then:

1. runs `kapitan inventory` in the sandbox, because the inventory backend
   imports `inventory/resolvers.py`;
2. rejects dependencies the policy does not allow, and those without a pin:
   OCI without digest, helm without exact version, git without commit SHA;
3. fetches the dependencies outside the sandbox and verifies every
   marketplace artifact: attestation from the marketplace release workflow,
   listed under its name in an attested index with the version its tag
   names, not yanked, charts with the digest the index records;
4. compiles in the sandbox without network, with decoy credentials and a
   syscall trace that fails on any program not declared by the generators or
   your policy;
5. checks the output against the marketplace's output rules (privileged
   containers, `hostPath`, `cluster-admin` bindings, admission webhooks,
   Terraform provisioners and others; the list is under SEC-12 in the
   [spec](specs/gate-sandbox.md#sandbox-and-runtime-detection)) and fails on
   a match that `output_capabilities` does not accept for its path. `*`
   in a glob also matches `/`. Files the rules cannot parse are listed, not
   judged.

`.git` and `.kapitan` are not passed to Kapitan. Missing refs must exist
before the workflow runs; it compiles without `--reveal` and without ref
backend credentials.

When the index serial is higher than `index_serial`, the workflow passes and
reports it; raise `index_serial` in a reviewed commit. A lower serial fails,
so an old index cannot be replayed to you.

## Compile diff in pull requests

Two actions post what a pull request changes in `compiled/` as one comment
and edit it on every push. The first compiles the base and the merge commit
GitHub builds for the pull request, each as the workflow above does, and
uploads the diff. The second posts it from a separate workflow, because a
pull request from a fork gets a read-only token:

```yaml
# .github/workflows/compile-diff.yml
name: compile-diff
on: [pull_request]
permissions: {}
jobs:
  diff:
    runs-on: ubuntu-24.04
    permissions:
      contents: read
      packages: read
      attestations: read
    steps:
      - uses: kadet-hub/registry/.github/actions/compile-diff@<commit sha> # index-<serial>
        with:
          working-directory: .  # the directory with .kapitan-sandbox.yaml
          targets: "*"          # glob over target names
```

```yaml
# .github/workflows/compile-diff-comment.yml
name: compile-diff-comment
on:
  workflow_run: # zizmor: ignore[dangerous-triggers] runs nothing from the pull request
    workflows: [compile-diff]
    types: [completed]
permissions: {}
jobs:
  comment:
    runs-on: ubuntu-24.04
    permissions:
      pull-requests: write
      actions: read
    steps:
      - uses: kadet-hub/registry/.github/actions/compile-diff-comment@<commit sha> # index-<serial>
```

Pin both at the same commit; `index-<serial>` names the registry release at
that commit. GitHub runs the second workflow only from your default branch,
so comments start with the first pull request after it is merged. It checks
out nothing, finds the pull request through the API by head branch and
commit, and shows the artifact as escaped text in code blocks: a fork can
change the first workflow and upload anything under the artifact's name.

Both sides compile without `--reveal`, so the diff shows ref tags such as
`?{gpg:db/password:3f2a8c1e}`, and a changed secret shows up as a changed
hash. Each target's diff is cut to fit GitHub's limit of 65536 characters
per comment; the artifact `compile-diff` of the first workflow's run holds
all of it. A base without `.kapitan-sandbox.yaml` in the working directory
counts as empty. A repository gets one comment per pull request, so a
second project needs its own repository.

## GitLab CI

```yaml
# .gitlab-ci.yml
include:
  - remote: https://raw.githubusercontent.com/kadet-hub/registry/<commit sha>/sandbox/gitlab-ci.yml
    inputs:
      ref: <commit sha>
```

The job `kadet-hub-compile` runs the same steps against a `docker:dind`
service and uploads the artifact `compiled`. Set a CI variable `GH_TOKEN`,
masked, holding a GitHub token without permissions; `gh attestation
verify` needs it. GitLab-hosted runners cannot run gVisor, so the syscall
trace is missing there: undeclared programs and reads of the decoy
credentials are not detected, and `/out` is not `noexec`. Network
isolation, the read-only root, decoy values in the output and the output
rules still apply.

## Recipes

A recipe is a directory of Kapitan classes, published as
`ghcr.io/kadet-hub/recipes/<name>`, whose classes pin the generators they
use. Kapitan 0.36.3 loads the inventory before it fetches dependencies, so
a recipe cannot be fetched by the inventory that includes it. A missing
recipe stops `kapitan inventory` with `Class recipes.<name> not found`, and
a changed one compiles in its old version (kapicorp/kapitan#1638). Pin
recipes in a separate fetch inventory:

```yaml
# fetch/targets/recipes.yml
parameters:
  kapitan:
    dependencies:
      - type: oci
        source: ghcr.io/kadet-hub/recipes/<name>:<version>@sha256:<digest>
        output_path: inventory/classes/recipes/<name>
```

Take version and digest from the recipe's catalog page or from the index
(see Verifying a recipe by hand). A fetch target sets `dependencies` and
nothing else, and each dependency is a recipe at
`inventory/classes/recipes/<name>`. The workflow fails on anything else,
`kapitan.vars.target` included. The reclass backends also need a
`classes/` directory next to `targets/`, which may hold only a `.gitkeep`.

Your targets include the recipe as `recipes.<name>`. The recipe's README
lists its options. The index record lists under `required` the parameters
a target must set, with `secret: true` for those you set as a ref, and
under `backends` the inventory backends the recipe resolves on, so far
`omegaconf` only. Versions published before REC-18 have neither key.

```yaml
# inventory/targets/cert-manager.yml
classes:
  - recipes.cert-manager
parameters:
  namespace: cert-manager
  kapitan:
    vars:
      target: cert-manager
```

The README's section "Required parameters" names what a target has to set
and the characters a value may use where the recipe restricts them. The
Valkey password that open-webui writes into a Redis URL, for example,
allows letters and digits only. Kapitan's `random:str` also yields `-` and
`_`. `random:special:<length>:<characters>` draws from letters, digits and
exactly the characters given, so `?{<backend>:<path>||random:special:40:}`
yields 40 letters and digits.

Pin only the recipes your targets include. A recipe whose index record
lists `includes` brings those recipes along: the workflow adds each of
them at the version and digest the record lists. All recipes share
`inventory/classes/recipes/`, so two recipes that include the same recipe
at different digests cannot be used in one project.

The workflow accepts a pin of an included recipe at the digest the record
lists and fails on one at another digest. Fetch inventories written before
the workflow added included recipes have such pins. Delete them. Renovate
updates each pin on its own, so with the pin in place an update of the
parent to a version that includes another digest fails, and so does an
update of the included recipe alone.

### Recipes in the workflow

Name the fetch inventory in `.kapitan-sandbox.yaml`, as a path relative to
the repository root without `..`:

```yaml
fetch_inventory: fetch
```

Before its first step, the workflow then runs
`kapitan inventory --inventory-path fetch` in the sandbox and fails on any
entry of the fetch inventory that is not a recipe pin. It verifies each
recipe as it verifies a generator, against the index's `recipes` section:
attestation, listed under its name with the version its tag names, not
yanked. It adds the recipes each record lists under `includes`, and those
their records list in turn, and verifies them the same way. It then
unpacks each recipe into `inventory/classes/recipes/<name>`,
replacing what your checkout holds there, and continues with step 1. The
generators the recipes pin are dependencies of your inventory from then on
and go through steps 2 and 3 like your own. A recipe source in the main
inventory fails.

`hosts.oci` must allow `ghcr.io`. A recipe adds no binaries to the trace
policy. Its output capabilities are in the index record and on its catalog
page. cert-manager renders admission webhooks, so the target above needs:

```yaml
output_capabilities:
  "compiled/cert-manager/*": [admission-webhook]
```

The Renovate preset updates the recipe pins as well, see Updates with
Renovate.

### Compiling a recipe locally

```sh
kapitan compile --inventory-path fetch --force-fetch --output-path .
kapitan compile
```

The first command fetches the recipes into `inventory/classes/recipes/`
and then exits with status 1 and `No such file or directory:
.../compiled`, because the fetch target compiles nothing. Kapitan's `oci`
fetch needs the `oras` package, so add `--with oras` to the install
command above for it. `--force-fetch` writes a new version over the old one
and keeps the files the new version removed. Delete
`inventory/classes/recipes/<name>` before you change a pin.

Kapitan's fetch reads no index, so the first command fetches only the
recipes the fetch inventory pins. Pull the recipes they include by digest,
as Verifying a recipe by hand shows, before the second command.

The second command compiles your inventory without fetching. Pull the
generators the recipes pin by digest into `lib/<generator>` first, as shown
under Kapitan's `--fetch` is not enough.

The first command verifies nothing, and the second runs the generators
with your credentials. Verify each recipe and each generator by hand
before the second command.

### Verifying a recipe by hand

With the attested index from Verifying by hand in `index/index.json`:

```sh
gh attestation verify "oci://ghcr.io/kadet-hub/recipes/<name>@sha256:<digest>" --owner kadet-hub \
  --cert-identity https://github.com/kadet-hub/registry/.github/workflows/release.yml@refs/heads/main
jq --arg d sha256:<digest> '.recipes["<name>"] | to_entries[] | select(.value.digest == $d)
  | {version: .key, yanked: .value.yanked, includes: .value.includes, generators: .value.generators}' index/index.json
```

The output must name the version of your tag and `yanked: null`. No output
means the index does not list the digest under that name. Verify each
entry of `includes` the same way at its digest, and pull it as below for a
local compile. `generators` lists what the recipe and its included recipes
pin.
Verify each generator as Verifying by hand describes.

To use only what you verified, pull the recipe by digest in place of the
first command:

```sh
rm -rf inventory/classes/recipes/<name>
oras pull -o "$tmp" "ghcr.io/kadet-hub/recipes/<name>@sha256:<digest>"
mkdir -p inventory/classes/recipes/<name>
tar -xf "$tmp/<name>.tar" -C inventory/classes/recipes/<name> --no-same-owner
```

## Updates with Renovate

The preset [kadet-hub/renovate-config](https://github.com/kadet-hub/renovate-config)
finds tagged marketplace sources in `**/inventory/**/*.yml` and
`**/inventory/**/*.yaml`, so in an `inventory/` directory at the repository
root or in a nested Kapitan project, and opens a pull request per update
that changes tag and digest together. It does not merge on its own. From
kadet-hub/renovate-config#21 on it updates the recipe sources in
`**/fetch/**/*.yml` and `**/fetch/**/*.yaml` the same way, one pull request
per recipe. Such an update is complete while the fetch inventory pins no
included recipe.

```json
{
  "extends": ["github>kadet-hub/renovate-config"]
}
```

Renovate reads the tags on ghcr.io, not the index, so it can propose a
version that was yanked after its release. The workflow fails that pull
request because the index lists the version as yanked. Close it: Renovate
does not propose a closed version again, and a closed major update skips
that whole major line.

## Picking a version by what it is built for

Each version records the software and versions whose schemas its compiled
output was checked against. On the catalog, the generator page lists them
for every listed version, and the compatibility page for every listed
version of every generator. Both have a selector "I run <software>
<version>". When no listed version is built for exactly your version, it
shows the versions built for the nearest newer one and says that they were
not checked against yours.

Tools read the same records from `https://kadet-hub.org/catalog.json`, the
data the catalog is built from:

- `generators[].name`: the generator.
- `generators[].versions[]`: every version, newest first, with `version`,
  `digest`, `yanked` (the reason, or `null` while listed) and
  `compatibility`, a list of `software`, `version` and the schema `source`.
  Versions published before the record existed have no `compatibility`;
  the catalog shows them as "not recorded".
- `kinds`: the Kubernetes kinds of each generator's latest listed version,
  keyed by section and then by kind in lower case. A section is the API
  group, `core` for `v1` without a group, and the version for any other
  apiVersion without a group, such as `v1alpha1` for Talos machine config.
  Keys of `kinds` are therefore not always API groups. Each entry holds the
  kind's `name`, the generators whose fixture output renders it
  (`rendered`), those that only ship a schema for it (`schema`), its
  `versions` as apiVersion to generators, and `page`, true when the kind
  has its own page at `/kinds/<section>/<kind>/`.
- `sections`: the section names, split into `builtin` (served by
  kube-apiserver without CRDs) and `custom`.
- `recipes[]`: every recipe the index lists, with `name`, `description`
  and `versions[]`, newest first. A version has `version`, `digest`,
  `yanked`, `level` (the proof level its README states), `chart` (`repo`,
  `version` and `digest`, or `null` when the recipe is built from a
  release manifest, a Docker Compose file or an image) and `generators`.
  Each entry of `generators` is a generator version the recipe pins, with
  `name`, `version`, `digest` and `yanked`, the reason the index yanks that
  generator version, or `null`. The workflow rejects a yanked generator, so
  a recipe version that pins one fails although it is listed.

The listed certmanager versions built for cert-manager 1.21.2, one
`<version> <digest>` line each, newest first:

```sh
curl -fsSL https://kadet-hub.org/catalog.json | jq -r --arg name certmanager --arg software cert-manager --arg version 1.21.2 '
  .generators[] | select(.name == $name) | .versions[]
  | select(.yanked == null and any(.compatibility[]?; .software == $software and .version == $version))
  | "\(.version) \(.digest)"'
```

The generators that render a ConfigMap, one `<section> <generators>` line
per section:

```sh
curl -fsSL https://kadet-hub.org/catalog.json | jq -r --arg kind configmap '
  .kinds | to_entries[] | select(.value[$kind]) | "\(.key) \(.value[$kind].rendered | join(" "))"'
```

The listed versions of the cert-manager recipe that pin no yanked
generator, one `<version> <digest>` line each, newest first:

```sh
curl -fsSL https://kadet-hub.org/catalog.json | jq -r --arg name cert-manager '
  .recipes[] | select(.name == $name) | .versions[]
  | select(.yanked == null and all(.generators[]; .yanked == null))
  | "\(.version) \(.digest)"'
```

To have Renovate propose only versions built for your upstream line,
replace the preset's lookup for that generator with a custom datasource that
filters `catalog.json`. This configuration proposes certmanager versions
built for cert-manager 1.21.x:

```json
{
  "extends": ["github>kadet-hub/renovate-config"],
  "customDatasources": {
    "kadet-hub-certmanager": {
      "defaultRegistryUrlTemplate": "https://kadet-hub.org/catalog.json",
      "transformTemplates": [
        "{\"releases\": [generators[name = 'certmanager'].versions[$not(yanked) and compatibility[software = 'cert-manager' and $contains(version, /^1\\.21\\./)]].{\"version\": version, \"digest\": digest}]}"
      ]
    }
  },
  "customManagers": [
    {
      "customType": "regex",
      "managerFilePatterns": ["**/inventory/**/*.yml", "**/inventory/**/*.yaml"],
      "matchStrings": ["source:\\s*[\"']?(?<depName>ghcr\\.io/kadet-hub/certmanager):(?<currentValue>[0-9.]+)@(?<currentDigest>sha256:[0-9a-f]{64})"],
      "datasourceTemplate": "custom.kadet-hub-certmanager",
      "versioningTemplate": "semver"
    }
  ],
  "packageRules": [
    {"matchDatasources": ["docker"], "matchPackageNames": ["ghcr.io/kadet-hub/certmanager"], "enabled": false}
  ]
}
```

The package rule turns off the preset's lookup on ghcr.io for certmanager,
so only the filtered datasource proposes updates. Renovate takes the new
digest from `releases[].digest`, so a pull request changes tag and digest
together, as the preset's do. When you move to another cert-manager line,
change the filter.

`catalog.json` is not signed. GitHub Pages serves it, and whoever can change
the site or its domain can change it. That is acceptable for proposals: the
consumer workflow still verifies the digest against the attested index and
fails when the index does not list it or lists it as yanked (CON-2 in the
[spec](specs/consumers.md)). A recipe digest needs the same check against
the index's `recipes` (CON-5). Do not fetch what `catalog.json` names without
that check; the signed records are in `index.json` (see Verifying by hand).

## Verifying by hand

The genuine site is kadet-hub.org and the genuine artifacts are under
`ghcr.io/kadet-hub`. Check them by their attestation, not by the look of a
page: a copy of the site can wear the same look.

```sh
digest=$(oras resolve ghcr.io/kadet-hub/index:latest)
gh attestation verify "oci://ghcr.io/kadet-hub/index@$digest" --owner kadet-hub \
  --cert-identity https://github.com/kadet-hub/registry/.github/workflows/release.yml@refs/heads/main
oras pull -o index "ghcr.io/kadet-hub/index@$digest"
jq '.serial, .generators["<name>"]' index/index.json

gh attestation verify "oci://ghcr.io/kadet-hub/<name>@sha256:<digest>" --owner kadet-hub \
  --cert-identity https://github.com/kadet-hub/registry/.github/workflows/release.yml@refs/heads/main
```

Index serials published since kadet-hub/registry#249 are also GitHub
releases `index-<serial>` of the registry. The release's `index.json`
verifies against its Sigstore bundle with the same identity:

```sh
gh release download index-<serial> --repo kadet-hub/registry --pattern 'index.json*'
gh attestation verify index.json --bundle index.json.sigstore.json --owner kadet-hub \
  --cert-identity https://github.com/kadet-hub/registry/.github/workflows/release.yml@refs/heads/main
jq .serial index.json
```

`gh attestation verify` prints its result only on a terminal; in a script
or CI it is silent and only the exit status tells pass from fail. Add
`--format json` to see what was verified. Without `--predicate-type` it
checks the SLSA provenance only. Versions published since
kadet-hub/registry#47 also carry an SBOM, and those since #226 that follow
an earlier listed version an output diff:

```sh
for type in https://spdx.dev/Document/v2.3 https://kadet-hub.org/output-diff/v1; do
  gh attestation verify "oci://ghcr.io/kadet-hub/<name>@sha256:<digest>" --owner kadet-hub \
    --predicate-type "$type" \
    --cert-identity https://github.com/kadet-hub/registry/.github/workflows/release.yml@refs/heads/main
done
```

`index.json.intoto.jsonl` holds the same signed provenance in the in-toto
bundle format, without the certificate; verify with the Sigstore bundle.

Tags such as `1.2.0` and `index-<serial>` are a convenience; organization
owners can move them.
Only the digest, checked against the attested index, identifies what the
gate scanned.

## Mirrored images

The release workflow copies a few third-party images into
`ghcr.io/kadet-hub/mirror/<name>`, because upstream keeps no stable tag.
kadet-hub does not modify or rebuild them. A mirror tag is the image's
source commit and its digest is the upstream digest. The run summary of the
release run that pushed a tag records the upstream reference and digest
and the source links for that tag.

`ghcr.io/kadet-hub/mirror/kubevirt-csi-driver` copies
`quay.io/kubevirt/kubevirt-csi-driver:latest`. The first mirrored tag is
`3a1a099330045754011803e3d53cd8276ff21723` at
`sha256:44c98353e6137455d6a393ad13e04f60e10ee49fdcd00cf078f7f7084714f409`.
Each tag is a commit of
[kubevirt/csi-driver](https://github.com/kubevirt/csi-driver), taken from
the image label `multi.GIT_SHA`, so its source is
`https://github.com/kubevirt/csi-driver/tree/<tag>`. The base image is
CentOS Stream 9, whose packages are partly GPLv2. Their source RPMs are
published by CentOS in the
[BaseOS](https://mirror.stream.centos.org/9-stream/BaseOS/source/tree/Packages/)
and
[AppStream](https://mirror.stream.centos.org/9-stream/AppStream/source/tree/Packages/)
source trees.

## What a listing covers

The marketplace is offered free of charge, as is and on a best-effort basis
by volunteers. Using a generator is at your own risk; review the compiled
output before you apply it ([terms](../TERMS.md#no-warranty)).

A listed version passed the gate: secret, malware and code scans of the
generator tree, a fixture compile in the gVisor sandbox with a syscall trace
and decoy credentials, and a maintainer's review. The artifact contains
exactly the scanned tree, plus the source repository's root `LICENSE` when
the tree has none, and its attestation ties the digest to the marketplace
release workflow on `main`.

A listing does not show that the generator is harmless in your project. The
[threat model](specs/marketplace.md#threat-model) and the
[residual risks](specs/marketplace.md#residual-risk) describe the limits; the
ones that matter most when you consume:

- Code that acts only on values from your inventory, or only when it does
  not detect the gate's sandbox, stays inert in the gate. The consumer
  sandbox bounds what it can reach, not what it writes into your output.
- Output can be harmful in your cluster or account while being valid, and
  within the capabilities a generator declares. Review the compiled output.
- One maintainer account controls the marketplace; its compromise produces
  correctly attested artifacts.
- The sandbox runs only in the workflow. A local `kapitan compile` of the
  same project runs the generator with your credentials.

Which checks are implemented is recorded per requirement (`Since:`) in the
[spec](specs/marketplace.md).
