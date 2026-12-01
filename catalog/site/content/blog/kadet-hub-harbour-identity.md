---
title: "The kadet-hub catalog is in a harbour now"
date: 2026-12-01
description: "kadet-hub.org has a new look. If you visited a few weeks ago and come back today, the catalog you remember has moved and everything around it is redrawn. This is what changed and where to find it."
---

kadet-hub.org has a new look. If you visited a few weeks ago and come back
today, the catalog you remember has moved and everything around it is redrawn.
This is what changed and where to find it.

## The catalog moved to `/generators/`

The home page is no longer the list of generators. It is a start page now, and
the catalog lives one path deeper, at `kadet-hub.org/generators/`, with its own
search and tag filters [1]. The home page has a search box too, so a generator
name still finds you what you want from the front door [2]. The set of
generators and recipes did not change. This is the same catalog under a new
address and a new skin.

## The page that walks a compile across a harbour

The start page carries the part of the redesign that pays for itself: a figure
that tells the whole kadet-hub story as one cargo moving through a harbour [3].
It plays in five stations, and you can play it or open the whole scene at once
[2].

1. Inventory. The harbour office. Your project, the classes it sets, the two
   generators it pins by version and digest.
2. Verify. The customs gate. The recorded attestation check on those pins.
3. Fetch. The crane. The two containers pulled by digest.
4. Generators. The ship. `kapitan compile` turns the cargo into files.
5. Output. Two islands. The Kubernetes manifests and the Terraform JSON come
   out at the far shore.

The two containers are the same through all five stations, and every command
and output line is taken from one recorded compile [3]. Below the figure, a
field lets you type your own bucket and region and watch three output excerpts
change in place [1].

## What the new identity looks like

The site sits on a cool near-white ground, with indigo and teal and an orange
accent that marks the verify step, the primary button and failure paths [4].
It sets the running text in Sora and Manrope, self-hosted, and the mark is an
isometric cube with a K on it, which is also the favicon [1] [3]. Light and
dark are both there, and the colours follow the one you use [3].

The pages inside the catalog changed too. Pages now open with a header band,
most with a small line drawing for the section, the six guide diagrams stay
Graphviz and are redrawn in the new type, and command panels stop wrapping
from 48rem up, break at spaces below that, and shorten long digests to a
readable form [1] [3].

## When this landed

The look was specified on 2026-11-22 in
[registry#707](https://github.com/kadet-hub/registry/pull/707). The build that
replaces the previous `Chart Room` direction merged as three pull requests,
[#712](https://github.com/kadet-hub/registry/pull/712),
[#710](https://github.com/kadet-hub/registry/pull/710) and
[#711](https://github.com/kadet-hub/registry/pull/711), early on 2026-11-23
[1]. The newest index release,
[index-148 of 2026-11-22](https://github.com/kadet-hub/registry/releases/tag/index-148),
predates those merges, so it is not the build that deployed the new look [5].
The live start page and the catalog confirm the
change is in place [2].

## Sources

Read 2026-11-30 through Firecrawl. Where a passage carries the claim, it is
quoted.

1. The Harbour visual-identity and start-page implementation, with the spec
   status of each requirement set to `Since: #710`. Claims: the identity, the
   catalog at `/generators/`, the home search, the header band and spot
   drawings on inner pages, the code-panel wrapping and shortened digests.
   <https://github.com/kadet-hub/registry/pull/710>
   > "Visual identity: ... The token tables as `light-dark()` pairs, every
   > colour a token ... Sora and Manrope as WOFF2 ... The cube mark as favicon.
   > ... Start page and catalog: Hero with one search form ... The catalog at
   > `/generators/` with its own title ..."
2. The live kadet-hub.org start page and the live catalog, read 2026-11-30.
   Claims: the change is deployed, the start page shows the five-station figure
   with Play and Show whole harbour, and `/generators/` is the catalog.
   <https://kadet-hub.org/>
   > "Below, one recorded compile crosses the harbour, from the inventory to
   > the files. ... One compile in five stations ... Show whole harbour ...
   > Play ... 1 Inventory Harbour office 2 Verify Customs gate 3 Fetch Crane
   > 4 Generators Ship Kapitan 5 Output Two islands"
   <https://kadet-hub.org/generators/>
   > "Search generators Filter by tag ... Generators ... argocd ... 1.2.0"
3. The Harbour spec. Claims: `/` becomes a start page and the catalog moves to
   `/generators/`, the figure is five stations of one cargo story drawn from a
   recorded run, the live edit substitutes bucket and region into three output
   excerpts, inner pages get a head band and a spot drawing each, the six guide
   diagrams stay Graphviz, code panels stop wrapping and shorten digests, and
   the mark is an isometric cube with the K, in light and dark tokens.
   <https://github.com/kadet-hub/registry/pull/707>
   > "Visual identity: light and dark tokens, Sora and Manrope self-hosted, an
   > isometric cube with the K as the mark. Start page: `/` becomes a start
   > page, the catalog moves to `/generators/`. The harbour figure: five
   > stations tell kadet-hub's consumer flow on the helm-vs-terraform example
   > as one story. ... through `kapitan compile` and out to the Kubernetes and
   > Terraform outputs. ... The live edit: bucket and region substituted into
   > three output excerpts in the browser. ... a head band, most with a small
   > spot drawing per section ... Code panels: no wrapping from 48rem ...
   > Diagrams: the six guide diagrams stay Graphviz ..."
4. The reference-drawings commit message of #708, which records the chosen
   palette. Claims: near-white ground, indigo and teal, orange for the verify
   step, primary button and failure paths, Sora and Manrope, isometric cube
   mark, light and dark tokens.
   <https://github.com/kadet-hub/registry/pull/708>
   > "Harbour replaces Chart Room: a cool near-white ground, indigo and teal,
   > orange for the verify step, the primary button, failure paths and one
   > accent per spot drawing, Sora and Manrope, and an isometric cube as the
   > mark, with light and dark tokens for the site and the scene."
5. The current index release, read through the GitHub API.
   Claims: `index-148` is named "Index serial 148" and was published
   2026-11-22T21:12:25Z.
   <https://github.com/kadet-hub/registry/releases/tag/index-148>
   > "tag_name": "index-148", "name": "Index serial 148", "published_at":
   > "2026-11-22T21:12:25Z"

   Note: the three implementation pull requests merged at 03:29, 03:48 and
   04:04 UTC on 2026-11-23, after that publish timestamp, so index-148 is the
   current index release rather than the build that deployed the new look. The
   live pages in source 2 show the look in place.
