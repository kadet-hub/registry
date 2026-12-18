---
title: "Try kadet-hub in five minutes with Docker or Podman"
description: "Try kadet-hub with one Docker or Podman command: render the Kubernetes manifests of Uptime Kuma with Kapitan, change one value and see what follows."
layout: try
lastmod: 2026-12-18
---

## How long it takes

The times run from the command to the first manifests. They were measured
on 2026-12-18 on machines that had not pulled the image before.

| Machine | Connection | Seconds |
|---|---|---|
| GitHub runner, x86_64, Docker | unlimited | 21 |
| GitHub runner, x86_64, Podman | unlimited | 23 |
| GitHub runner, arm64, Docker | unlimited | 21 |
| Workstation with 24 threads, x86_64, Docker | limited to 16 Mbit/s | 145 |

The download is about 230 MB on x86_64 and 220 MB on arm64, nearly all of
it Kapitan's image. The demo has not been tried on macOS or Windows.

A [workflow](https://github.com/kadet-hub/registry/blob/main/.github/workflows/try.yml)
runs the commands of this page every day. It fails when the first manifests
take more than five minutes.
