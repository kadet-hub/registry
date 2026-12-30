---
title: "Kapitan without a cluster: one Docker command renders the manifests"
date: 2026-12-30
tools: [Kubernetes]
description: "Kapitan installs nothing. It compiles Kubernetes manifests and Terraform files from YAML, and you apply the files yourself."
---

Kapitan installs nothing. It compiles Kubernetes manifests and Terraform files from YAML, and you apply the files yourself. A tool that installs nothing is hard to show the usual way: apply this, watch the pods run. [kadet-hub.org/try/](https://kadet-hub.org/try/) shows the other half. One command with Docker or Podman, and within minutes the manifests of one app are printed, no cluster needed. You type a new volume size, and the demo prints the one line of the re-rendered manifest that changed.

The page is live since 18 December 2026, shipped in [registry#796](https://github.com/kadet-hub/registry/pull/796) as "a demo for people who have Docker or Podman and do not know Kapitan."

## The command, read once

The command runs [the Kapitan project's own image](https://github.com/kapicorp/kapitan), pinned by digest. Inside, `uvx` fetches [a small Python package, the demo itself](https://github.com/kadet-hub/registry/pull/796), pinned by the commit in the command. The demo pulls the [uptime-kuma recipe](https://kadet-hub.org/recipes/uptime-kuma/) 1.0.1 and the [Kubernetes generator](https://kadet-hub.org/generators/kubernetes/) it pins from ghcr.io, and it checks their digests before it compiles. Signatures [it does not check](https://github.com/kadet-hub/registry/pull/796), because that needs a login. The [quickstart](https://kadet-hub.org/quickstart/) shows how to verify a recipe before your first compile on your own machine. The container [sees no directory of your machine](https://kadet-hub.org/try/) and `--rm` deletes it when the demo ends. The Kapitan image stays behind, and [the command that removes it stands at the bottom of the page](https://kadet-hub.org/try/).

## What the demo prints

First the input file, then [the StatefulSet and the Service](https://kadet-hub.org/try/) Kapitan rendered from it. The demo stops and asks for another size of the data volume. You type `5Gi`, it writes the value into the input file, compiles again, and [prints the line that changed](https://kadet-hub.org/try/):

```
-            storage: 1Gi
+            storage: 5Gi
```

That diff is the result to reproduce on your own machine. That it holds, [a workflow](https://github.com/kadet-hub/registry/blob/main/.github/workflows/try.yml) checks every day: it runs the page's commands and fails when the first manifests take more than five minutes. [I changed the expected diff in a copy of the page, and the check failed as it should](https://github.com/kadet-hub/registry/pull/796). The recipe fits as the first example because it [needs no parameters](https://kadet-hub.org/recipes/uptime-kuma/). The whole demo is one input file with no secret in it.

## How long it takes

Measured [on 18 December 2026](https://kadet-hub.org/try/), on machines that did not have the image yet:

| Machine | Connection | Seconds |
|---|---|---|
| GitHub runner, x86_64, Docker | unlimited | 21 |
| GitHub runner, x86_64, Podman | unlimited | 23 |
| GitHub runner, arm64, Docker | unlimited | 21 |
| Workstation with 24 threads, x86_64, Docker | limited to 16 Mbit/s | 145 |

The download is [about 230 MB](https://kadet-hub.org/try/) on x86_64 and 220 MB on arm64, nearly all of it the Kapitan image. The demo is [not tried](https://github.com/kadet-hub/registry/pull/796) on macOS or Windows.

## The same demo on a cluster, optional

With [kind](https://kind.sigs.k8s.io/) and kubectl the demo becomes a real install. The command with `--manifests` prints only the manifests, kubectl applies them, and [Uptime Kuma answers on port 3001](https://kadet-hub.org/try/). The daily run on x86_64 with Docker [goes on and runs the kind section until Uptime Kuma is ready](https://github.com/kadet-hub/registry/pull/796).

## If you have never heard of Kapitan

[Kapitan](https://kapitan.dev/) turns a hierarchical YAML inventory and templates into finished configuration files: Kubernetes manifests, Terraform plans, any text-based output. It compiles on your machine, and you apply the files yourself. kadet-hub is the catalog to it: reviewed generators and recipes for apps. A [recipe](https://kadet-hub.org/recipes/) is an app whose Docker Compose file or Helm chart is rebuilt as a Kapitan inventory, and the uptime-kuma recipe names the [original compose.yaml](https://github.com/louislam/uptime-kuma/blob/df601c58d9205562f34cfe5ef35264b341019d19/compose.yaml) as its source. Kapitan is not for you if you want a tool that installs, upgrades and rolls back in the cluster, as Helm does. It writes files you apply yourself, [the demo page says at its top](https://kadet-hub.org/try/).

From there: the [quickstart](https://kadet-hub.org/quickstart/) builds the same project step by step, the [playground](https://kadet-hub.org/playground/) compiles in your browser, and the [recipe list](https://kadet-hub.org/recipes/) holds the other apps.
