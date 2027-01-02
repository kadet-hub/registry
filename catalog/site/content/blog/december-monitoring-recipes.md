---
title: "Kapitan monitoring recipes: two ServiceMonitors and one label"
date: 2026-12-30
tools: [Kubernetes]
description: "I installed Prometheus, Alertmanager, kube-state-metrics, cAdvisor, Loki, Alloy and Grafana from seven Kapitan recipes."
---

I installed Prometheus, Alertmanager, kube-state-metrics, cAdvisor, Loki, Alloy and Grafana from seven Kapitan recipes. Every pod was running, and yet Prometheus watched only itself, its operator and Alertmanager. The metrics of the containers and of the Kubernetes objects were there, and nobody collected them.

Prometheus needs a ServiceMonitor for each of the two missing sources, and it ignores one that lacks the label `release: kube-prometheus-stack`. Users of the Helm chart [ran into the same label](https://github.com/prometheus-community/helm-charts/issues/1631). Both ServiceMonitors stand below, with everything around them.

All seven recipes have been [in the kadet-hub catalog](https://github.com/kadet-hub/registry/releases/tag/index-171) as version 1.0.0 since 18 December 2026. Two things to know before you start:

- cAdvisor needs a namespace at the Pod Security level `privileged`. At `baseline` the cluster refused its pods because of their `hostPath` volumes. [Its README](https://github.com/kadet-hub/recipes/blob/cadvisor-v1.0.0/cadvisor/README.md) adds that the pod can use the API of containerd, which controls every container of the node.
- Grafana forgets what you make in its interface. I created a folder, deleted the pod, and the folder was gone. What stands in the inventory comes back. The recipes bring no dashboard and no alert rule.

## Fetch the seven recipes from the catalog

You need [uv](https://docs.astral.sh/uv/) and a test cluster. In an empty directory:

```sh
mkdir -p fetch/targets fetch/classes inventory/targets inventory/classes
printf 'global:\n  inventory-backend: omegaconf\n' > .kapitan
printf 'parameters:\n  kapitan:\n    dependencies:\n' > fetch/targets/recipes.yml
while read -r r digest; do
  printf '      - type: oci\n        source: ghcr.io/kadet-hub/recipes/%s:1.0.0@sha256:%s\n        output_path: inventory/classes/recipes/%s\n' $r $digest $r >> fetch/targets/recipes.yml
  printf 'classes:\n  - recipes.%s\nparameters:\n  namespace: monitoring\n  kapitan:\n    vars:\n      target: %s\n' $r $r > inventory/targets/$r.yml
done <<'EOF'
kube-prometheus-stack-crds 547ca35509116838c66f0e3ac19318a24bf4482e5c5aed120dd4e1a0b30cd859
kube-prometheus-stack 7b7ac143bd3960beb1ee5a530b02aa8c0a5920aa6adb72482ea18f7d9ce8b246
kube-state-metrics d80b7dc0d81b3ee7ab35d0f8bc424c948dbacc7f379a45e3eafe5032e168714c
cadvisor aa2b56cb1f35e50c749e393f5ba18a3fae43b5dee5540116e825959d877658ac
loki 99bb06052b8c0f42f222e771a6f0384bdcfe7ebed1667ff3da19e3398d1bba2d
alloy bcfd8124313bbffb060af2629514375e1a0802198404e49d491d1330e79605ff
grafana 8a8d48fba6d38ecdb5c32ad1deb4b4856759130da8495defff7da76e3e8f86d0
EOF
```

That pins each recipe by version and digest and gives it a target of its own. Two of them need more.

## Tell Prometheus about cAdvisor and kube-state-metrics

Add the two ServiceMonitors to the target of Prometheus:

```sh
cat >> inventory/targets/kube-prometheus-stack.yml <<'EOF'
  generators:
    prometheus_operator:
      service_monitors:
        cadvisor:
          labels:
            release: kube-prometheus-stack
          selector:
            name: cadvisor
          endpoints: http
        kube-state-metrics:
          labels:
            release: kube-prometheus-stack
          selector:
            name: kube-state-metrics
          endpoints: http
EOF
```

Grafana needs a password and its data sources. Alloy writes the logs for the tenant `fake`, so [the data source for Loki has to send that name](https://kadet-hub.org/recipes/alloy/) in a header. Replace `change-me`, best with a [Kapitan ref](https://kadet-hub.org/recipes/grafana/):

```sh
cat >> inventory/targets/grafana.yml <<'EOF'
  applications:
    grafana:
      admin_password: change-me
      datasources:
        datasources:
          - name: Prometheus
            type: prometheus
            url: http://kube-prometheus-stack-prometheus:9090
            isDefault: true
          - name: Loki
            type: loki
            url: http://loki:3100
            jsonData:
              httpHeaderName1: X-Scope-OrgID
            secureJsonData:
              httpHeaderValue1: fake
EOF
```

## Compile twice, then apply the CRDs first

The first `compile` fetches the recipes and ends with `No such file or directory`, because that inventory has nothing to compile. [Kapitan loads an inventory before it fetches](https://github.com/kadet-hub/recipes#using-a-recipe), so the recipes have to be there before the second one. It does not check signatures. The page of each recipe has the command for that, [this one for Prometheus](https://kadet-hub.org/recipes/kube-prometheus-stack/).

```sh
alias kapitan="uv run --no-project --python 3.13 --with 'kapitan[omegaconf,reclass-rs]==0.36.3' --with omegaconf==2.4.0.dev4 --with oras kapitan"
kapitan compile --inventory-path fetch --fetch --output-path .
kapitan compile --fetch
```

The CRDs go in front of everything that uses them:

```sh
kubectl create namespace monitoring
kubectl label namespace monitoring pod-security.kubernetes.io/enforce=privileged
kubectl apply --server-side -f compiled/kube-prometheus-stack-crds/manifests
kubectl wait --for=condition=Established crd --all
for t in kube-prometheus-stack kube-state-metrics cadvisor loki alloy grafana; do kubectl apply --server-side -R -f compiled/$t/manifests; done
```

## Five jobs with the label, three without

Give Prometheus two minutes after its pod is ready, then ask it what it watches:

```sh
kubectl get --raw '/api/v1/namespaces/monitoring/services/kube-prometheus-stack-prometheus:9090/proxy/api/v1/query?query=count+by+(job)+(up)'
```

The answer listed five jobs, `cadvisor` and `kube-state-metrics` among them. Then I took the label off both ServiceMonitors. They stayed in the cluster, but for more than seven minutes Prometheus watched only the three jobs from the start. With the label back, both jobs were in the answer after 80 seconds.

Watch one label when you look for the memory of a pod. In cAdvisor's metrics, `pod` is the cAdvisor pod that was asked. The pod you mean stands in `container_label_io_kubernetes_pod_name`:

```
container_memory_working_set_bytes{container_label_io_kubernetes_pod_name="loki-0"}
```

This returned two values, one for Loki and a small one for the pause container of its pod.

For the logs I sent one syslog line to port 1514 of the Service `alloy`. Grafana's Loki data source found it under `{job="syslog"}`. Alloy here is a receiver for syslog, such as from a router. It does [not collect the logs of your pods](https://github.com/kadet-hub/recipes/blob/alloy-v1.0.0/alloy/README.md).

The cluster ran Kubernetes 1.37.0 in kind 0.33.0. Where a recipe replaces a Helm chart, [its README](https://github.com/kadet-hub/recipes/blob/kube-prometheus-stack-v1.0.0/kube-prometheus-stack/README.md) describes how to take over an existing release and marks that as not tested. I did not try it either.

## Versions in these recipes

| Recipe 1.0.0 | Runs |
|---|---|
| [kube-prometheus-stack](https://kadet-hub.org/recipes/kube-prometheus-stack/), with [its CRDs](https://kadet-hub.org/recipes/kube-prometheus-stack-crds/) | Prometheus 3.16.0, Alertmanager 0.35.1, Prometheus Operator 0.95.2 |
| [kube-state-metrics](https://kadet-hub.org/recipes/kube-state-metrics/) | 2.20.0 |
| [cadvisor](https://kadet-hub.org/recipes/cadvisor/) | 0.61.1, memory metrics only |
| [loki](https://kadet-hub.org/recipes/loki/) | 3.7.11 in one pod, without retention |
| [alloy](https://kadet-hub.org/recipes/alloy/) | 1.22.0 |
| [grafana](https://kadet-hub.org/recipes/grafana/) | 13.3.2, single sign-on as an option |
