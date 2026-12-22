# Changelog

Changes to the consumer workflow that you notice when you move your pin of
`consumer.yml` to a later commit, newest first. The workflow here means
`.github/workflows/consumer.yml`, the actions `consumer`, `compile-diff`
and `compile-diff-comment`, `consumer/`, the GitLab template
`sandbox/gitlab-ci.yml`, `policy/consumer.schema.json` and the sandbox
image they run. Tool updates that Renovate merges on its own are in the
commit history of `sandbox/`.

Each index release ([`index-<serial>`](https://github.com/kadet-hub/registry/releases))
repeats the sections added since the previous one in its notes, and its
tag is the first commit to pin for them. The sections for #536 and #537
are older than that and appear in no release notes. Earlier changes are in
the commit history of the paths above.

## 2026-12-22: fetched dependencies stay inside the project (#NNN)

The workflow fails with a CON-1d finding when a symlink in your project
leads a dependency's `output_path` out of the project. Before, it deleted
and replaced the files at the symlink's target. A helm chart now unpacks
under the same limits as other archives (CON-1c): no links, at most 500 MiB.

If a run fails with CON-1d, replace the symlink with a directory or change
the `output_path`. Symlinks that stay inside the project keep working.

## 2026-11-05: included recipes come from the index (#536)

For each recipe the fetch inventory pins, the workflow adds the recipes its
index record lists under `includes`, at the listed version and digest, and
verifies them like a pin. A pin of an included recipe passes at the listed
digest and fails at any other with a CON-9 finding that names the pin.

Fetch inventories that pin included recipes at the listed digests pass
unchanged. Delete those pins: with them in place, the first update that
moves a parent without its included recipe, or the other way round, fails.

## 2026-11-05: compile diff of pull requests (#537)

New actions `compile-diff` and `compile-diff-comment` compile a pull
request's base and merge commit through the consumer flow and post the
diff of `compiled/` as one comment. Projects that do not add them see no
change. [Compile diff in pull requests](https://github.com/kadet-hub/registry/blob/main/docs/consumers.md#compile-diff-in-pull-requests)
shows how to add them.
