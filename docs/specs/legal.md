# Kapitan generator marketplace: Legal

Status: Approved
Code: `TERMS.md`, `SECURITY.md`, `catalog/site/content/privacy.md`, `catalog/site/content/imprint.md`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

## Legal

The marketplace is run by a private person in Germany, without payment
and without a company. It republishes reviewed third-party code under its
own registry namespace, which is the main legal exposure: under German case
law a provider who checks content and presents it as part of its own
offering can be held to have adopted it (BGH I ZR 166/07). The texts below
describe the generators as third-party work, offer a takedown route and
state what the review does not promise. No lawyer reviews them
(DEC-51), so they carry no "draft pending legal review" marker.

The imprint names the operator by full name, with the c/o address of
the address service impressum-ohne-adresse.de in Eppelheim as the
postal address. § 18(1) MStV requires the real full name. The operator's
private address is not published. On 2026-11-28 the operator confirmed
that the service's written confirmation is at hand: its staffed reception
accepts court and authority letters for the operator, a private person. A
mail-forwarding address or PO box would not suffice. The document is not
in the repository (formerly OQ-2). The privacy notice identifies the
controller as the operator named in the imprint and gives `privacy@` as
the contact. It does not repeat the name. The e-mail
addresses are the role addresses `contact@`, `privacy@`, `abuse@` and
`security@kadet-hub.org`, which the operator routes.

- LEG-1: The site MUST have a privacy notice at `/privacy/` and an imprint at
  `/imprint/`, both linked from every page's footer.

  The privacy notice names GitHub Pages as host, its access logs with IP
  addresses, the US transfer under the EU-US Data Privacy Framework, that
  the site loads no scripts, styles, fonts or images from other origins,
  what the visitor counter on the operator's own GoatCounter instance
  receives (catalog spec CAT-25), that the site sets no cookies and writes
  `localStorage` only when the visitor uses the theme toggle or shares a
  post on Mastodon (catalog spec CAT-36d), and the rights under GDPR
  Articles 15 to 21. Whether §5 DDG requires an imprint
  for an unpaid project is unsettled. §18 MStV likely requires name and
  address, so the page exists either way.

  - Test: `catalog/test_catalog.py` (`test_legal_pages_and_notices`)
  - Since: #48, this change

- LEG-1a: The imprint MUST state that the operator does not take part in
  dispute resolution before a consumer arbitration board, and MUST carry
  short notices on liability for own content, liability for links and
  copyright.

  The consumer dispute statement is mandatory only for traders (§ 36
  VSBG); stating it costs nothing and answers the question before it is
  asked. The liability and copyright notices follow the common German
  imprint structure. They do not widen or narrow liability beyond the law
  and are written for this site, not copied from an imprint generator,
  so no source attribution is owed.

  - Test: `catalog/test_catalog.py`
  - Since: #229

- LEG-2: `TERMS.md` MUST state the terms under which a generator is listed
  and republished, and the entry pull request MUST link to it.

  The author grants the right to redistribute the tree under its license,
  warrants holding the rights to it, and accepts removal at the
  maintainers' discretion. Listing is provided free of charge and as is;
  liability is excluded only as far as German law allows (§§ 309 Nr. 7,
  521 BGB: not for intent, gross negligence or injury to life, body or
  health).

  - Test: none
  - Since: #48

- LEG-3: `SECURITY.md` MUST describe how to request removal of content
  that infringes rights or is unlawful, and the site and the report form
  MUST link to it.

  Rights holders and others report through the `generator-report` form
  ("License, copyright or trademark concern") or, for anything that must
  not be public, privately to `abuse@kadet-hub.org`. The maintainers answer
  with the decision and its reason, as DSA Articles 16 and 17 ask of
  hosting services; whether the DSA applies to an unpaid service is not
  settled, and the maintainers follow it either way (DEC-51).

  - Test: `catalog/test_catalog.py` (the links)
  - Since: #48

- LEG-4: The site footer and `README.md` MUST say that kadet-hub is not
  affiliated with or endorsed by the Kapitan project or kapicorp, and that
  listed generators are third-party work.
  - Test: `catalog/test_catalog.py`
  - Since: #48

- LEG-5: The footer of every page, the install section of every generator
  page, `README.md`, `docs/consumers.md` and `TERMS.md` MUST say that the
  marketplace is offered free of charge, as is and on a best-effort basis,
  and that use is at the user's own risk.

  The notice sets expectations: nothing is promised about a generator's
  quality or fitness, the checks are a best effort by volunteers, and the
  user reviews the compiled output before applying it. It does not remove
  the liability German law keeps (LEG-2), but it rules out any implied
  assurance and supports the gratuitous character of the service
  (§ 521 BGB); a user who ignores a clear warning bears part of a damage
  (§ 254 BGB).

  - Test: `catalog/test_catalog.py` (the site); none for the documents
  - Since: #48

- LEG-6: The organisation kadet-hub MUST provide a default `SECURITY.md`
  in its public repository kadet-hub/.github. The file MUST say that
  reports go through GitHub private vulnerability reporting or to
  security@kadet-hub.org, that they are handled best effort without a
  fixed response time, that the newest release of a repository is
  supported, or `main` where it has no releases, and that a fixed
  vulnerability gets a GitHub security advisory (GHSA) naming the
  affected versions and a CVSS score.

  GitHub shows this file for every repository of the organisation without
  a `SECURITY.md` of its own (REG-10 cites the page). kadet-hub/generators,
  which hosts every listed generator, has none and passes REG-10 only
  through this file. The registry's own [SECURITY.md](../../SECURITY.md)
  applies the same policy to the registry and to listed generators.

  - Test: manual: `gh api -H 'Accept: application/vnd.github.raw' repos/kadet-hub/.github/contents/SECURITY.md`
    prints a file that says all four points. It did on 2026-10-29.
  - Since: #414; the file: kadet-hub/.github#7

## Third-party licences

These third-party components are under a licence that is not permissive. The
list covers the Python locks, the npm lock and the tools the workflows
download or run.
It leaves out the images of DEC-16 and the Debian packages of the sandbox
image's base. Whether they stay for commercial use is OQ-45 in
[marketplace.md](marketplace.md).

| Component | Licence | Used in | Why it is there |
|---|---|---|---|
| `jinja2-ansible-filters` | GPL-3.0 | sandbox image | `copier` needs it, and Kapitan 0.36.3 needs `copier` |
| `yamllint` | GPL-3.0-or-later | sandbox image | Kapitan 0.36.3 needs it |
| `pathspec` | MPL-2.0 | sandbox image | `copier` and `yamllint` need it |
| `certifi` | MPL-2.0 | sandbox image, gate scanners | CA bundle of `requests` and `semgrep` |
| `kapicorp-reclass` | Artistic-2.0 | sandbox image | Kapitan 0.36.3 needs it |
| `semgrep` | LGPL-2.1-or-later | gate scanners | the SEC-3 rules are written for it |
| `pygit2` | GPL-2.0 with linking exception | gate scanners | `guarddog` needs it (SEC-2) |
| Pyodide | MPL-2.0 | served by kadet-hub.org | runs Kapitan's CPython packages in the browser (DEC-40) |
| ClamAV | GPL-2.0 | static scan, as its own container | virus scan of the generator tree |
| shellcheck | GPL-3.0 | `code-lint` job | shell linter (CI-3) |
| `terraform` | BUSL-1.1 | `tf-schema-verify` job | reads provider schemas (QA-9); OpenTofu is MPL-2.0 |
| CodeQL engine | GitHub CodeQL Terms and Conditions | `codeql` workflow | code scanning, free for public repositories |

The name, mark and drawings of the site are reserved and outside the
Apache-2.0 licence, as `NOTICE` says (DEC-52).
