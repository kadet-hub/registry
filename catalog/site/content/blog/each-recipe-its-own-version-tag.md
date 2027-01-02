---
title: "Each Kapitan recipe now carries a version tag of its own"
date: 2026-12-30
tools: [Kubernetes]
description: "The recipes repository now tags every recipe with a version of its own, each tag named for its recipe's directory."
---

The [recipes repository](https://github.com/kadet-hub/recipes) now tags every recipe with a version of its own, each tag named for its recipe's directory. On 18 December 2026 [cadvisor-v1.0.0](https://github.com/kadet-hub/recipes/releases/tag/cadvisor-v1.0.0), [alloy-v1.0.0](https://github.com/kadet-hub/recipes/releases/tag/alloy-v1.0.0), [grafana-v1.0.0](https://github.com/kadet-hub/recipes/releases/tag/grafana-v1.0.0), [loki-v1.0.0](https://github.com/kadet-hub/recipes/releases/tag/loki-v1.0.0), [kube-state-metrics-v1.0.0](https://github.com/kadet-hub/recipes/releases/tag/kube-state-metrics-v1.0.0) and [kube-prometheus-stack-v1.0.0](https://github.com/kadet-hub/recipes/releases/tag/kube-prometheus-stack-v1.0.0) were all tagged at their first version, and [immich-v1.0.2](https://github.com/kadet-hub/recipes/releases/tag/immich-v1.0.2) and [valkey-v1.0.5](https://github.com/kadet-hub/recipes/releases/tag/valkey-v1.0.5) were tagged at a higher one the same day. The number moves on each recipe alone: cadvisor stands at 1.0.0, while [valkey-v1.0.4](https://github.com/kadet-hub/recipes/releases/tag/valkey-v1.0.4), a tag from before that day, is already followed by valkey-v1.0.5. For you that means three things you could not do before: read one recipe's source frozen at the version you run, diff one recipe between two of its own releases, and follow a single recipe without the rest of the catalog moving under you.

## How a tag is named, and what it holds

The tag name is the recipe's directory and a version, `cadvisor-v1.0.0`, `valkey-v1.0.5`. The first tag in this style was [gotify-v1.0.0](https://github.com/kadet-hub/recipes/releases/tag/gotify-v1.0.0), tagged on 13 November 2026; the tags of 18 December are the largest single batch since. Each one is signed, and GitHub shows the signature as Verified on [the tag's page](https://github.com/kadet-hub/recipes/releases/tag/cadvisor-v1.0.0).

[The cadvisor tag's release](https://github.com/kadet-hub/recipes/releases/tag/cadvisor-v1.0.0) holds two source archives and a message of one line, `cadvisor 1.0.0`. Nothing in the tag itself says what changed in that recipe.

A tag names a commit, and several recipes tagged together share it. [cadvisor-v1.0.0](https://github.com/kadet-hub/recipes/commit/44901cf697292c89d5279c982eeb4624cc637b55) and [the other five 1.0.0 monitoring tags](https://github.com/kadet-hub/recipes/releases/tag/grafana-v1.0.0) point at one commit, while [immich-v1.0.2](https://github.com/kadet-hub/recipes/commit/7c2a0e3667bd5bc9657313b7d304861071c3f91b) and [valkey-v1.0.5](https://github.com/kadet-hub/recipes/releases/tag/valkey-v1.0.5) point at another. The version lives in each recipe's own files, not in the commit. No single tag names the whole repository at one consistent state.

## Read one recipe at the version you run

A tag is a permanent link into the source. The cadvisor README at its tag is a fixed page that will not move when the recipe changes: [cadvisor/README.md at cadvisor-v1.0.0](https://github.com/kadet-hub/recipes/blob/cadvisor-v1.0.0/cadvisor/README.md). The version in the tag matches the version on the recipe's catalog page, so the [valkey page](https://kadet-hub.org/recipes/valkey/), which reads "Latest version: 1.0.5, published 2026-12-18", and the `valkey-v1.0.5` tag name the same thing from two sides: the artifact you install and the source it was built from.

## Diff a recipe between two of its own releases

Because the tags share one repository, two tags of one recipe are comparable on GitHub. [valkey-v1.0.4 to valkey-v1.0.5](https://github.com/kadet-hub/recipes/compare/valkey-v1.0.4...valkey-v1.0.5) lists every change between those two versions of the recipe, and nothing else, because both tags name the same recipe's history.

## Follow one recipe

The [tags feed](https://github.com/kadet-hub/recipes/tags.atom) is one Atom entry per tag, each with its date. You filter it by the recipe's prefix, or watch the repository and read past the recipes you do not run. Every entry links to its tag page, so the feed is also the place that shows when a recipe you run has moved.

## What a tag is not

You do not put a tag in a Kapitan target. A recipe is fetched as an [OCI artifact from ghcr.io](https://kadet-hub.org/recipes/valkey/), pinned by version and digest, and that dependency is what `kapitan compile` pulls. The git tag is the source side of the same version. The dependency above is the install path. A tag is also source only: it ships the recipe's files, not a chart or image you can point a cluster at, and its release message is a single line rather than a changelog.

## The generators did the same that week

Four days earlier, on 14 December 2026, the [generators](https://github.com/kadet-hub/generators) repository tagged its own components the same way, among them [velero-v1.0.4](https://github.com/kadet-hub/generators/releases/tag/velero-v1.0.4) and [talos-v1.5.1](https://github.com/kadet-hub/generators/releases/tag/talos-v1.5.1). A recipe and the generator it compiles with can now be named by their own versions and read side by side at a commit.
