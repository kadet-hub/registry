# Kapitan generator marketplace: Catalog, Titles and search queries

Status: Approved
Code: `catalog/site/content/`, `catalog/seo_check.py`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: titles, descriptions and headings, the search queries a page is written for, and IndexNow.

Rules from other files that apply:
- [catalog-checks.md](catalog-checks.md) CAT-11d (what every built page must pass)
- [catalog-checks.md](catalog-checks.md) CAT-83a (raise `lastmod` when the text changes)

## Titles and search queries

- CAT-11: Every page MUST have a title of 30 to 65 characters, a meta
  description of 110 to 160 characters, one `h1` and an absolute canonical
  URL; the site MUST publish `sitemap.xml` with every generator page and a
  `robots.txt` that names it.

  The title limits and the upper limit of the description are the ones
  kapicorp/kapitan enforces for its documentation
  (`tests/test_docs_rendering.py`); here they are checked on the built
  HTML. Kapitan's lower limit of 50 was raised to 110, because Ahrefs' Site
  Audit reports shorter descriptions as too short. Its crawl of 2026-11-29
  reported 25 pages. A crawl of the live sitemap the same day found 25
  pages below 100 characters and 32 below 110, all of them generator, tag
  and kind pages and one weekly release post. A search of Ahrefs' help
  center finds no article on the issue, and third-party descriptions of the
  check name 110, so the floor is the higher value.

  Filtered views (`?tags=`, `?q=`) are `/generators/` and
  share its canonical URL. Generator pages carry schema.org
  `SoftwareSourceCode` as JSON-LD, which the CSP does not block because a
  data block is never executed. A generator description that leaves the
  title or description outside the limits is padded or cut by the
  template, not rejected at the gate. Below 110 characters the template
  appends "A Kapitan generator on kadet-hub, gate-checked and attested." and
  then "Each listed version comes with its inventory entry and the command
  that verifies it.", and it cuts the result at 160. Every description the
  manifest schema allows, 1 to 300 characters, therefore ends within the
  limits. Kind pages (CAT-29b) and the weekly release posts (CAT-36b) have
  113 and 106 characters of fixed text around their names. A tag page
  appends a sentence while its definition stays below 110 characters. No
  name in the index can therefore stop the deploy (CAT-11d).

  A generator page's title names what the generator writes, read from
  its tags: `<name> Kubernetes manifests from a Kapitan generator` for a
  generator tagged `kubernetes`, `<name> Terraform JSON from a Kapitan
  generator` for one tagged `terraform`. These are the outputs the gate
  checks as evidence for the two tags (CAT-13). A generator with both
  tags gets `<name> Kubernetes manifests and Terraform JSON from
  Kapitan`, because naming one output would hide the other. That title
  fits 65 characters only for a name of up to 12. A generator also tagged
  `clusters`, such as kind, k3d and talos, writes the configuration of a
  cluster rather than workloads, so its title reads `<name> cluster
  config from a Kapitan generator`. A name that already contains
  "kubernetes" drops the word from the output, `<name> manifests from a
  Kapitan generator`, because "kubernetes Kubernetes manifests" repeats
  it. Over 65 characters the
  title ends in "from Kapitan" instead, as for opentelemetry-operator. A
  generator with neither tag, or a name too long for both forms, keeps
  `<name> · Kapitan generator · kadet-hub` or, shorter,
  `<name> · Kapitan generator`, which has 59 bytes for the 39 characters
  REG-2 allows a name. Apart from the padding above, the description
  stays the generator's own, which lists the resources it renders.
  calico's has 158 characters, so a sentence about the output would get
  it cut at 160.

  The earlier title, `<name> · Kapitan generator · kadet-hub`, told a
  reader who knows Kapitan what the page is, and a searcher nothing about
  what they get. In Search Console, over the 90 days to 2026-11-20 with
  the site about five weeks old, five pages ranked in the top ten
  without a click:

  | Page | Impressions | Average position |
  |---|---|---|
  | `/generators/calico/` | 34 | 3.9 |
  | `/generators/cloudnative-pg/` | 21 | 6.8 |
  | `/guides/actions-runner-controller-dind/`, counted on its alias `/blog/actions-runner-controller-dind/` | 20 | 7.9 |
  | `/glossary/` | 11 | 6.5 |
  | `/generators/external-secrets/` | 10 | 6.9 |

  Most queries are anonymized. The known ones that reached generator
  pages name the software: "cloudnativepg", "kmcp", "prometheus
  operator", "kubevirt csi" and "cilium network policy generator". At
  these counts no click is a weak signal, and the new titles are not a
  measured fix. The guide and the glossary got new hand-written titles
  and descriptions in the same change (CAT-11f, CAT-13a).

  The title does not call a generator a Helm alternative. mutate patches
  a rendered chart and a generator tagged `helm` builds on one, so the
  claim would be wrong on their pages. For cloudnative-pg,
  "<name> Kubernetes manifests from Kapitan, a Helm alternative" would
  have 68 characters.

  - Test: `catalog/test_catalog.py`
    (`Site.test_generator_descriptions_padded_and_cut`; generator titles:
    `Site.test_generator_titles_name_the_output`); `catalog/seo_check.py`
  - Since: #45; generator titles that name the output: #725; the floor of
    110: #738

- CAT-11a: The home page MUST have a title of 50 to 60 characters and
  MUST carry schema.org `WebSite` and `Organization` as JSON-LD.

  Audit tools such as SEOptimer score a home page title below 50
  characters as too short and look for an identity schema; the
  `Organization` names kadet-hub, its logo and the GitHub organization as
  `sameAs`, without an address or phone number, which the site does not
  publish.

  The home page's title, `h1` and description, and the titles of guides
  about Kapitan, name Kapitan together with Kubernetes or Terraform; only
  the home page is tested. The titles of other guides, of recipe pages and
  of generated pages (generator, tag, kind, release digest) lead with the
  searched term instead and name Kapitan where it fits; post titles follow
  CAT-11n. On its own,
  "kapitan" completes in search suggestions to a restaurant and a border
  crossing, and "kadet" to a car (checked 2026-10-17 with Google's and DuckDuckGo's suggestion endpoints);
  "kapitan kubernetes" and "kapitan generator" are unambiguous. Guide
  titles lead with the term searched for, such as "ingress-nginx Gateway
  API migration" or "Bitnami alternatives".

  A guide that compares named tools leads with them, "<A> vs <B>", also
  where CAT-11f records another query for it, as in "Argo CD vs Flux" or
  "cdk8s vs Tanka vs Kapitan". A guide that surveys alternatives leads
  with its query, as "Helm alternatives for Kubernetes" does, although its
  rows hold "vs" queries too. The words after the colon say what the
  reader gets from the page. Titles of guides, recipe pages and generator
  pages name that result, not an anecdote or a detail from the text that
  only makes sense after reading it.

  The Bitnami guide is one page with a section per chart rather than a
  page per chart: near-identical pages per search term are doorway pages
  under Google's spam policies.

  - Test: `catalog/test_catalog.py`
  - Since: #196, #274, #279

- CAT-11f: The home page's title, `h1` and description MUST name Helm as
  what kadet-hub is an alternative to, and the description MUST also name
  Kustomize.

  kadet-hub wants to appear where Helm, Kustomize and Pulumi appear. The
  queries below complete in Google's or DuckDuckGo's suggestions (checked
  2026-10-19, the cert-manager and trust-manager row 2026-10-20, the
  kustomize, thanos and prometheus operator queries 2026-10-21);
  suggestions show that a query is made, not how often. A new
  page title or description SHOULD lead with one of them when the page
  answers it, and the list is rechecked when a page is added for a query
  not on it.

  | Query | Answered by |
  |---|---|
  | helm alternatives kubernetes | home page, guide "Helm alternatives for Kubernetes that render the same app" |
  | kustomize alternatives | home page, same guide |
  | pulumi vs helm | same guide |
  | helm vs helmfile (also "helmfile vs helm"), helm chart vs helmfile, helm umbrella chart vs helmfile (checked 2026-10-22) | same guide, section #helmfile |
  | helmfile environments (also "helmfile environments example", "helmfile multiple environments"), helmfile secrets example, helmfile release needs (also "helmfile needs"), helmfile alternatives (checked 2026-11-05) | blog post "Helmfile vs Kapitan: per-environment values and release order", sections #environments, #secrets and #needs for the first three |
  | kubernetes multiple environments, helm multiple environments, helm values per environment, kustomize multiple environments (Google's suggestions, checked 2026-11-05) | blog post "Kubernetes multiple environments with a diff for every promotion", section #helm-kustomize for the last three |
  | cdk8s vs helm, cdk8s vs kustomize, cdk8s vs pulumi, grafana tanka vs helm | guide "Helm alternatives for Kubernetes that render the same app", guide "cdk8s vs Tanka vs Kapitan: which to pick for Kubernetes config" |
  | kustomize vs helm (also "helm vs kustomize"), kustomize vs helm charts, helm chart vs kustomize, helm template vs kustomize | guide "Helm vs Kustomize vs Kapitan: where each saves work on one app" |
  | helm vs kustomize vs jsonnet, helm vs kustomize vs terraform | guide "Helm vs Kustomize vs Kapitan: where each saves work on one app" |
  | bitnami alternative | guide "Bitnami alternatives, chart by chart" |
  | thanos helm chart not bitnami, thanos bitnami alternative, prometheus operator helm chart bitnami | guide "Bitnami alternatives, chart by chart" |
  | bitnami alternative postgres, cloudnativepg vs bitnami | guide "Bitnami alternative for Postgres: moving to CloudNativePG", `/recipes/postgresql/` |
  | bitnami alternative redis, bitnami alternative kafka | `/recipes/valkey/`, `/recipes/kafka/` |
  | postgres, redis, keycloak, rabbitmq or kafka helm chart without bitnami (also "not bitnami", "bitnami alternative"), valkey helm chart not bitnami | the matching `/recipes/<name>/` page, `/recipes/valkey/` for redis |
  | mysql helm chart not bitnami, bitnami mysql alternative, bitnami alternative mongodb | `/recipes/mysql/`, `/recipes/mongodb/` |
  | nextcloud helm chart, nextcloud helm chart bitnami (checked 2026-11-02) | blog post "Nextcloud Helm chart: Bitnami subcharts and Kapitan" |
  | kubernetes configuration management tools | guide "cdk8s vs Tanka vs Kapitan: which to pick for Kubernetes config" |
  | timoni kubernetes, timoni bundle (checked 2026-11-05) | blog post "Timoni vs Kapitan: CUE schemas and bundles pinned by digest" |
  | kcl kubernetes, kcl kubernetes example (checked 2026-11-05) | blog post "KCL vs Kapitan: typed schemas and locked modules on one app" |
  | external secrets operator vault (also "external secrets operator vault example", "external secrets operator vault approle"), external secrets operator rotation (checked 2026-11-05) | blog post "External Secrets Operator with Vault AppRole and Kapitan refs" |
  | openbao kubernetes auth (also "openbao kubernetes authentication", "openbao kubernetes auth method"), openbao policy example (checked 2026-11-25) | blog post "Kapitan refs in OpenBao: CI and pods reveal without a gpg key", sections #kubernetes-auth for the first and #policies for the second |
  | ingress nginx retirement replacement, ingress nginx gateway api migration | guide "ingress-nginx Gateway API migration for Kapitan targets" |
  | kubectl dry run server side, kubectl dry run server vs client, kubeconform github action | guide "kubectl dry run server-side in CI on a bare kube-apiserver" |
  | kubeconform vs kubeval, helm lint vs kubeconform, kubelinter vs kubeconform (checked 2026-10-22) | same guide, section #kubeval-helm-lint-kube-linter |
  | kubectl wait for condition (checked 2026-11-02) | blog post "kubectl wait for condition fails on null conditions" |
  | kubectl validate crd | guide "kubectl validate CRD with a throwaway API server" |
  | kustomize json patch add, kustomize add annotation, service appprotocol, kubernetes trafficdistribution (checked 2026-10-21), kustomize json patch add to array (checked 2026-11-29) | guide "Kustomize JSON patch add for nine fields charts leave out", one section per chart |
  | kustomize patch tolerations, kustomize patch nodeselector, kustomize patch add label, ipfamilypolicy requiredualstack, kubernetes service ipfamilypolicy, cilium ingress ipv6 (checked 2026-10-22) | same guide, sections #consul-hook-job-tolerations, #apisix-ingress-controller-pod-labels and #cilium-ingress-ipfamilypolicy |
  | cosign verify-attestation, gh attestation verify, slsa provenance attestations | guide "cosign verify-attestation vs gh attestation verify" |
  | docker tag and digest (also "docker tag digest"), docker image tag and digest (checked 2026-11-02) | blog post "Docker tag and digest: which one Kubernetes runs" |
  | docker compose and kubernetes, docker compose vs kubernetes (also "kubernetes docker compose"), miniflux docker compose, miniflux kubernetes (checked 2026-11-05) | blog post "Docker Compose and Kubernetes files compiled from one class", section #gaps for the second; `/recipes/miniflux/` also answers the last |
  | renovate automerge (also "renovate bot automerge", "renovate auto merge"), renovate automerge github (checked 2026-11-02) | guide "Renovate automerge with required reviews on GitHub" |
  | argocd config management plugin, argocd cmp plugin, argocd cmp sidecar, argocd sidecar plugin (checked 2026-11-05) | blog post "Argo CD config management plugin for Kapitan" |
  | open webui searxng (also "openwebui searxng", "openwebui searxng 403"), open webui web search searxng, open webui kubernetes, ollama + open webui kubernetes, searxng kubernetes (checked 2026-11-04) | blog post "Open WebUI with SearXNG web search and local Ollama models"; `/recipes/open-webui/` and `/recipes/searxng/` also answer the kubernetes queries |
  | self hosted google photos alternative (also "google photos alternative self hosted", "self hosted google photos replacement"), immich kubernetes (also "immich k8s"), immich kubernetes deployment, immich pgvector, immich reverse geocoding, immich smart search, immich backup database (also "immich database backup location"), immich backup and restore (checked 2026-11-05) | blog post "Self-hosted Google Photos alternative: Immich on Kubernetes"; `/recipes/immich/` also answers the kubernetes queries |
  | matrix synapse federation, matrix federation setup, synapse federation port, synapse well known (also "matrix synapse well known"), matrix synapse kubernetes (checked 2026-11-07) | blog post "Matrix Synapse federation: well-known delegation and TLS on 443"; `/recipes/matrix-synapse/` also answers the kubernetes query |
  | n8n queue mode (also "n8n queue mode kubernetes", "n8n queue mode worker"), n8n worker kubernetes (checked 2026-11-12) | blog post "n8n queue mode on Kubernetes: the webhook waits for a worker"; `/recipes/n8n/` also answers the kubernetes queries |
  | wordpress kubernetes, ah00072 make_sock could not bind to address (also "permission denied ah00072 make_sock could not bind to address 80"), ip_unprivileged_port_start (checked 2026-11-12) | blog post "WordPress on Kubernetes under Pod Security restricted"; `/recipes/wordpress/` also answers the first |
  | gvisor sandbox | guide "gVisor sandbox for untrusted pull request code on GitHub Actions" |
  | kyverno chainsaw, chainsaw test kubernetes, kubernetes e2e testing, kubernetes end to end testing, kind cluster github actions | blog post "Kyverno Chainsaw e2e tests that fail fast on a broken pod" |
  | kindest node (also "kindest node image", "kindest node images"), kindest node version, kind node image, kind node image version, kind custom node image, kind build node image, kind ensuring node image stuck (checked 2026-11-03) | blog post "kindest/node images: picking the version for your kind release", sections #kind-build-node-image for the custom and build queries and #ensuring-node-image-stuck for the last |
  | talos machine config, talos machine config example, talos machine config patch, talos machine config network, talos machine config schema | guide "Talos machine config for Kubernetes from a Kapitan inventory" |
  | talos homelab, talos network policy (also "talos linux network policy"), talos linux docker (checked 2026-11-05) | blog post "Talos homelab: machine configs and apps compiled together", sections #talos-network-policy and #talos-in-docker for the last two |
  | argocd vs flux (also "flux vs argocd", "argo cd vs flux") | guide "Argo CD vs Flux: sync time and drift handling measured" |
  | helm vs argocd, kustomize vs helm vs argocd, kustomize vs argocd | same guide |
  | kubernetes cluster add-ons (also "kubernetes cluster addons"), external secrets kubernetes provider (also "external secrets operator kubernetes provider"), velero s3 compatible storage (checked 2026-11-05) | blog post "Kubernetes cluster add-ons with one set of shared values", sections #external-secrets-with-the-kubernetes-provider and #velero-with-s3-compatible-storage for the last two |
  | gvisor vs docker (also "docker vs gvisor", "gvisor docker runtime") | guide "gVisor sandbox for untrusted pull request code on GitHub Actions", section #gvisor-vs-docker |
  | write your own helm chart, how to write helm charts, kube prometheus stack alternative (checked 2026-10-22) | guide "Writing a Helm chart vs Kapitan: three charts rebuilt", section #kube-prometheus-stack-alternative for the last |
  | helm chart vs operator, operator vs helm chart, kubernetes operator vs helm chart, k8s operator vs helm chart (checked 2026-10-22) | guide "Helm chart vs operator: PostgreSQL failover and config changes" |
  | helm vs terraform, helm chart vs terraform, kubernetes manifests terraform | guide "Helm vs Terraform for Kubernetes, and Kapitan for both" |
  | kustomize patch env variable, kustomize patch environment variable, kustomize patch add env var (checked 2026-10-21) | guide "Kustomize patch env variable with valueFrom by container name", sections #keda-http-add-on-env and #crossplane-env-secret |
  | patch helm chart, patch helm chart with kustomize, kustomize patch helm chart, helm patch chart, modify helm chart, edit helm chart | guide "Patch a Helm chart without forking it" |
  | kustomize delete resource, kustomize patch delete resource, kustomize remove resource (checked 2026-10-21) | guide "Kustomize delete resource: Kyverno PDBs and ESO webhooks", sections #kyverno-pdb and #external-secrets-webhooks |
  | helm post renderer, helm post renderer kustomize, helm post renderer argocd, kustomize helm charts, argocd kustomize helm, flux helmrelease postrenderer patch example | guide "Patch a Helm chart without forking it" |
  | kube prometheus stack dashboards, kube prometheus stack default dashboards, kube prometheus stack default grafana dashboards (checked 2026-10-21) | guide "kube-prometheus-stack default Grafana dashboards, one by one", section #disable-default-dashboards |
  | kustomize helm chart generator, kustomize render helm chart, kustomize enable helm, kustomize helm values file, kustomize helm argocd, render helm chart locally | guide "Patch a Helm chart without forking it", section "Kustomize with helmCharts" |
  | cert-manager helm chart, helm chart initcontainers, trust-manager helm chart, cert manager trust manager helm chart | guide "cert-manager Helm chart initContainers and trust-manager issuer" |
  | actions runner controller dind, github actions runner controller dind, gha runner scale set dind (checked 2026-10-21) | guide "Actions Runner Controller dind: override the hardcoded image", section #arc-dind-image |

  The two requests that guide answers, "cert-manager helm chart
  initcontainers" and "trust-manager custom issuer", complete in neither
  engine. Its sections keep the fixed anchors `#cert-manager-initcontainers`
  and `#trust-manager-custom-issuer`, so that a link to a section, from
  cert-manager/cert-manager#6071 or cert-manager/trust-manager#778 for
  example, stays valid when a heading changes.

  One page answers a query first, and its title leads with it, or, for a
  post, its title or description names it (CAT-11m). Other pages
  on the topic link to that page instead of competing with it. The
  Bitnami guide is that page for the generic query, the PostgreSQL guide
  for PostgreSQL, and `/recipes/` lists the tested recipes. The guide on
  Kapitan inputs is titled for that choice, so "helm vs kustomize" queries
  go to the guide that compares the tools on one app. CAT-11m checks the
  titles against the table.

  "kapicorp" is not a target: the people who search it know Kapitan
  already, and a page ranking for it could be taken for kapicorp's own.

  - Test: `catalog/test_catalog.py` (`test_home_identity_schema_and_title`)
  - Since: #284, #287, #288, #290, #291, #297, #298, #299, #304, #312, #313, #314, #315, #316, #318, #319, #320, #323, #324, #329, #331, #444, #539, #538, #556, #725

- CAT-11g: Every guide and recipe, the quickstart, `/try/`, `/about/`,
  `/glossary/`, `/imprint/` and `/privacy/` MUST carry `lastmod` in its
  front matter, the day its text last changed (CAT-83a). A guide, a
  recipe, the quickstart and `/try/` MUST carry schema.org `TechArticle` JSON-LD
  with the day of the page's sitemap `lastmod` (CAT-83) as
  `dateModified`.

  The quickstart is a step-by-step tutorial like the guides, and until this
  change it carried no JSON-LD.

  Without a date, guides and recipes were the only content pages without
  `<lastmod>` in the sitemap and without JSON-LD (55 of 110 pages had
  none). The date is in the front matter because `catalog/build` copies
  the site to a work directory, where Hugo has no Git history to read.
  Hugo would otherwise take `lastmod` as `date` too, which orders lists;
  `[frontmatter] date` names `date` and `publishDate` only, so guides and
  recipes keep their order by title.

  - Test: `catalog/test_catalog.py` (`test_guides_and_recipes_dated`,
    `LastmodRules.test_content_pages_carry_their_dates`)
  - Since: #322; the quickstart: #738; the other four pages: #745; `/try/`: #796

- CAT-11h: A guide, recipe or post that names a listed generator as
  "`<name>` generator" MUST link that generator's page there.

  The posts and guides are where search traffic arrives, the generator
  pages are what kadet-hub lists. A name in running text without the link
  leaves the reader one search away from the page.

  - Test: `catalog/test_catalog.py` (`test_generator_mentions_linked`)
  - Since: #322

- CAT-11i: The site MUST serve the IndexNow key `9402a7122cd662ad840c013f9c6f7906` as
  `/9402a7122cd662ad840c013f9c6f7906.txt`, a file whose only content is the key.

  IndexNow lets a site tell Bing, Yandex and the other participating
  engines that URLs are new or changed, instead of waiting for a crawl.
  An engine accepts a submission only when the key it names is served
  from the same host. The key is public by design; it proves control of
  the host, not of an account. kadet-hub/outreach submits the URLs from
  `sitemap.xml` (OUT-14 there). A new key needs both places changed.

  - Test: `catalog/test_catalog.py` (`test_indexnow_key`)
  - Since: #325

- CAT-11j: A hand-written title MUST NOT set Kapitan against another tool
  by a contrast such as "without Helm, with Kapitan", "not with Helm",
  "Kapitan, not Helm", "instead of" or "rather than", and MUST NOT
  contain an en or em dash.

  Hand-written titles are the `title` of every page under
  `catalog/site/content/`: posts, guides, recipe pages and the pages of
  the site's sections. Titles a template or the content adapter writes
  (generator, tag, kind, release digest) are left to their template.
  Before this change 37 of the 55 recipe titles read "<name> on Kubernetes
  without Helm, with Kapitan" or "without Docker Compose, with Kapitan".
  A title names what the page shows; where the page compares tools, the
  comparison is in its text.

  - Test: `catalog/test_catalog.py` (`test_titles`)
  - Since: #651, #652, #653

- CAT-11k: Outside the searched term a hand-written title leads with, no
  three words in a row MUST appear in more than two hand-written titles.

  Many titles ended the same way: "from one Kapitan inventory" in three
  posts, "<name> on Kubernetes with Kapitan" in 18 recipe titles, and the
  stack posts with ", from Kapitan recipes" and ", tested on kind". The
  check compares lower-case words without punctuation. The searched term
  is the CAT-11f query a title leads with (CAT-11m), for a comparison its
  "<A> vs <B>" up to the first colon or comma (CAT-11a), and, for a recipe
  page, the software followed by "on Kubernetes" (CAT-37). It counts as
  one placeholder word, so the words right after different terms still
  count: three recipe titles that each go on with "with Kapitan" fail. A floor like this
  keeps the commonest repetition out; it does not make titles varied on
  its own, which stays a review question.

  - Test: `catalog/test_catalog.py` (`test_titles`)
  - Since: #651, #653

- CAT-11l: A colon followed by a list, with a comma and a final "and" or
  "or" after the colon, MUST NOT appear in more than three hand-written
  titles.

  "Helmfile vs Kapitan: environments, secrets and release order" was the
  shape four titles had before this change.

  - Test: `catalog/test_catalog.py` (`test_titles`)
  - Since: #651, #653

- CAT-11m: Every page the table of CAT-11f names by its title MUST carry
  exactly that title. A guide's title MUST lead with one of the queries of
  the rows that name it or, for a comparison, with "<A> vs <B>" (CAT-11a).
  A post MUST contain one of those queries in its title or its description.

  "Leads with" compares the words of query and title in lower case,
  without punctuation and without "a", "an", "the", "on", "in", "for",
  "with", "to" and "of", run together, so "Immich on Kubernetes" leads
  with "immich kubernetes", "Argo CD config management plugin" with
  "argocd config management plugin", and a plural with its singular.
  "Contains" compares the same way anywhere in the text. A post may lead
  with its point instead of the query (CAT-11n), and the description, the
  snippet search engines show under the title, carries the query then. A
  row that says "same guide" or "same post" names the page of the row
  above it. Before this change the table named four pages by a shorter
  form of their title, and three titles led with neither one of their
  queries nor a comparison, such as "kubectl server-side dry run in CI,
  without a cluster" for "kubectl dry run server side".

  - Test: `catalog/test_catalog.py` (`test_titles`)
  - Since: #651

- CAT-11n: A post's title MAY be pointed, opinionated or a teaser. Every
  claim it makes MUST be one the post itself proves.

  A post argues a point from what was built and measured, and a title
  that states the point gets read. A claim the text does not back would
  publish something unproven under kadet-hub's name. The contrast
  template of CAT-11j and the limits of CAT-11k and CAT-11l apply to
  posts as to every other title.

  - Test: manual: the review of the post checks each claim of its title
    against the text
  - Since: #651


- CAT-11o: A guide or post whose title or description contains a query
  from the table of CAT-11f MUST link to a page that row names, unless it
  is that page.

  CAT-11f gives each query one page and asks the others on the topic to
  link to it instead of competing with it. This makes that sentence a
  check. A row's pages are its guides and posts by title and its
  `/recipes/<name>/` paths; a link to any of them counts. Only queries of
  two or more words count, because a row such as "postgres, redis, ...
  helm chart without bitnami" splits at its commas into single words. A
  row that names "the matching" recipe names no fixed page and is left
  out. On 2026-11-23 all 54 guides and posts met it.

  - Test: `catalog/test_catalog.py` (`test_query_owners_linked`)
  - Since: #724
- CAT-11p: The guides `actions-runner-controller-dind`,
  `cert-manager-helm-chart-patches` and `kustomize-json-patch-helm-chart`
  MUST show a fix that works without Kapitan, as a code block, before
  their first `h2`.

  A reader who searches for the fix may not use Kapitan. Under their old
  `/blog/` URLs these three had the most Google impressions of the moved
  guides (Search Console, 1 October to 28 November 2026). Each opens with
  a Kustomize patch over `helm template` that the page's own tests or a
  recorded run cover. The Kapitan version follows.

  The three guides are also listed under `answer_first` in
  `catalog/seo_rules.json`, with the start of the code block. The checker
  of CAT-11d finds that block on the built page before the first `h2`
  other than "On this page", so `seo-guard` holds a change to a guide
  to the list of the base commit (CI-5).

  - Test: `catalog/test_catalog.py` (`test_guides_answer_first`: the first
    code block comes before the first `h2` and is a `kustomization.yaml`
    with no `parameters:` of an inventory); `catalog/seo_check.py`
    (`answer_first`), `test_seo_rules_find_violations`
  - Since: #731; `answer_first`: #735
