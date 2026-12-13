# Kapitan generator marketplace: Catalog, Recipe pages

Status: Approved
Code: `catalog/`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: `/recipes/`, the page of a recipe and its source, and the fields of `catalog.json` for recipes.

Rules from other files that apply:
- [catalog-checks.md](catalog-checks.md) CAT-11d (what every built page must pass)
- [catalog-page-types.md](catalog-page-types.md) CAT-9 and CAT-9f (wrapping)
- [catalog-overviews.md](catalog-overviews.md) CAT-39 (the image report on the page)

## Recipe pages

- CAT-37: The site MUST have an index of the recipes at `/recipes/`, and
  the site navigation MUST link it. Each recipe has a page at
  `/recipes/<name>/` (CAT-37c).

  The first recipes were inventory classes in kadet-hub/examples, deployed
  and checked on kind by that repository's CI (EX-5). All of them moved to
  kadet-hub/recipes (CAT-38a), and the layout for their pages was removed.

  As CAT-11a asks, every recipe title and the index title lead with the
  searched term and name Kapitan where it fits. For a recipe the term is
  its software followed by "on Kubernetes", as in "PostgreSQL on
  Kubernetes: CloudNativePG clusters from Kapitan". Titles MUST NOT say
  "without Bitnami". Every description
  leads with "Bitnami
  <chart> Helm chart alternative:" and names Kapitan with Kubernetes. A title that leaves no room for the " · kadet-hub" suffix
  within CAT-11's 65 characters stands alone; the template counts bytes,
  so the suffix's "·" counts twice.

  A page per recipe does not conflict with the single Bitnami guide of
  CAT-11a: each recipe page carries its own tested class, not the same text
  under another search term.

  Related: CAT-11, CAT-37c.

  - Test: `catalog/test_catalog.py` (`test_recipes`)
  - Since: #283, #299, #300, #354, #363, #368; examples layout removed: #372

- CAT-37a: The build MUST fail when a file of a CAT-37c page cannot be
  fetched or is missing.

  `catalog/build` resolves `main` of kadet-hub/recipes to a commit and
  fetches each recipe's README, `init.yml` and the classes they name from
  `raw.githubusercontent.com` at that commit with `curl -f`, as it reads
  the previous `catalog.json`, and copies them into the site's
  `assets/classes/`; the recipe templates stop the build with `errorf`
  when one is missing. The API lookups of the build degrade to a warning
  because the page stays usable without a star count or a README; a
  recipe page without its class has nothing to copy. A failed build stops
  the release's catalog job before the Pages upload, so the previous site
  stays live, as with CAT-11d. With `CATALOG_OFFLINE=1` the build reads
  the files from `$CATALOG_RECIPES/inventory/classes/`, with `recipes.sha`
  and a `recipes/<name>/` directory per recipe, so the tests use fixtures
  and a local checkout can be previewed.

  Hugo's `resources.GetRemote` would fetch from the templates instead. Its
  file cache keeps a fetched file without expiry unless `maxAge` is set,
  and the offline switch would need an environment variable allowed
  through `security.funcs.getenv`; the build script already owns network
  access and the offline fixtures. Neither variant uses `actions/cache`
  (GI-10).

  - Test: `catalog/test_catalog.py` (`test_recipe_file_missing_fails_the_build`, `test_build_fetches_recipes_at_main`)
  - Since: #283, #300, #368; kadet-hub/examples no longer fetched: #372

- CAT-37b: Every recipe page MUST have a Markdown variant (CAT-28) with
  the same facts and files, `/llms.txt` (CAT-16) MUST list it in a section
  "Recipes" after "Guides", and the Bitnami guide MUST link the recipe of
  every chart it names that has one.

  - Test: `catalog/test_catalog.py` (`test_recipes`, `test_llms_txt`)
  - Since: #283, #299

- CAT-37c: The site MUST have a page at `/recipes/<name>/` for every
  recipe of kadet-hub/recipes that has a content page with
  `layout: chart-recipe`. The page MUST show the source pinned by digest
  (a chart, a compose file as CAT-37e says, an image as CAT-37f says, or a
  release manifest as CAT-37g says), the proof level, the
  README section "Replaces" when the README has one, the prerequisites of
  its `Requires:` line and of the recipes it includes, the components and
  options the recipe deploys, the README section "Required parameters" before the include snippet,
  the include snippet, a fetch inventory pinned to the commit the page was
  built from with the commands that use it, the README sections "Settings",
  "Left out", "Renamed RBAC objects" and "Proof", the generators the recipe
  pins linked to their pages with version and digest, and a link to the
  recipe's folder at that commit. The build MUST fail when a file or line
  the page shows cannot be fetched or is missing.

  A recipe of kadet-hub/recipes rebuilds one Helm chart as a class
  directory, and that repository's CI compares it with the chart at the
  proof level its README states (RCP-23, RCP-13). Until recipes are
  published as OCI artifacts (RCP-31 there), a consumer fetches one through a
  fetch inventory with a `git` dependency pinned by commit (RCP-15). The
  page gives that dependency for the commit it was built from and links
  the repository README's "Using a recipe" for verifying the generators and
  raising the pin.

  A chart is shown as the `Source:` line gives it, `oci://<reference>:<version>`
  or, for a chart that only an HTTP repository publishes,
  `https://<repository>/<chart>:<version>`, each followed by `@sha256:` and
  the digest. The digest of an HTTP chart is the SHA-256 of the archive the
  repository's `index.yaml` lists (RCP-23 there, REC-7, REC-13). A recipe
  that includes another as `recipes.<other>` in its `init.yml` (REC-16)
  gets one more `git` dependency in the fetch inventory, for `<other>` at
  the same commit, because the compile stops without that class.

  A recipe names what the cluster needs once on its `Requires:` line
  (RCP-54 there), such as `strimzi` for kafka. The page lists these among
  the facts at the top, each linked to its own page when the site has one,
  because a reader has to install them before the recipe. Those of a
  recipe it includes as `recipes.<other>` follow (RCP-55 there), so keycloak
  lists `keycloak-operator`, `cert-manager` and `cnpg`, which its included
  `postgresql` requires. The list goes on with the `Requires:` entries of
  each prerequisite in turn, so rabbitmq
  lists `rabbitmq-cluster-operator` and then `cert-manager`, which the
  operator requires. A prerequisite without a page ends its branch,
  because the build fetches a README only for a recipe that has one. The fetch
  inventory does not pin them: the recipe does not include them, and
  their pages give the inventory for their own target.

  `catalog/build` resolves `refs/heads/main` of kadet-hub/recipes with
  `git ls-remote` and fetches from `raw.githubusercontent.com` at that
  commit with `curl -f`: the recipe's `README.md` and `init.yml`, the class
  of every component `init.yml` includes as `.<component>`, and the class
  of every option the README's Include snippet names as
  `recipes.<name>.<option>`. Fetching by commit keeps the files and the
  pinned `ref` the same when `main` moves during the build. Vendored files
  such as the CRDs are not fetched, because the page does not show them.
  The build copies the files to `assets/classes/recipes/<name>/`, the path
  a consumer fetches them to, and the commit to
  `assets/classes/recipes.sha`. With `CATALOG_OFFLINE=1` it reads both from
  `$CATALOG_RECIPES/inventory/classes/`, as in CAT-37a.

  The README sections are rendered from the README's Markdown the way Hugo
  renders content, which drops raw HTML, so the content page does not
  repeat the tables. The lead is the README's first paragraph. The
  template stops the build with `errorf` when a class, the `Source:` or
  `Level:` line, the Include snippet or the section "Required parameters"
  is missing. The content page's front matter holds title, description,
  `layout` and `lastmod`, and CAT-37b and CAT-11g apply as to every recipe
  page.

  The template reads each class and `init.yml` as YAML by its extension.
  Given only the text, `transform.Unmarshal` guesses the format, and it
  read homepage's `kubernetes.yml`, whose first comment has a comma before
  any colon, as CSV and stopped the build.

  "Required parameters" names the values the target must set, such as
  miniflux's two password refs, or says that there are none (RCP-40
  there). A recipe leaves such a value unset, so the compile stops until
  the target sets it (RCP-19 there). The page shows the section as its
  own heading before "Include", so it is read before the snippet is
  copied.

  "Replaces" is the section a recipe that took over a kadet-hub/examples
  recipe has, with the objects and settings a target moving from that
  recipe gets differently (RCP-41 there). The page shows it right after
  the source and the level, because a reader who comes from the examples
  recipe needs it before anything else.

  Titles lead with the chart's software and "on Kubernetes" and go on
  with what the recipe deploys or how it was built (CAT-11j to CAT-11l),
  such as "cert-manager on Kubernetes, matched to its chart object by
  object". Descriptions
  lead with "<chart> Helm chart alternative:" and name Kapitan with
  Kubernetes. "Bitnami" appears only where the chart is a Bitnami chart,
  or where the recipe replaces a kadet-hub/examples recipe that stood in
  for one.

  Such a recipe keeps the queries CAT-11f routes to the examples page, so
  its description leads with them. The title names the project and the
  searched term without "without Bitnami". valkey replaces the stand-in
  for Bitnami's `redis` chart: "Valkey (Redis) on Kubernetes, the
  BSD-licensed fork in Kapitan", with a description that leads with
  "Bitnami redis Helm chart alternative:". external-dns-powerdns replaces
  the stand-in for Bitnami's `external-dns` chart, rebuilt from the
  project's own chart that only an HTTP repository publishes, and has a
  description that leads with "Bitnami external-dns Helm chart
  alternative:". postgresql replaces the stand-in for Bitnami's
  `postgresql` and `postgresql-ha` charts, rebuilt from CloudNativePG's
  chart `cluster`, and has a description that leads with "Bitnami
  postgresql Helm chart alternative:". It requires `cnpg`, the operator
  from the project's chart. keycloak replaces the stand-in for Bitnami's
  `keycloak` chart, designed on Keycloak's image (CAT-37f), and has a
  description that leads with "Bitnami keycloak Helm chart alternative:".
  It requires `keycloak-operator` and `cert-manager`. nextcloud, rebuilt
  from Nextcloud's own chart, which Bitnami has no counterpart for, has a
  description that leads with "Nextcloud Helm chart alternative:". The
  title "Valkey on
  Kubernetes without Helm" named neither Redis nor Bitnami, although
  CAT-11f sends the Redis queries and "valkey helm chart not bitnami" to
  the page. Moving those queries to the Bitnami guide was considered, but
  the guide only links the recipe, and the recipe page is what answers
  them.

  Related: RCP-1, RCP-15, RCP-19, RCP-23, RCP-40, RCP-41, RCP-54 (kadet-hub/recipes `docs/specs/recipes.md`), CAT-11f, CAT-37a.

  - Test: `catalog/test_catalog.py` (`test_chart_recipe`, `test_http_chart_recipe`, `test_recipe_prerequisite`, `test_compose_recipe`, `test_designed_recipe`, `test_recipe_file_missing_fails_the_build`)
  - Since: #342, #344, #347, #349, #354; HTTP chart: #363; prerequisites: #364;
    transitive prerequisites: #367; cnpg: #366; keycloak and its included
    recipes' prerequisites: #368; nextcloud: #402;
    authentik, blackbox-exporter, gitea, immich, jellyfin, n8n, netbox,
    ollama, open-webui and semaphore: #507; forgejo: #542; litellm,
    mattermost, qdrant, rocketchat, stirling-pdf and zulip, classes read
    as YAML: #577; langfuse, librechat and mlflow: #592

- CAT-37j: A heading of a recipe README section that the page shows MAY
  end in a fixed anchor, `## Left out {#bitnami-mongodb}`. The page MUST
  then give that section and its entry in "On this page" that anchor and
  show the heading without it; a heading without one keeps
  `s-<heading>`.

  A comment on an upstream issue links the section that answers it, and
  that link has to outlive a reworded heading (kadet-hub/outreach OUT-9).
  The anchor the page builds from the heading changes with its wording,
  and so does the one GitHub builds for the README. The page matches
  sections by their heading ("Include", "Left out", CAT-37c), so the
  anchor is stripped before the match. The anchor is lower-case letters,
  digits and hyphens.

  - Test: `catalog/test_catalog.py` (`test_recipe_fixed_anchor`, `test_chart_recipe`)
  - Since: #726
- CAT-37e: A CAT-37c page whose README `Source:` line is a GitHub file URL
  MUST show the source as a Docker Compose file with its repository,
  commit and path, linked to the file at that commit, and its sha256. It
  MUST show the README section "Mapping" and MUST NOT say that the recipe
  is compared with a chart. The `/recipes/` entry of CAT-37d MUST NOT
  either.

  The source type follows from the form of the `Source:` line, `oci://`
  for a chart and a GitHub blob URL pinned to a commit for a compose file
  (DEC-9, RCP-23 there). A compose recipe is at level `deploys` only: a
  compose file has no Kubernetes objects to compare with, so the proof is
  the deploy on kind and the smoke test (DEC-8, RCP-38, RCP-39 there). The
  "Mapping" section is the compose counterpart of "Settings" for what the
  file sets but the recipe renders differently. A `Source:` line in none
  of the forms of CAT-37c, CAT-37e, CAT-37f and CAT-37g stops the build as
  a missing one does.

  Titles lead with the application and "on Kubernetes", such as
  "Miniflux on Kubernetes, migrated from Docker Compose by Kapitan".
  Descriptions lead with "<application> Docker Compose to Kubernetes" and
  name Kapitan.

  Related: DEC-8, DEC-9, RCP-37 to RCP-39 (kadet-hub/recipes `docs/specs/recipes.md`), CAT-37c.

  - Test: `catalog/test_catalog.py` (`test_compose_recipe`, `test_recipes`, `test_recipe_file_missing_fails_the_build`)
  - Since: #343; paperless-ngx, pihole, searxng, uptime-kuma and
    vaultwarden: #507; umami: #519; actual, ejabberd and memos: #577;
    navidrome: #592; jitsi-meet: #635

- CAT-37f: A CAT-37c page whose README `Source:` line is an image
  reference MUST show the source as the container image the recipe is
  designed on, with its tag and digest. It MUST NOT say that the recipe
  is compared with a chart, and the `/recipes/` entry of CAT-37d MUST NOT
  either.

  A recipe designed in kadet-hub, for a project that ships no chart,
  Kustomize base or compose file, has the project's image as its source,
  written as `<registry>/<repository>:<tag>@sha256:<digest>` (DEC-9,
  DEC-11, RCP-23 there). It is at level `deploys` only, proven by the
  deploy on kind and the smoke test (RCP-44, RCP-45 there). Titles and
  descriptions follow CAT-37c. mysql, the first such recipe, replaces the
  kadet-hub/examples stand-in for Bitnami's `mysql` chart, so its
  description leads with "Bitnami mysql Helm chart alternative:". mongodb,
  the stand-in for Bitnami's `mongodb` chart, moved the same way, with
  "Bitnami mongodb Helm chart alternative:".

  mariadb, designed on the MariaDB Foundation's image, had no stand-in in
  kadet-hub/examples, but its README says it can replace Bitnami's
  `mariadb` chart in that chart's default architecture. Its description
  leads with "Bitnami mariadb Helm chart alternative:", because that chart
  is what readers search a replacement for. wordpress, designed on the
  Docker Official Image with mariadb included, follows it with "Bitnami
  wordpress Helm chart alternative:". memcached, designed on the Docker
  Official Image, follows it with "Bitnami memcached Helm chart
  alternative:".

  powerdns is the PowerDNS part of the kadet-hub/examples recipe
  `external-dns-powerdns`, which stood in for Bitnami's `external-dns`
  chart. PowerDNS itself replaces no Bitnami chart, so the description of
  its new page leads with "PowerDNS Helm chart alternative:". The external-dns part moved to
  kadet-hub/recipes under the name `external-dns-powerdns`, and its page
  `/recipes/external-dns-powerdns/` with it (CAT-37c, CAT-38a).

  kafka, the stand-in for Bitnami's `kafka` chart, moved the same way. It
  is designed on Strimzi's Kafka image, and its description leads with
  "Bitnami kafka Helm chart alternative:". It requires `strimzi`, the
  operator from Strimzi's chart (CAT-37c).

  rabbitmq, the stand-in for Bitnami's `rabbitmq` chart, moved the same
  way. It is designed on the Docker Official Image, and its description
  leads with "Bitnami rabbitmq Helm chart alternative:". It requires
  `rabbitmq-cluster-operator`, whose page is described in CAT-37g and which
  requires `cert-manager`.

  keycloak, the stand-in for Bitnami's `keycloak` chart, moved the same
  way. It is designed on Keycloak's image as a resource of the Keycloak
  Operator, and its description leads with "Bitnami keycloak Helm chart
  alternative:".
  It requires `keycloak-operator` and `cert-manager` and includes
  `postgresql` (CAT-37c).

  Related: DEC-11, RCP-23, RCP-44, RCP-45 (kadet-hub/recipes `docs/specs/recipes.md`), CAT-37c, CAT-37e.

  - Test: `catalog/test_catalog.py` (`test_designed_recipe`, `test_recipes`)
  - Since: #349, #352, #354; powerdns: #357; kafka: #364; rabbitmq: #367;
    keycloak: #368; mariadb: #509;
    wordpress: #511; memcached: #542; ghost, home-assistant, homepage and
    matrix-synapse: #577; stalwart: #592

## Recipe index and source filter

- CAT-37d: `/recipes/` MUST list the recipes of CAT-37c, each with its
  proof level.

  A recipe is compared with the chart or release manifest it rebuilds
  (CAT-37g), or deployed and smoke tested when its source is a compose
  file or an image (CAT-37e, CAT-37f).

  - Test: `catalog/test_catalog.py` (`test_recipes`)
  - Since: #342, #349, #368; one list: #372

- CAT-37g: A CAT-37c page whose README `Source:` line is a release manifest
  MUST show the source as the project's release manifest with its
  repository, tag and file, linked to the release asset, and its sha256.
  It MUST say that the recipe is compared with the manifest, not with a
  chart.

  A project that publishes a manifest with each release and no chart, such
  as `cluster-operator.yml` of rabbitmq/cluster-operator, gives the asset's
  URL as the source, `https://github.com/<owner>/<repository>/releases/download/<tag>/<file>`
  followed by `@sha256:` and the digest of the file (RCP-23 there). Its
  recipe is at level `deploys`, and `check` compares it with the
  manifest's objects at `renders` (RCP-59 there).

  Titles lead with the application and "on Kubernetes", such as
  "RabbitMQ Cluster Operator on Kubernetes from its release manifest".
  Descriptions lead with "<application> release manifest alternative:" and
  name Kapitan with Kubernetes.

  Related: RCP-23, RCP-59 (kadet-hub/recipes `docs/specs/recipes.md`), CAT-37c.

  - Test: `catalog/test_catalog.py` (`test_release_manifest_recipe`, `test_recipes`)
  - Since: #367

A reader who runs a Helm chart comes to `/recipes/` to find the recipe that
replaces it. Most queries of CAT-11f have this form, such as "<app> helm
chart" or "bitnami alternative <app>". The chart's name is often not the
recipe's: blackbox-exporter rebuilds `prometheus-blackbox-exporter`, and
postgresql rebuilds CloudNativePG's `cluster`. The entries named title,
description and proof level only, so the list did not say which chart or
version a recipe rebuilds. On the live site on 2026-11-12 the 55 entries
took 17,062 px at a width of 375 px, 19 screens of 900 px, with no way to
narrow them.

- CAT-37h: Every entry on `/recipes/` MUST name its source the way the
  recipe page does (CAT-37c, CAT-37e to CAT-37g), without digest and
  without commit.

  A chart keeps its version, since a reader compares it with the version
  they run. Digest and commit stay on the recipe page. In the list they
  add 40 to 64 hex characters per entry that no reader compares there. A
  compose recipe and one designed on an image do not say "chart", as
  CAT-37e and CAT-37f require of the entry.

  The line makes the unfiltered list longer. Built from kadet-hub/recipes
  at 04879f4, the page grew from 17,062 px to 21,711 px at 375 px and from
  10,212 px to 12,074 px at 1280 px, because a chart reference wraps on a
  phone. The field of CAT-37i is what shortens the list.

  - Test: `catalog/test_catalog.py` (`Site.test_recipe_sources_listed`)
  - Since: #681

- CAT-37i: `/recipes/` MUST have a field that shows only the entries whose
  text contains every word typed into it, and MUST say how many entries
  match.

  The text of an entry is what it shows: title, description, source
  (CAT-37h), proof level and version, compared in lower case. Words are
  split at spaces, `/` and `:`. So `bitnami/redis` finds valkey, whose
  description leads with "Bitnami redis Helm chart alternative", and
  `prometheus-community/prometheus-blackbox-exporter` finds
  blackbox-exporter by its chart. A word that starts with a digit, or with
  `v` and a digit, is taken as a version and ignored, and so is everything
  from an `@`. A recipe pins one chart version, and a reader who pastes a
  chart reference usually runs another.

  The query is kept in the URL as `?q=`, as on `/generators/` (CAT-8), so
  going back from a recipe page restores the list. The canonical URL stays
  `/recipes/` (CAT-11). When no entry matches, the page says so and links
  the Bitnami guide, the open recipe requests on `/wanted/` and the
  request form (CAT-41).

  The field is progressive enhancement in `site.js`, as the selector of
  CAT-34a is. Without JavaScript the field stays hidden and the list shows
  every entry with its source, which the browser's own find covers. The
  script only hides entries and writes the count with `textContent`, so it
  builds no markup from data (CAT-3).

  - Test: `catalog/test_catalog.py` (`Site.test_recipe_finder`, partial:
    the markup; the matching runs in the browser); manual: AC-47
  - Since: #681

- AC-47 (CAT-37h, CAT-37i): the fixture build's `/recipes/` names the
  source of every entry, and holds the hidden field, the count and the
  empty state with its three links. In Chrome at 375 px and 1280 px, light
  and dark, `bitnami/redis` leaves valkey, `prometheus-community/prometheus-blackbox-exporter`
  leaves blackbox-exporter, and the pasted chart reference
  `oci://quay.io/jetstack/charts/cert-manager:v1.19.0` keeps cert-manager.
  A word that matches nothing shows the empty state. The field is reached
  by Tab with a visible focus ring and has an accessible name, and Back
  from a recipe page restores the query. Check:
  `Site.test_recipe_sources_listed`, `Site.test_recipe_finder`; manual:
  browser run on the built site (2026-11-12).

## Listed recipes

- CAT-38: Once the index lists a recipe (REC-13), its CAT-37c page MUST
  keep its URL and take the README sections, the chart, the level and the
  generators from the latest version that is not yanked, read from its
  artifact by digest under the rules of CAT-7, instead of from `main`. The
  fetch inventory entry MUST pin `ghcr.io/kadet-hub/recipes/<name>` by
  version and digest (CON-4) in place of the commit, with the CON-5
  verification commands. The page MUST add the `renders` result of that
  version's scan record next to the README's level, the output
  capabilities with the `output_capabilities` line a consumer policy needs,
  the inventory backends of its record (REC-18) when it lists them, and
  every version. A version that is yanked, or that pins a yanked
  generator version, MUST show the reason and no fetch inventory entry.

  The page then shows what consumers fetch, not what `main` holds since.
  A generator yank is shown because the recipe still lists as not yanked
  (REC-13) while the consumer workflow fails on it.

  `catalog/build` fetches the layer of that version from
  `ghcr.io/<owner>/recipes/<name>` by digest, as it does for a generator
  (CAT-7). It unpacks the layer into `assets/classes/recipes/<name>/` in
  place of the files from `main`, with the `data` filter of Python's
  `tarfile`, which refuses absolute paths, `..` and links that leave the
  directory. A layer that cannot be fetched or unpacked stops the build,
  as a missing file does (CAT-37a). With `CATALOG_OFFLINE=1` the build
  reads it from `$CATALOG_ARTIFACTS/recipes/<name>.tar`. Relative links in
  the README sections point into kadet-hub/recipes at `source.sha`.

  The fetch inventory holds one `oci` dependency, for the recipe. It sets
  no `vars`, because CON-4 accepts nothing but `dependencies` there. The
  consumer workflow adds the recipes the record lists under `includes`
  (CON-7). Kapitan's `--fetch` reads no index, so for a version with
  includes the page names them and gives the commands that pull each of
  them by digest for a local compile (CON-6). The verification commands
  run `gh attestation verify` on the recipe and on each included recipe,
  and the page links "Verifying by hand" in `docs/consumers.md` for the
  index check of CON-5. The policy line names `compiled/<target>/*`,
  because the record leaves out the output paths (REC-13).

  The version list gives each version's date and digest, and the reason
  when the version or a generator version it pins is yanked. Only the
  latest version has a fetch inventory, the one under "Fetching it". A recipe whose versions are all yanked has no version to
  read the files from, so its page stays built from `main` and adds the
  version list.

  - Test: `catalog/test_catalog.py` (`ListedRecipe.test_page_from_the_artifact`, `ListedRecipe.test_fetch_inventory_and_verification`, `ListedRecipe.test_yanked_versions_and_generators`, `ListedRecipe.test_all_versions_yanked`, `ListedRecipe.test_layer_missing_fails_the_build`, `ListedRecipe.test_build_fetches_the_layer_by_digest`, `ListedRecipe.test_backends`)
  - Since: #399; included recipes left to the consumer workflow: #536;
    inventory backends: #544

- CAT-38a: A recipe listed under CAT-37d MUST show its latest version.

  valkey, mysql, mongodb, external-dns-powerdns, kafka, rabbitmq,
  postgresql and keycloak moved from kadet-hub/examples to
  kadet-hub/recipes under the same name. Each kept its content page, which
  switched to `layout: chart-recipe`, so its URL stayed. kadet-hub/examples
  has no recipes left, so two recipes of the same name from both
  repositories can no longer occur.

  The `/recipes/` entry of a recipe the index lists names its latest
  version that is not yanked after the proof level, and the recipe page
  names it among the facts at the top.

  - Test: `catalog/test_catalog.py` (`ListedRecipe.test_index_shows_the_latest_version`)
  - Since: #399; valkey moved: #345; mysql moved: #349;
    mongodb moved: #352; external-dns-powerdns moved: #363; kafka moved: #364;
    rabbitmq moved: #367; postgresql moved: #366; keycloak moved: #368;
    name clash check dropped: #372

- CAT-38b: `catalog.json` MUST carry `recipes[]` with `name`, `description`
  and `versions[]` holding `version`, `digest`, `yanked`, `level`, `chart`
  and `generators`, and `docs/consumers.md` MUST document these fields as
  CAT-34d does.

  Listed recipes are not cards on `/generators/` and do not count in its
  tag filter, `/kinds/` or `/compatibility/`. Those pages describe
  generators, and a recipe has no tags. The start page counts them under
  Recipes (CAT-67).

  Each pin in `generators` also carries `yanked`, the reason the index
  gives for that generator version, or `null`. A tool can then skip a
  recipe version that the consumer workflow rejects (CAT-38), as the jq
  example in `docs/consumers.md` does. A test runs that example against
  the fixture build, as for CAT-34d.

  - Test: `catalog/test_catalog.py` (`ListedRecipe.test_catalog_json`, `ListedRecipe.test_not_counted_with_generators`, `ListedRecipe.test_consumer_docs_lookup`)
  - Since: #399
