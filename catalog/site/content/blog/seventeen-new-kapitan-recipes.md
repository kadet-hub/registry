---
title: "Seventeen new Kapitan recipes for monitoring, logs and AI tools"
date: 2026-12-28
topics: [kapitan, operators]
tools: [Prometheus, Grafana, ExternalSecrets]
description: "Seventeen new Kapitan recipes joined the kadet-hub catalog between 14 and 18 December 2026, for monitoring, logs, secrets and AI tools."
---

Between 14 and 18 December 2026 the [kadet-hub catalog](/recipes/) registered seventeen new app recipes, each as version 1.0.0. Ten of them make up a monitoring and logging stack, from Prometheus down to the SMART data of a node's disks. The other seven are the External Secrets Operator, ClickHouse, DefectDojo, Open Archiver and three AI tools: Lens, Headroom and speaches. The table below names each one with the pull request that registered it.

You render any of them into Kubernetes manifests with two commands and no cluster. I did that with cadvisor on 28 December 2026, and the commands and their output are further down.

## What a recipe is

[Kapitan](https://kapitan.dev/) compiles Kubernetes manifests from a YAML inventory. It writes files, and you apply them yourself. Nothing of it runs in the cluster.

A recipe is one third-party app as a set of Kapitan inventory classes. The [recipes repository](https://github.com/kadet-hub/recipes) rebuilds each app from its Helm chart or Docker Compose file, or designs it on the project's image where the project ships neither. Your own file, the target, includes the recipe as a class and sets a namespace. Anything the recipe sets can be overridden there, which makes the target the counterpart of a chart's `values.yaml` without the limit of what a template exposes.

Every recipe carries a proof level. At `deploys` the repository's CI installs the recipe on a [kind](https://kind.sigs.k8s.io/) cluster and runs a smoke test. All seventeen are at `deploys`. Each recipe is published as an OCI artifact on ghcr.io, and a target pins it by version and digest.

## The seventeen recipes

App and chart versions are those of each recipe's README at the tag the registry pins, read on 28 December 2026. The last column links the registry pull request that registered version 1.0.0 and gives its merge date.

| Recipe | What it deploys | Worth knowing | Registered |
|---|---|---|---|
| [cadvisor](/recipes/cadvisor/) | cAdvisor 0.61.1 as a DaemonSet with a Service on port 8080. It serves the memory metrics of every container on its node. | The pod mounts the node's `/`, `/sys` and `/run/containerd`, so the namespace needs the Pod Security level `privileged`. | [#799](https://github.com/kadet-hub/registry/pull/799), 18 Dec |
| [kube-state-metrics](/recipes/kube-state-metrics/) | kube-state-metrics 2.20.0 from the prometheus-community chart 9.1.0: one Deployment, a Service on port 8080 and its RBAC. | The ClusterRole lets the pod list and watch 28 kinds, Secrets among them. | [#803](https://github.com/kadet-hub/registry/pull/803), 18 Dec |
| [kube-prometheus-stack](/recipes/kube-prometheus-stack/) | Prometheus Operator v0.95.2 with one Prometheus v3.16.0 and one Alertmanager v0.35.1, derived from the chart kube-prometheus-stack 94.4.2. | The chart's subcharts, default rules and Grafana dashboards are off. The CRDs are a recipe of their own, see below. | [#808](https://github.com/kadet-hub/registry/pull/808), 18 Dec |
| [node-exporter](/recipes/node-exporter/) | The Prometheus node exporter 1.13.1 as a DaemonSet on every node's host network, from the chart prometheus-node-exporter 6.0.0. | It listens on port 9100 of every node's address and needs a `privileged` namespace. | [#789](https://github.com/kadet-hub/registry/pull/789), 14 Dec |
| [smartctl-exporter](/recipes/smartctl-exporter/) | The Prometheus smartctl exporter 0.15.0 as a privileged DaemonSet that reports the SMART data of every node's disks, from the chart 0.19.2. | `--smartctl.powermode-check=standby` skips a disk in standby, so a scrape does not spin it up. | [#788](https://github.com/kadet-hub/registry/pull/788), 14 Dec |
| [fritz-exporter](/recipes/fritz-exporter/) | fritz_exporter 4.0.3, a Prometheus exporter for Fritz!Box routers and repeaters: one Deployment, a Service on port 9787 and a Secret with the config file. | The config file has to set `listen_address: 0.0.0.0`, or the exporter listens on 127.0.0.1 only and the Service gets no answer. | [#786](https://github.com/kadet-hub/registry/pull/786), 14 Dec |
| [opnsense-exporter](/recipes/opnsense-exporter/) | opnsense-exporter 0.0.22, a Prometheus exporter for the API of an OPNsense firewall, rebuilt from the Docker Compose example in the project's README. | Each scrape calls the firewall's API once per enabled collector, so the scrape interval sets the load on the API. | [#787](https://github.com/kadet-hub/registry/pull/787), 14 Dec |
| [loki](/recipes/loki/) | Loki 3.7.11 in Monolithic mode, one StatefulSet with chunks and index on a claim, from the grafana-community chart 21.6.5. | `auth_enabled` is `true`, so a client sends its tenant in the header `X-Scope-OrgID`. No retention is configured. | [#801](https://github.com/kadet-hub/registry/pull/801), 18 Dec |
| [alloy](/recipes/alloy/) | Grafana Alloy 1.22.0 as one Deployment that receives syslog on port 1514 over TCP and UDP, from the grafana chart alloy 1.16.0. | It pushes to the Service `loki` in the same namespace with the tenant `fake`. | [#802](https://github.com/kadet-hub/registry/pull/802), 18 Dec |
| [grafana](/recipes/grafana/) | Grafana 13.3.2 without sidecars, data sources and dashboards provisioned from files, from the chart grafana 14.7.1. | The class `recipes.grafana.oidc` adds single sign-on over OpenID Connect next to the local admin. | [#800](https://github.com/kadet-hub/registry/pull/800), 18 Dec |
| [external-secrets](/recipes/external-secrets/) | The External Secrets Operator 2.15.0 with its validating webhook, cert controller and RBAC, from the project's chart 2.15.0. | The class `recipes.external-secrets.crds` adds the 25 CRDs. The recipe renders no SecretStore and no ExternalSecret. | [#768](https://github.com/kadet-hub/registry/pull/768), 14 Dec |
| [clickhouse](/recipes/clickhouse/) | ClickHouse 26.9.6.6 as one StatefulSet with a claim, a Service on 8123 and 9000, a ConfigMap and a Secret. Designed on the project's image. | A target has to set the user, the database and the password. The pod passes Pod Security `restricted`. | [#785](https://github.com/kadet-hub/registry/pull/785), 14 Dec |
| [lens](/recipes/lens/) | Lens 0.5.0, a service that records AI agent traces and the calls of a LiteLLM gateway, from Lens's own Helm chart. | It includes the `clickhouse` recipe for storage in place of the ClickHouse the chart bundles. | [#793](https://github.com/kadet-hub/registry/pull/793), 14 Dec |
| [headroom](/recipes/headroom/) | Headroom 0.43.1, a proxy that compresses tool outputs, logs and files of an LLM request before they reach the model. Designed on the project's image. | `applications.headroom.proxy_token` is required. Headroom refuses to start on `--host 0.0.0.0` without a token. | [#790](https://github.com/kadet-hub/registry/pull/790), 14 Dec |
| [speaches](/recipes/speaches/) | speaches 0.9.0-rc.3, an OpenAI-compatible server for text to speech and speech to text on the CPU, from its Docker Compose file. | speaches has no authentication unless `API_KEY` is set, and the recipe renders no Secret. | [#791](https://github.com/kadet-hub/registry/pull/791), 14 Dec |
| [open-archiver](/recipes/open-archiver/) | Open Archiver 0.6.2, a self-hosted email archive with full-text search, from its Docker Compose file, with Meilisearch and Apache Tika as components. | PostgreSQL and Valkey come from the included recipes `postgresql` and `valkey`. `postgresql` requires `cnpg` in a target of its own. | [#792](https://github.com/kadet-hub/registry/pull/792), 14 Dec |
| [defectdojo](/recipes/defectdojo/) | DefectDojo 3.5.400, a vulnerability management platform that imports scanner reports, from DefectDojo's Helm chart 1.9.74. | It includes `postgresql` and `valkey`. The Valkey password goes into a `redis://` URL without encoding, so letters and digits only. | [#781](https://github.com/kadet-hub/registry/pull/781), 14 Dec |

**kube-prometheus-stack needs a companion.** The ten CRDs of Prometheus Operator v0.95.2 are the recipe [kube-prometheus-stack-crds](/recipes/kube-prometheus-stack-crds/), registered the same day in [#798](https://github.com/kadet-hub/registry/pull/798). It is installed once per cluster before the stack. Its proof level is `renders`, since CRDs alone deploy nothing to smoke test. With it the week had eighteen registrations for seventeen apps.

**Two recipes have moved since.** [open-archiver](/recipes/open-archiver/) and [defectdojo](/recipes/defectdojo/) stand at 1.0.1 since 24 December 2026, through [#828](https://github.com/kadet-hub/registry/pull/828) and [#826](https://github.com/kadet-hub/registry/pull/826). The other fifteen are still at 1.0.0.

## Which namespaces need `privileged`

Three of the monitoring recipes read the node itself and say so in their READMEs. cadvisor, node-exporter and smartctl-exporter need a namespace at the Pod Security level `privileged`, because `baseline` forbids their `hostPath` volumes, host namespaces or privileged container. The cadvisor README adds that its read-only mount of `/run/containerd` does not keep the pod from using containerd's API, which controls every container of the node. Put these three into a namespace of their own.

Open Archiver and its Meilisearch run as root and need `baseline`. The READMEs of kube-state-metrics, loki, fritz-exporter, opnsense-exporter, clickhouse, lens, headroom and speaches state that their pods pass `restricted`.

## Render one: cadvisor, two commands

You need [uv](https://docs.astral.sh/uv/). The [quickstart](/quickstart/) installs Kapitan 0.36.3 with the pins the recipes were tested with:

```sh
uv tool install --python 3.13 --with omegaconf==2.4.0.dev4 --with oras 'kapitan[omegaconf,reclass-rs]==0.36.3'
```

A project is three files. `.kapitan` selects the inventory backend the recipes resolve on:

```yaml
global:
  inventory-backend: omegaconf
```

`fetch/targets/recipes.yml` pins the recipe by version and digest. The entry is the one the [cadvisor page](/recipes/cadvisor/) shows for 1.0.0:

```yaml
parameters:
  kapitan:
    dependencies:
      - type: oci
        source: ghcr.io/kadet-hub/recipes/cadvisor:1.0.0@sha256:aa2b56cb1f35e50c749e393f5ba18a3fae43b5dee5540116e825959d877658ac
        output_path: inventory/classes/recipes/cadvisor
```

`inventory/targets/cadvisor.yml` is the target:

```yaml
classes:
  - recipes.cadvisor
parameters:
  namespace: cadvisor
  kapitan:
    vars:
      target: cadvisor
```

The first command fetches the recipe:

```sh
kapitan compile --inventory-path fetch --fetch --output-path .
```

It prints `Fetched dependencies` and then exits with status 1 and `No such file or directory: '.../compiled'`. The recipe page announces that exit, because the fetch target compiles nothing. The second command fetches the generator the recipe pins and compiles:

```sh
kapitan compile --fetch
```

Its last lines here were:

```
Dependency ghcr.io/kadet-hub/kubernetes:1.18.0@sha256:24f4056c6ea9c4566223834d47d0ddb952564ed4a1b53f930059322b3ec2b4f5: saved to lib/kubernetes
Fetched dependencies (3.14s)
Compiled cadvisor (0.02s)
Compiled 1 targets in 0.47s
```

The result is two files, `compiled/cadvisor/manifests/cadvisor/cadvisor-ds.yml` with the DaemonSet and `cadvisor-svc.yml` with the Service.

Kapitan's `--fetch` checks neither the digest nor the attestation. The recipe page has the `gh attestation verify` command for its digest, and the quickstart explains what that check covers.

Nine of the seventeen list no required parameter in their `recipe.yaml`: cadvisor, kube-state-metrics, kube-prometheus-stack, node-exporter, smartctl-exporter, loki, alloy, external-secrets and speaches. The other eight stop the compile with `Interpolation key '<key>' not found` until the target sets what the recipe's `recipe.yaml` lists as required, mostly passwords and tokens as refs.

## Try without installing anything

If you have Docker or Podman and not yet Kapitan, [kadet-hub.org/try/](/try/) renders a recipe with one container command. It uses the uptime-kuma recipe, which is older than this batch, and shows the same mechanism: an input file goes in, manifests come out, and one changed value changes one line.

## Sources

Read 2026-12-28.

1. The registry pull requests linked above, plus
   [#798](https://github.com/kadet-hub/registry/pull/798),
   [#826](https://github.com/kadet-hub/registry/pull/826) and
   [#828](https://github.com/kadet-hub/registry/pull/828). Claims: the
   registrations, their merge dates and the two 1.0.1 updates.
2. [`recipes/` in kadet-hub/registry](https://github.com/kadet-hub/registry/tree/e176f5460962019b13291019575a580a0c2e69e6/recipes).
   Claims: the version and tag the catalog pins for each recipe.
3. `README.md` and `recipe.yaml` of each recipe in
   [kadet-hub/recipes](https://github.com/kadet-hub/recipes), at the tag
   the registry pins. Claims: app and chart versions, ports, the 28 kinds,
   the 25 and ten CRDs, Pod Security levels, proof levels and required
   parameters.
4. The recipe pages under [/recipes/](/recipes/). Claims: the latest
   version of each recipe, and the cadvisor digest and commands.
5. The [quickstart](/quickstart/) and [/try/](/try/). Claims: the install
   command and the uptime-kuma demo.
6. My own runs on 2026-12-28, Linux x86_64, Kapitan 0.36.3 on Python 3.13
   through uv 0.13.9. Claims: the cadvisor output above, and that nine of
   the seventeen compile with no parameter set while the other eight stop
   on a missing key.
