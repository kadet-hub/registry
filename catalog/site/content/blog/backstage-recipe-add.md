---
title: "Add Kapitan recipes from Backstage: a form opens the pull request"
date: 2026-12-21
tools: [Kubernetes]
description: "A form in Backstage asks for a recipe, a target name and a repository. It opens a pull request that adds the application to your Kapitan repository..."
---

A form in Backstage asks for a recipe, a target name and a repository. It opens a pull request that adds the application to your Kapitan repository, with the recipe and everything it includes pinned by digest. That is what the first plugin in [kadet-hub/backstage-plugins](https://github.com/kadet-hub/backstage-plugins) does.

Two things are not ready. The package [is not on npm](https://github.com/kadet-hub/backstage-plugins/blob/main/plugins/scaffolder-backend-module-kadet-hub/README.md), so you build it yourself. And the new target does not compile for a recipe that needs a password, until you add one by hand.

We ran the plugin's action and compiled its output on 18 December 2026. We did not install it into a Backstage app this time. The form itself [went through a dry run on Backstage 1.56](https://github.com/kadet-hub/backstage-plugins/pull/1) when the plugin was written.

## What the pull request contains

We asked the action for `immich` and the target `photos`. It wrote two files, and an empty `.gitkeep`. The first one is `fetch/targets/immich.yml`:

```yaml
# kadet-hub index serial 163
parameters:
  kapitan:
    dependencies:
      - type: oci
        source: ghcr.io/kadet-hub/recipes/immich:1.0.1@sha256:f306966e147c2a3966fe7e5bdf4ca3749566fa9b311c942b47b8c93b592400f7
        output_path: inventory/classes/recipes/immich
      - type: oci
        source: ghcr.io/kadet-hub/recipes/postgresql:1.1.1@sha256:1e8465058c256cc86995dc8d6f1eb2f095df244fadcaf756935599f4d9ead6a9
        output_path: inventory/classes/recipes/postgresql
      - type: oci
        source: ghcr.io/kadet-hub/recipes/valkey:1.0.3@sha256:a50d43cf9080b58040cf84909b0cd7497392709a23f5759e985bd912a9137ce5
        output_path: inventory/classes/recipes/valkey
```

The other one, `inventory/targets/photos.yml`, includes the recipe and sets the namespace. The digests come from the newest index of kadet-hub, which was number 163 when we ran the action. Your pull request gets the versions of the index you run it with, so expect newer ones. The action [checks the signature of that index](https://github.com/kadet-hub/backstage-plugins/blob/main/plugins/scaffolder-backend-module-kadet-hub/src/actions/recipe.ts) before it reads it, and stops if one of the two files already exists in its workspace.

It knows only recipes with a version in the catalog. For `grafana`, which had no listed version in index 163, it stopped with `recipe grafana has no listed version in index serial 163`.

## Add the password before you compile

Our first compile of `photos` failed:

```
photos: could not render due to error Interpolation key 'applications.valkey.password' not found
```

Index 163 lists the Valkey password as required for Immich, but the Backstage form does not ask for it. The [README of the recipe](https://github.com/kadet-hub/recipes/blob/main/immich/README.md) lists it. For Immich one value is missing, and it goes into `inventory/targets/photos.yml`, as a [Kapitan ref](https://kapitan.dev/latest/references/) in a real repository:

```yaml
parameters:
  applications:
    valkey:
      password: ?{base64:photos/valkey-password||random:str:40}
```

With it Kapitan 0.36.3 wrote 16 files. Whoever reviews the pull request has to think of this step, because the form does not mention it.

If you compile with the [workflow of kadet-hub](https://github.com/kadet-hub/registry/blob/main/docs/consumers.md), copy the lines for `.kapitan-sandbox.yaml` from the text of the pull request. The action leaves that file alone.

## Build the package

You need Node 22 or 24 and git. This gave us `package.tgz`:

```sh
git clone https://github.com/kadet-hub/backstage-plugins.git
cd backstage-plugins
corepack enable
yarn install
yarn tsc
cd plugins/scaffolder-backend-module-kadet-hub
yarn build
yarn pack
```

Add that file to your backend as you add any local package, and load the module in `packages/backend/src/index.ts`:

```ts
backend.add(
  import('@kadet-hub/backstage-plugin-scaffolder-backend-module-kadet-hub'),
);
```

Then register [the template](https://github.com/kadet-hub/backstage-plugins/blob/main/templates/recipe/template.yaml) in the Backstage catalog by its address. The backend has to reach github.com and the servers of Sigstore. The form takes the newest version of a recipe and offers no field for another one. The action has an input `version`, so a template of your own can pass it.
