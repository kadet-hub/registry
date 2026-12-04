---
title: "Two generator releases: argocd 1.2.0 and talos 1.5.0"
date: 2026-12-04
description: "kadet-hub released two of its Kapitan generators in November: argocd-v1.2.0 on 2026-11-14 [1] and talos-v1.5.0 on 2026-11-22 [2]. The generators are Python modules for Kapitan that render Kubernetes..."
---

kadet-hub released two of its Kapitan generators in November:
[argocd-v1.2.0](https://github.com/kadet-hub/generators/releases/tag/argocd-v1.2.0)
on 2026-11-14 [1] and
[talos-v1.5.0](https://github.com/kadet-hub/generators/releases/tag/talos-v1.5.0)
on 2026-11-22 [2]. The generators are Python modules for Kapitan that
render Kubernetes manifests and Terraform from an inventory [5]. Both
releases say plainly what they do not change, and that matters before any
feature: an inventory that sets neither `install` nor
`cluster.serviceAccount.accepted` renders exactly the output it rendered
before [3] [4].

## argocd 1.2.0 renders Argo CD 3.6.1

The `install` key renders the release manifest of Argo CD 3.6.1, where
the previous release rendered 3.5.6 [3]. What moves with the manifest:

- An upgrade from 3.5 adds the headless Service
  `argocd-application-controller`, adds optional environment variables
  read from `argocd-cmd-params-cm`, adds `update` on `*/finalizers` to
  the server's ClusterRole, and adds the `argocd-tls-certs-cm` mount of
  the application controller [3].
- The images become `quay.io/argoproj/argocd:v3.6.1`,
  `ghcr.io/dexidp/dex:v2.46.0` and
  `public.ecr.aws/docker/library/redis:8.10.1-alpine`, each pinned by
  digest [3].
- The schemas and CRDs gain `directory.disableExtensionFilter` on
  Application sources and the `oci` generator of ApplicationSets, and
  remove no field, so an inventory that validates today validates
  after the bump [3].

An installation coming from Argo CD 3.5 follows the upstream
3.5-to-3.6 upgrade notes [3]. One rename reaches into Kapitan
inventories: a mutate patch that sets `ARGOCD_REPO_OTLP_HEADERS` on the
repo server must use `ARGOCD_REPO_SERVER_OTLP_HEADERS` now [3].

Two things did not move. The sidecar of `install.cmp` is unchanged, and
the repo server's pod still mounts no service account token [3].

## talos 1.5.0 keeps service account tokens valid across an endpoint move

The release adds one key. `cluster.serviceAccount.accepted`, taking
`issuers` and `audiences`, becomes the `accepted` of the
`KubeServiceAccountConfig` document, so tokens minted for an earlier
control plane endpoint stay valid after that endpoint moves [4]. You set
the issuers and audiences the previous endpoint used, and tokens from
before the move keep passing once it happens.

The rule, from the changelog [4]:

- The compile fails when `cluster.serviceAccount.accepted` is set without
  either `serviceAccount.key` or `controlPlane.endpoint`.

The 1.5.0 entry names no default image and no Talos version; the newest
"Built for" line is still 1.3.0's Talos 1.14.5 [4]. An inventory without
the key renders as before [4].

## In the registry

The `registry` repository carries both versions:
[`registry#694`](https://github.com/kadet-hub/registry/pull/694)
merged argocd 1.2.0 on 2026-11-16 at 05:04 UTC and
[`registry#713`](https://github.com/kadet-hub/registry/pull/713)
merged talos 1.5.0 on 2026-11-22 at 20:40 UTC [6].

## Sources

Read 2026-11-25, the talos 1.5.0 sources on 2026-11-29, through
Firecrawl.

1. Tag page for argocd-v1.2.0. Claims: the tag exists and was tagged
   14 Nov, at commit `e86d61a`, signed and verified. GitHub prints the
   year only for dates older than twelve months, which puts the tag in
   2026.
   <https://github.com/kadet-hub/generators/releases/tag/argocd-v1.2.0>
   > argocd-v1.2.0 ... `e86d61a` ... Verified
   > "Moep90 tagged this 14 Nov 05:07"
2. Tag page for talos-v1.5.0, same reasoning on the year. The registry
   bump [6] carries the 2026 date directly. Claims: the tag exists and
   was tagged 22 Nov 20:17, at commit `b3eab9a`, signed and verified.
   <https://github.com/kadet-hub/generators/releases/tag/talos-v1.5.0>
   > talos-v1.5.0 ... `b3eab9a` ... Verified
   > "Moep90 tagged this 22 Nov 20:17"
3. `argocd/CHANGELOG.md` at tag `argocd-v1.2.0`, read through the
   GitHub blob API (object `63eabf0`, commit `e86d61a`).
   <https://github.com/kadet-hub/generators/blob/argocd-v1.2.0/argocd/CHANGELOG.md>
   > "Built for Argo CD 3.6.1."
   > "`install` renders the release manifest of Argo CD 3.6.1 instead
   > of 3.5.6. Against 3.5.6 it adds the headless Service
   > `argocd-application-controller`, optional environment variables
   > read from `argocd-cmd-params-cm`, `update` on `*/finalizers` for
   > the server's ClusterRole and the `argocd-tls-certs-cm` mount of
   > the application controller. The images move to
   > `quay.io/argoproj/argocd:v3.6.1`, `ghcr.io/dexidp/dex:v2.46.0` and
   > `public.ecr.aws/docker/library/redis:8.10.1-alpine`, pinned by
   > digest."
   > "An installation that comes from 3.5 follows Argo CD's 3.5 to 3.6
   > upgrade notes. A mutate patch that sets `ARGOCD_REPO_OTLP_HEADERS`
   > on the repo server, for example, has to use
   > `ARGOCD_REPO_SERVER_OTLP_HEADERS` now."
   > "The schemas and CRDs gain `directory.disableExtensionFilter` on
   > Application sources and the `oci` generator of ApplicationSets, and
   > remove no field."
   > "The sidecar of `install.cmp` is unchanged, and the repo server's
   > pod still mounts no service account token."
   > "Output of inventories without `install` is unchanged."
4. `talos/CHANGELOG.md` at tag `talos-v1.5.0`, read through the GitHub
   raw endpoint, the file at commit `b3eab9a`.
   <https://github.com/kadet-hub/generators/blob/talos-v1.5.0/talos/CHANGELOG.md>
   > "## 1.5.0
   > `cluster.serviceAccount.accepted` with `issuers` and `audiences`
   > becomes `accepted` of `KubeServiceAccountConfig`, so tokens of an
   > earlier control plane endpoint stay valid after the endpoint moves.
   > The compile fails when the key is set without `serviceAccount.key`
   > or `controlPlane.endpoint`. Output is unchanged for inventories
   > without the key."
   > "## 1.4.0
   > `documents` in `base` and `nodes.<name>` takes Talos
   > multi-documents the generator does not translate."
   > "## 1.3.0
   > Built for Talos 1.14.5."
5. Repository description of kadet-hub/generators, from the GitHub API.
   <https://github.com/kadet-hub/generators>
   > "Kapitan kadet generators in Python that render Kubernetes
   > manifests and Terraform (Argo CD, Flux, Cilium, Talos and more) as
   > cosign-attested OCI artifacts."
6. The two registry pull requests, read through the GitHub API, which
   carries `"state": "closed"` and a `merged_at` timestamp for each.
   <https://github.com/kadet-hub/registry/pull/694>
   > "title": "chore: bump argocd to 1.2.0",
   > "merged_at": "2026-11-16T05:04:17Z"
   <https://github.com/kadet-hub/registry/pull/713>
   > "title": "chore: bump talos to 1.5.0",
   > "merged_at": "2026-11-22T20:40:14Z"
