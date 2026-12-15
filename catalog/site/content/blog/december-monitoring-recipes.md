---
title: "Six monitoring recipes merged in December"
date: 2026-12-15
description: "Between 6 and 11 December the recipes repository merged six recipes that cover the parts of a monitoring stack: cadvisor, kube-state-metrics, kube-prometheus-stack with its CRDs, alloy and grafana."
---

Between 6 and 11 December the [recipes](https://github.com/kadet-hub/recipes)
repository merged six recipes that cover the parts of a monitoring stack:
[cadvisor](https://github.com/kadet-hub/recipes/pull/208),
[kube-state-metrics](https://github.com/kadet-hub/recipes/pull/205),
[kube-prometheus-stack](https://github.com/kadet-hub/recipes/pull/222) with
[its CRDs](https://github.com/kadet-hub/recipes/pull/221),
[alloy](https://github.com/kadet-hub/recipes/pull/217) and
[grafana](https://github.com/kadet-hub/recipes/pull/234).

A recipe is Kapitan inventory for one application, rebuilt from its Helm
chart, its Docker Compose file or its image [1]. The CI proves the rebuild: at
proof level `renders` the objects and permissions have to match what
`helm template` produces, and at `deploys` the CI also installs the recipe on
kind and runs its smoke test [11]. The CRD recipe is at `renders`, the other
five at `deploys` [2][3][4][5][6][7].

## cadvisor

cAdvisor 0.61.1 as a DaemonSet that serves the memory metrics of every
container on its node, labelled with pod, namespace and container, and a
Service on port 8080 whose endpoints are the pods on every node [2].
google/cadvisor ships a Kustomize base that still runs 0.54.0 at its newest
tag, so the recipe is designed on the image and follows the base where the
image leaves the choice open [2].

The pod runs as root and mounts the node's `/`, `/sys` and `/run/containerd`
read-only. Pod Security `baseline` forbids `hostPath` volumes, so the
namespace has to sit at the level `privileged`. The recipe enables `memory`
and nothing else. A target that wants `disk` or `diskIO` adds the `/dev/disk`
mount the base uses, and only `memory` is proven [2].

## kube-state-metrics

kube-state-metrics 2.20.0, rendered from the prometheus-community chart
`kube-state-metrics` 9.1.0 with its default values, serving the state of the
cluster's objects as metrics on port 8080 [3]. The image is built with
client-go 0.36, and the proof deploys the recipe on Kubernetes 1.35, 1.36 and
1.37 [3]. Auto-sharding as a StatefulSet, one Role per namespace in place of
the ClusterRole, and extra manifests are off and not part of the recipe [3].

A ServiceMonitor or a ScrapeConfig for kube-state-metrics needs the CRDs of
the Prometheus Operator, which `check` does not install [3].

## kube-prometheus-stack, and its CRDs

Prometheus Operator with one Prometheus and one Alertmanager, their Services,
ServiceMonitors and RBAC, rebuilt from the prometheus-community chart
kube-prometheus-stack 94.4.2, which runs Prometheus Operator v0.95.2,
Prometheus v3.16.0 and Alertmanager v0.35.1 [4]. The recipe follows the values
file the proof uses, so the chart's subcharts, its default rules, its Grafana
dashboards, the admission webhooks and the ServiceMonitors of the cluster's
components are off [4]. Two of those choices show up on a cluster coming from
a Helm install: kube-state-metrics and prometheus-node-exporter do not arrive
as subcharts, and the Grafana subchart is off, while the recipe `grafana`
below renders Grafana without the sidecars the chart loads dashboards and
data sources through [4].

The ten CRDs are a recipe of their own: ServiceMonitor, PodMonitor, Probe,
ScrapeConfig, PrometheusRule, Prometheus, PrometheusAgent, Alertmanager,
AlertmanagerConfig and ThanosRuler, from Prometheus Operator v0.95.2 [5].
Their recipe copies one file per CRD out of the chart and compares the ten
against the chart's own [5]. CRDs are cluster-scoped, so you install it once
per cluster, in a target of its own, before kube-prometheus-stack, which
lists it under `Requires:` [5].

## alloy

Grafana Alloy 1.22.0, rebuilt from the grafana chart `alloy` 1.16.0, as one
Deployment that receives syslog on port 1514 over TCP and UDP and pushes it to
Loki [6]. The chart's default is a DaemonSet, and the values file the recipe
follows turns it into a Deployment [6]. The configuration posts to
`http://loki:3100/loki/api/v1/push`, which is the Service `loki` in the same
namespace, and puts the tenant `fake` in the `X-Scope-OrgID` header. The
Grafana data source that reads those logs has to send the same header [6]. The
chart's `PodLogs` CRD and its RBAC are not rendered [6]. The smoke test starts
a Loki 3.7.11 pod under the Service name `loki`, sends one RFC 5424 message
over TCP and one over UDP to port 1514 of the Service `alloy`, and finds both
in Loki under `job="syslog"` for the tenant `fake` [6]. Loki itself is not
part of the recipe.

## grafana

Grafana 13.3.2 from the grafana-community chart 14.7.1, without sidecars.
Data sources and dashboards are provisioned from files, and the option `oidc`
turns on single sign-on over OpenID Connect next to the local admin [7]. The
option needs the client Grafana has at the provider and the provider's
endpoints: `client_id` and `client_secret`, `auth_url`, `token_url`, `api_url`
and the `root_url` users open Grafana at [7]. The admin password stays valid
next to single sign-on, as the login for when the provider is down [7].

The recipe renders no sidecars. Persistence, the Ingress, the image renderer,
LDAP, SMTP and more than one replica are off in the chart's defaults and are
not part of the recipe either. Grafana keeps its SQLite database in an
emptyDir, so users, preferences and dashboards saved in the UI are lost when
the pod is replaced. Data sources and dashboards from files come back [7].

## What the recipes need to run

They need Kapitan 0.36.3 on the omegaconf backend, plus `oras` for the
generator that each recipe pins as an `oci` dependency. The repository
README's own command:

```sh
uv run --with 'kapitan[omegaconf,reclass-rs]==0.36.3' --with omegaconf==2.4.0.dev4 --with oras kapitan
```

omegaconf stays at 2.4.0.dev4 because later releases removed `ListMergeMode`
(kapicorp/kapitan#1621), and reclass and reclass-rs do not resolve the
recipes, which use omegaconf's interpolations and resolvers [1]. Each
recipe's `recipe.yaml` names omegaconf as the backend it resolves on [8].

Fetching needs two commands:

```sh
kapitan compile --inventory-path fetch --force-fetch --output-path .
kapitan compile --fetch
```

The first fetches the recipes and exits with status 1 and `No such file or
directory: .../compiled`, because the fetch target compiles nothing. Two
commands are needed because Kapitan loads the inventory before it fetches, so
a class cannot be fetched by the inventory that uses it
(kapicorp/kapitan#1638) [1].

Then, per recipe:

| Recipe | Renders with | Needs |
|---|---|---|
| cadvisor | `kubernetes` generator 1.16.0 | namespace at Pod Security `privileged` |
| kube-state-metrics | `kubernetes` generator 1.16.0 | nothing, and the Prometheus Operator CRDs for a ServiceMonitor |
| kube-prometheus-stack | `kubernetes` 1.16.0, `prometheus-operator` 1.1.7 | `kube-prometheus-stack-crds` first, once per cluster |
| kube-prometheus-stack-crds | files copied from the chart | a target of its own |
| alloy | `kubernetes` generator 1.16.0 | a Loki at the Service `loki` in the same namespace |
| grafana | `kubernetes` generator 1.16.0 | for `oidc`, a client at the OpenID Connect provider |
| gitlab | `kubernetes` generator 1.16.0 | `cnpg`, then `postgresql` and `valkey` |

The generator versions are what each recipe README's own line says, and each
recipe pins its generator by digest in its `init.yml`:
`ghcr.io/kadet-hub/kubernetes:1.16.0` in every row above but the CRD recipe,
with `prometheus-operator:1.1.7` added for kube-prometheus-stack [1][14]. The
CRD recipe pins no generator, because it copies files [5][14].

kadet-hub.org lists each recipe with a version, and none of the six has a
version tag yet. Read the recipe's README in the repository, and use the
README's way of fetching a commit of `main` that is not released yet: a `git`
dependency with `ref` set to the full SHA, `subdir` to the recipe, and the
`output_path` the versioned fetch uses [1][11].

## Also merged in the window

[gitlab](https://github.com/kadet-hub/recipes/pull/198), merged 11 December,
is the window's other recipe and is not a monitoring recipe. GitLab CE 19.5.5
in sameersbn's image, rebuilt from that project's Docker Compose file, with
the included recipes `postgresql` and `valkey` for the database and for the
cache, sessions and job queues [9]. `postgresql` requires `cnpg`, so `cnpg`
goes in first, in a target of its own. The image is built for linux/amd64
only, and the pod needs the namespace at Pod Security `baseline` because
nginx, sshd and cron stay root while GitLab drops to the user `git` [9].

Two releases of the `kubernetes` generator landed on 6 December,
[kubernetes-v1.17.0](https://github.com/kadet-hub/generators/releases/tag/kubernetes-v1.17.0)
and
[kubernetes-v1.18.0](https://github.com/kadet-hub/generators/releases/tag/kubernetes-v1.18.0),
tagged in the same minute [12]. The registry shipped both the same day, as
[index-149](https://github.com/kadet-hub/registry/releases/tag/index-149) and
[index-150](https://github.com/kadet-hub/registry/releases/tag/index-150),
whose tags are the merge commits of registry#752 and registry#753 [13]. Each
pull request changes one file, `generators/kubernetes.yaml`, where the
generator's tag and its commit move together: `kubernetes-v1.16.0` to
`kubernetes-v1.17.0`, then to `kubernetes-v1.18.0`. The generator is named
`kubernetes`, and these are its versions, pinned by tag and commit. The
changelog's own note applies to both releases: output is unchanged for
inventories without the new keys [12]. None of the recipe READMEs here names
`webhook_labels`, `workload_name` or an `env_from` item with `optional`, and
each recipe pins its generator by digest, so nothing changes for them until
that pin moves [1][2][3][4][6][7][9].

## Sources

Read 2026-12-13 through Firecrawl.

1. `README.md` of kadet-hub/recipes on `main`.
   <https://github.com/kadet-hub/recipes/blob/main/README.md>
   > Third-party Kubernetes applications rebuilt from their Helm charts or
   > Docker Compose files, or designed on the project's image where it ships
   > neither, as Kapitan inventory classes for the kadet-hub generators.
   > These steps were tested with Kapitan 0.36.3 and the omegaconf backend
   > ... `uv run --with 'kapitan[omegaconf,reclass-rs]==0.36.3' --with
   > omegaconf==2.4.0.dev4 --with oras kapitan`
   > omegaconf stays on 2.4.0.dev4 because later releases removed
   > `ListMergeMode` (kapicorp/kapitan#1621). `oras` is needed for the
   > generator the recipe pins as an `oci` dependency.
   > reclass and reclass-rs do not resolve the recipes, which use omegaconf's
   > interpolations and resolvers
   > `kapitan compile --inventory-path fetch --force-fetch --output-path .`
   > `kapitan compile --fetch`
   > The first command fetches the recipes into `inventory/classes/recipes/`
   > and then exits with status 1 and `No such file or directory:
   > .../compiled`, because the fetch target compiles nothing.
   > Two commands are needed because Kapitan loads the inventory before it
   > fetches, so a class cannot be fetched by the inventory that uses it
   > (kapicorp/kapitan#1638).
   > The recipe's `init.yml` pins it as
   > `ghcr.io/kadet-hub/<generator>:<version>@sha256:<digest>`
   > A commit of `main` that is not released yet can be fetched as a `git`
   > dependency with `ref` set to its full SHA, `subdir` to the recipe and the
   > same `output_path`.
2. `cadvisor/README.md`.
   <https://github.com/kadet-hub/recipes/blob/main/cadvisor/README.md>
   > cAdvisor 0.61.1 as a DaemonSet that serves the memory metrics of every
   > container on its node, labelled with pod, namespace and container,
   > designed in kadet-hub on cAdvisor's image and rendered by the kadet-hub
   > `kubernetes` generator 1.16.0.
   > The recipe renders the DaemonSet `cadvisor` and the Service `cadvisor` on
   > port 8080, whose endpoints are the pods on every node.
   > at the tag v0.61.1 the base still runs 0.54.0. The recipe is therefore
   > designed on the image and follows the base where the image leaves a
   > choice open
   > The pod runs as root and mounts the node's `/`, `/sys` and
   > `/run/containerd` read-only. Pod Security `baseline` forbids `hostPath`
   > volumes, so the namespace needs the level `privileged`.
   > The base also mounts `/dev/disk` for the device names of disk metrics. A
   > target that enables `disk` or `diskIO` adds it through
   > `components.cadvisor.volumes` and `components.cadvisor.volume_mounts`.
   > Only `memory` is proven.
   > Level: `deploys`
3. `kube-state-metrics/README.md`.
   <https://github.com/kadet-hub/recipes/blob/main/kube-state-metrics/README.md>
   > kube-state-metrics 2.20.0, which serves the state of the cluster's
   > objects as metrics on port 8080, rendered by the kadet-hub `kubernetes`
   > generator 1.16.0 from the prometheus-community Helm chart
   > `kube-state-metrics` 9.1.0 with its default values.
   > kube-state-metrics 2.20.0 is built with client-go 0.36, as
   > `kube_state_metrics_build_info` reports. ... The proof deploys it on 1.35,
   > 1.36 and 1.37.
   > autosharding as a StatefulSet with its Role, Roles per namespace instead
   > of the ClusterRole and extra manifests are off by default and not part of
   > the recipe. A ServiceMonitor or ScrapeConfig needs the CRDs of the
   > Prometheus Operator, which `check` does not install.
   > Level: `deploys`
4. `kube-prometheus-stack/README.md`.
   <https://github.com/kadet-hub/recipes/blob/main/kube-prometheus-stack/README.md>
   > rendered by the kadet-hub `kubernetes` generator 1.16.0 and
   > `prometheus-operator` generator 1.1.7
   > The chart runs Prometheus Operator v0.95.2, Prometheus v3.16.0 and
   > Alertmanager v0.35.1. The recipe follows `tests/values.yaml`: the chart's
   > subcharts, default rules, Grafana dashboards, admission webhooks and the
   > ServiceMonitors of the cluster's components are off
   > - Grafana, the subchart `grafana`, and the chart's datasource and
   > dashboard ConfigMaps for it. ... The recipe `grafana` deploys Grafana
   > without the sidecars.
   > - The subcharts `kube-state-metrics` and `prometheus-node-exporter`.
   > Requires: `kube-prometheus-stack-crds`
   > Level: `deploys`
5. `kube-prometheus-stack-crds/README.md`.
   <https://github.com/kadet-hub/recipes/blob/main/kube-prometheus-stack-crds/README.md>
   > The ten CRDs of Prometheus Operator v0.95.2 that the chart
   > kube-prometheus-stack 94.4.2 installs through its subchart `crds`. They
   > define ServiceMonitor, PodMonitor, Probe, ScrapeConfig, PrometheusRule,
   > Prometheus, PrometheusAgent, Alertmanager, AlertmanagerConfig and
   > ThanosRuler.
   > CRDs are cluster-scoped. Install the recipe once per cluster, in a target
   > of its own, before `kube-prometheus-stack`, which requires it.
   > `init.yml` copies one file per CRD from `vendor/`, each the file of the
   > chart's `charts/crds/crds/` unchanged, with its SHA-256 in a comment.
   > ... `check kube-prometheus-stack-crds --level renders` renders the chart
   > with `tests/values.yaml`, which switches off everything but the subchart
   > `crds`. Both sides have the same ten CRDs.
   > Level: `renders`
6. `alloy/README.md`.
   <https://github.com/kadet-hub/recipes/blob/main/alloy/README.md>
   > Grafana Alloy 1.22.0 as one Deployment that receives syslog on port 1514
   > over TCP and UDP and pushes it to the Service `loki`, rendered by the
   > kadet-hub `kubernetes` generator 1.16.0 from the grafana chart `alloy`
   > 1.16.0.
   > The recipe follows `tests/values.yaml`: a Deployment in place of the
   > chart's default DaemonSet, a syslog configuration in place of the chart's
   > empty one, and no PodLogs CRD and no RBAC (see Not covered).
   > The configuration pushes to `http://loki:3100/loki/api/v1/push`, the
   > Service `loki` in the same namespace, with the tenant `fake` in the
   > header `X-Scope-OrgID`. The Grafana data source that reads these logs
   > must send `X-Scope-OrgID: fake`.
   > - the CRD `PodLogs` of the subchart `crds` (`crds.create`).
   > Neither side binds a role. `tests/smoke` starts a Loki 3.7.11 pod with
   > auth on as the Service `loki`, sends one RFC 5424 message over TCP and
   > one over UDP to port 1514 of the Service `alloy`, and finds both in Loki
   > under `job="syslog"` for the tenant `fake`.
   > Level: `deploys`
7. `grafana/README.md`.
   <https://github.com/kadet-hub/recipes/blob/main/grafana/README.md>
   > Grafana 13.3.2 without sidecars, its data sources and dashboards
   > provisioned from files, with the option `oidc` for single sign-on over
   > OpenID Connect next to the local admin, rendered by the kadet-hub
   > `kubernetes` generator 1.16.0 from the chart grafana 14.7.1.
   > - `applications.grafana.oidc.client_id` and
   > `applications.grafana.oidc.client_secret`, the secret as a ref.
   > - `applications.grafana.oidc.auth_url`,
   > `applications.grafana.oidc.token_url` and
   > `applications.grafana.oidc.api_url`, the authorization, token and
   > userinfo endpoints.
   > - `applications.grafana.oidc.root_url`, the URL users open Grafana at.
   > It stays valid next to single sign-on, as the login for when the
   > OpenID Connect provider is down.
   > The sidecars for dashboards, data sources, alerts, notifiers and
   > plugins, persistence (`persistence.enabled`), the Ingress, the image
   > renderer, LDAP, SMTP and more than one replica are off in the chart's
   > defaults and not part of the recipe either. Grafana keeps its SQLite
   > database in an emptyDir, so users, preferences and dashboards saved in
   > the UI are lost when the pod is replaced. Data sources and dashboards
   > from files come back.
   > Level: `deploys`
8. `recipe.yaml` of the cadvisor recipe.
   <https://github.com/kadet-hub/recipes/blob/main/cadvisor/recipe.yaml>
   > backends:
   >   - omegaconf
   > required: []
9. `gitlab/README.md`.
   <https://github.com/kadet-hub/recipes/blob/main/gitlab/README.md>
   > GitLab CE 19.5.5 in sameersbn's image, rendered by the kadet-hub
   > `kubernetes` generator 1.16.0 from the Docker Compose file of
   > sameersbn/docker-gitlab. The database is the included recipe
   > `postgresql`, the cache, sessions and job queues `valkey`.
   > `postgresql` requires `cnpg`, so install `cnpg` first, in a target of its
   > own. The image starts as root and drops to the user `git` for GitLab,
   > while nginx, sshd and cron stay root, so the target's namespace needs the
   > Pod Security level `baseline`.
   > built for linux/amd64 only
10. The merged pull requests, read through the GitHub API, which answers
    `"state":"closed"` with `"merged":true` and a `merged_at` timestamp.
    <https://github.com/kadet-hub/recipes/pull/208>
    > "title":"feat: cadvisor recipe" ... "merged_at":"2026-12-11T15:11:15Z"
    <https://github.com/kadet-hub/recipes/pull/205>
    > "title":"feat: kube-state-metrics recipe" ...
    > "merged_at":"2026-12-11T21:37:39Z"
    <https://github.com/kadet-hub/recipes/pull/222>
    > "title":"feat(kube-prometheus-stack): recipe for Prometheus Operator,
    > Prometheus and Alertmanager" ...
    > "merged_at":"2026-12-06T06:39:18Z"
    <https://github.com/kadet-hub/recipes/pull/221>
    > "title":"feat(kube-prometheus-stack-crds): the CRDs of
    > kube-prometheus-stack 94.4.2 as a recipe" ...
    > "merged_at":"2026-12-06T05:28:16Z"
    <https://github.com/kadet-hub/recipes/pull/217>
    > "title":"feat(alloy): recipe for Grafana Alloy as a syslog receiver
    > pushing to Loki" ... "merged_at":"2026-12-06T10:19:11Z"
    <https://github.com/kadet-hub/recipes/pull/234>
    > "title":"feat(grafana): recipe for Grafana without sidecars, with the
    > option oidc" ... "merged_at":"2026-12-07T14:31:59Z"
    <https://github.com/kadet-hub/recipes/pull/198>
    > "title":"feat: gitlab recipe" ... "merged_at":"2026-12-11T21:13:43Z"
    <https://github.com/kadet-hub/recipes/pull/226>
    > "title":"chore(recipes): kubernetes generator 1.16.0" ...
    > "merged_at":"2026-12-07T05:19:08Z"
11. Whether the six are published yet. kadet-hub.org/recipes/ lists each
    recipe with a version and a proof level; cadvisor, kube-state-metrics,
    kube-prometheus-stack, alloy and grafana are absent from that list, and
    <https://kadet-hub.org/recipes/cadvisor/> answers 404. The tags API
    (<https://api.github.com/repos/kadet-hub/recipes/tags?per_page=100>, six
    pages, 126 tags) has no tag for any of the six, and
    `git/ref/tags/<name>-v1.0.0` answers Not Found for each of them. The list's own description of the proof levels:
    <https://kadet-hub.org/recipes/>
    > Its CI compares each chart recipe with the chart or release manifest it
    > rebuilds. At level `renders` it compares the objects and permissions, at
    > `deploys` it also installs the recipe on kind and runs its smoke test.
12. `kubernetes/CHANGELOG.md` of kadet-hub/generators, and the two tag
    objects, both tagged 2026-12-06T04:58:41Z.
    <https://github.com/kadet-hub/generators/blob/main/kubernetes/CHANGELOG.md>
    > ## 1.18.0
    > - An `env_from` item's `optional` renders as `optional` of its
    > `configMapRef` or `secretRef` ... Output is unchanged for inventories
    > without `optional`.
    > ## 1.17.0
    > - `webhook_labels` on a component labels its
    > MutatingWebhookConfiguration and ValidatingWebhookConfigurations. ...
    > - `validating_webhooks` also takes a mapping, which renders one
    > ValidatingWebhookConfiguration per key ...
    > - `workload_name` names a component's workload, its `name` label, which
    > its selectors use, and its main container. ... Output is unchanged for
    > inventories without these keys.
    Tag objects:
    <https://api.github.com/repos/kadet-hub/generators/git/tags/97e436bb61db2757ea88d49a00ac57a50f9f359a>
    and
    <https://api.github.com/repos/kadet-hub/generators/git/tags/45fa906c8566b41496122986d41b6eccce1398dd>,
    which answer `"date":"2026-12-06T04:58:41Z"` for `kubernetes-v1.17.0` and
    `kubernetes-v1.18.0`.
13. The two registry releases and the pull requests they carry, through
    <https://api.github.com/repos/kadet-hub/registry/releases/tags/index-149>
    and
    <https://api.github.com/repos/kadet-hub/registry/releases/tags/index-150>.
    `Index serial 149` published 2026-12-06T05:56:18Z and `Index serial 150`
    2026-12-06T06:51:02Z, and each tag's SHA equals the merge commit of the
    pull request that titles it: `42a32f0` for
    <https://github.com/kadet-hub/registry/pull/752> and `4b3ebcc` for
    <https://github.com/kadet-hub/registry/pull/753>. Each pull request has
    one file.
    <https://github.com/kadet-hub/registry/pull/752>
    > "title":"chore: bump kubernetes to 1.17.0" ...
    > "merged_at":"2026-12-06T05:23:50Z"
    > `generators/kubernetes.yaml`: `-  tag: kubernetes-v1.16.0`
    > `+  tag: kubernetes-v1.17.0`
    <https://github.com/kadet-hub/registry/pull/753>
    > "title":"chore: bump kubernetes to 1.18.0" ...
    > "merged_at":"2026-12-06T05:32:47Z"
    > `generators/kubernetes.yaml`: `-  tag: kubernetes-v1.17.0`
    > `+  tag: kubernetes-v1.18.0`

14. The `init.yml` of each recipe on `main`, where a recipe pins its
    generator. Same line in
    <https://github.com/kadet-hub/recipes/blob/main/cadvisor/init.yml>,
    <https://github.com/kadet-hub/recipes/blob/main/kube-state-metrics/init.yml>,
    <https://github.com/kadet-hub/recipes/blob/main/alloy/init.yml>,
    <https://github.com/kadet-hub/recipes/blob/main/grafana/init.yml> and
    <https://github.com/kadet-hub/recipes/blob/main/gitlab/init.yml>:
    > `ghcr.io/kadet-hub/kubernetes:1.16.0@sha256:7c6a790b21c8c378022a894f16850665092684326598f6974de65a3a4c4e44b7`
    <https://github.com/kadet-hub/recipes/blob/main/kube-prometheus-stack/init.yml>
    adds
    > `ghcr.io/kadet-hub/prometheus-operator:1.1.7@sha256:959f544b5599d950b74db00a226a23741967219a7ae5d867533c2d80d2b81371`
    and
    <https://github.com/kadet-hub/recipes/blob/main/kube-prometheus-stack-crds/init.yml>
    has no generator dependency, only the copy of the ten files:
    > `input_type: copy`
