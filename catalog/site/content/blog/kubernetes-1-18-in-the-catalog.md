---
title: "Kapitan kubernetes generator: optional Secrets stay optional"
date: 2026-12-21
tools: [Kubernetes]
description: "A component can load a Secret as environment variables with env_from and mark it optional: true. Up to version 1.17.0 the kubernetes generator of kadet-hub..."
---

A component can load a Secret as environment variables with `env_from` and mark it `optional: true`. Up to version 1.17.0 the [`kubernetes` generator](/generators/kubernetes/) of kadet-hub dropped that mark without a message. The manifest then demanded the Secret, and [no container of a pod starts until every Secret that is not optional is there](https://kubernetes.io/docs/concepts/configuration/secret/). Version 1.18.0 writes the mark into the manifest.

If you set `optional` in an inventory, compile once with 1.18.0 and look at the diff. If you don't, [nothing in your output changes](https://github.com/kadet-hub/generators/blob/kubernetes-v1.18.0/kubernetes/CHANGELOG.md).

The number belongs to the generator. It is built for Kubernetes 1.37, whatever its own version says.

## The same inventory with 1.17.0 and 1.18.0

This is the part of the inventory that matters:

```yaml
components:
  web:
    image: docker.io/library/nginx:1.30.9-alpine-slim
    env_from:
      extra:
        - secretRef:
            name: web-extra
            optional: true
```

We compiled it with both versions on 18 December 2026. The Deployment from 1.17.0:

```yaml
- envFrom:
    - secretRef:
        name: web-extra
```

And from 1.18.0:

```yaml
- envFrom:
    - secretRef:
        name: web-extra
        optional: true
```

The mark works for ConfigMaps too, and in init containers and additional containers. It came up with the Helm chart of DefectDojo, which [loads a Secret into every container that may not exist](https://github.com/kadet-hub/generators/blob/kubernetes-v1.18.0/kubernetes/CHANGELOG.md).

## Pin 1.18.0 by digest

```yaml
- type: oci
  source: ghcr.io/kadet-hub/kubernetes:1.18.0@sha256:24f4056c6ea9c4566223834d47d0ddb952564ed4a1b53f930059322b3ec2b4f5
  output_path: lib/kubernetes
```

Recipes bring their own pin. In [index 163](https://github.com/kadet-hub/registry/releases/tag/index-163) of 14 December, 52 of the 69 recipes still use 1.14.0 in their newest version. An `optional` you add to one of those is still dropped.

There is a tag 1.18.1 as well. It [ships newer Kubernetes schemas and renders the same](https://github.com/kadet-hub/generators/blob/main/kubernetes/CHANGELOG.md), and the catalog does not list it yet.

## Three keys for operators that look for a fixed name or label

Version 1.17.0 came out the same day, 6 December. Its keys help when a program finds its own objects by name or label and the generator named them differently.

- `workload_name` sets the name of the workload. Velero finds its node agent only as the DaemonSet `node-agent`. Our component `node-agent-of-velero` with `workload_name: node-agent` rendered a DaemonSet with exactly that name.
- `webhook_labels` puts labels on the webhook configurations. The External Secrets Operator writes its certificate only into those labelled `external-secrets.io/component: webhook`.
- `validating_webhooks` also takes a mapping and then renders one configuration per key. A list still renders one for all.

The [changelog](https://github.com/kadet-hub/generators/blob/kubernetes-v1.18.0/kubernetes/CHANGELOG.md) names the versions of Velero and the operator these were built for. We compiled all three keys and looked at the manifests. We did not run Velero or the operator with them.
