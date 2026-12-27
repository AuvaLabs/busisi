# Philippine budget watchdog build contract

## Objective

Build an evidence-first public system that traces Philippine appropriations
through procurement and project implementation. The system highlights records
that deserve review without presenting a risk signal as proof of wrongdoing.

## Data lineage

The canonical lineage is:

1. Previous-year General Appropriations Act
2. Current National Expenditure Program
3. House General Appropriations Bill
4. Senate and bicameral records when obtainable
5. Final General Appropriations Act
6. DBM allotment, obligation and disbursement reports
7. DPWH procurement and implementation records
8. PhilGEPS awards
9. PCAB contractor verification
10. COA findings

Every acquired artifact records its source, retrieval time, SHA-256 digest,
media type, byte size and source classification. Original bytes are immutable.

## Publication rules

- Exact links require a shared official identifier or a source document that
  explicitly connects both records.
- High-confidence derived links require a unique combination of normalized
  title, year, location, implementing office, funding source and compatible
  amount.
- Candidate and conflicting links are quarantined.
- A zero or missing downstream amount is never interpreted as proof that no
  funds were released.
- Project-family totals must not be presented as one contract or one physical
  asset unless documentary evidence proves that identity.
- Every red flag publishes the rule, inputs, calculation, confidence and
  source evidence.

## Initial implementation slice

The first slice provides:

- A validated registry of primary and secondary sources
- Content-addressed immutable artifact storage
- Exact peso and centavo normalization without floating-point arithmetic
- Canonical budget-stage and project-link models
- Control-total reconciliation
- Deterministic flags for post-NEP introduction, stage increases, repeated
  funding and inconsistent downstream project data
- Tests for valid, invalid, ambiguous and conflicting records

This foundation does not fetch on a schedule or restore any decommissioned
runtime. Its verified derivatives now feed the separate read-only Busisi
publication service described below.

## Accuracy gates

- Boundary validation rejects malformed years, amounts, URLs and identifiers.
- Every reconciliation result retains the expected, observed and difference
  amounts.
- High-confidence publication requires a reviewed golden set and measured
  precision of at least 95 percent.
- Ambiguous matching never falls back to the highest-scoring candidate.
- Rule changes rerun historical fixtures and report changed classifications.
- Source artifacts remain reproducible from their manifest and digest.

## Implementation status

As of 2026-11-07:

- The initial source, archive, normalization, reconciliation, matching and
  red-flag foundation is implemented.
- A local canonical SQLite store persists immutable source snapshots and
  explicit pagination checkpoints. It is isolated from the publication
  database and is never queried by a public request.
- GAA program ingestion supports opaque cursor resumption with 500 records per
  page. DPWH project ingestion supports numbered-page resumption with 1,000
  records per page.
- Zero-value GAA placeholders are retained in the source artifact but excluded
  from positive-funding canonical records.
- Project-family identities remove phase and completion markers while retaining
  asset type and location evidence.
- BetterGov's GAA Parquet `amt` values are stored in thousands of pesos. The
  importer declares the 1,000 multiplier explicitly and reconciles normalized
  totals against the API before publication.
- The reviewed linkage set contains 6 of the required 100 cases. Five are
  published as reviewed dossiers and one unresolved FY2026 case is published
  with `noindex` as a quarantined example. The 100-case gate continues to block
  automatic publication of inferred cross-source links. It does not block
  direct publication of official source records with clear labels.
- A private 120-case review batch is ready for the next expansion. It is
  balanced across year, recorded region, project type and project value, and
  deliberately includes joint records and records with existing questions to
  check. The local SQLite workspace accepts exactly two independent decisions
  per case and measures confirmation and reviewer agreement. Rebuilding the
  same selection preserves recorded decisions; a changed selection requires a
  new output folder. The public count remains six until the release checks pass.
- The same private workspace has an offline three-seat model council for
  pre-screening. Kimi K3 audits source support, Claude Fable challenges record
  identity, and GPT-6 Astra checks reader-facing wording and limitations. A
  deterministic non-voting runner sends one project per request, validates
  exact evidence-packet paths, records every attempt and runs a separate
  dissent round for unclear cases. These votes do not enter the human review
  table and cannot satisfy the publication gate.
- A private document-evidence index covers nine archived FY2027 budget
  documents, 5,999 extracted pages and 9,838 hash-bound passages. Its FTS5/BM25
  evaluation has 40 cases: 28 answerable questions, six synthetic no-match
  questions and six ordinary questions that require evidence the index does
  not contain. All 12 unsupported questions are correctly refused.
  Optional semantic vectors remain private, disposable and subordinate to the
  archived source. Council and research packets can include the same fixed,
  cited passages. No retrieval database or model is bound to the public Worker.
- Repeat-funding evaluation aggregates separate phases within a fiscal year and
  requires positive funding in at least two distinct fiscal years.
- The public identity is **Busisi** with a documented public-records design
  system. The responsive interface exposes overview, explorer, review signals,
  methodology and evidence dossiers. See `docs/busisi-design-system.md`.
- The production Cloudflare Worker uses D1 for indexed server-side search,
  cursor pagination and reviewed dossier lookup. It publishes 68,608 positive
  GAA records, 56,887 DPWH delivery records and 385 explicitly unreviewed
  candidate links from archived FY2024 to FY2026 snapshots.
- The FY2027 change ledger publishes 20,431 source comparisons across four
  program datasets. All rows reconcile to dataset record and monetary control
  totals. 426 held or scope-review DPWH rows remain visibly quarantined.
- The FY2027 appropriation-head ledger publishes 39 national heads and five
  Congress institution children. The 38 House-comparable heads reconcile to
  the bill's printed ₱4.606066495 trillion control. Automatic Appropriations
  remain not applicable to the House bill comparison, not zero.
- The FY2026 allotment-release ledger publishes 96 official DBM rows as of
  31 October 2026: 36 departments, 47 attached agencies or subunits, and 13
  Special Purpose Funds. The retained workbook is SHA-256 pinned, its
  thousand-peso values are normalized to integer centavos, and both current
  GAA and all-source program, release and balance controls reconcile exactly.
  These are not project-level, obligation, disbursement or payment records.
- The deterministic review desk exposes 6,954 House-only rows, 1,784 NEP-only
  rows, 243 increases and 265 decreases. Conservative family normalization
  yields 953 prior-year family candidates and 395 similar-family candidates
  after short generic labels and unusually long aggregate descriptions are
  excluded. These remain review candidates, not findings.
- Review queues provide source links, document links, exact centavo values,
  concentration aggregates and formula-safe CSV exports. No model produces a
  ranking, identity link or label.
- The project-integrity desk publishes 16,814 rule-specific signals derived
  from 56,887 archived DPWH delivery records. These include source-field
  contradictions, amount questions, coordinate reuse and coverage gaps. They
  are review leads, not findings of wrongdoing.
- The project-type explorer applies versioned, deterministic phrase rules to
  project titles and source categories. Rule version 1 produces 205,101
  overlapping labels for 56,372 of 56,887 records. The remaining 515 records
  stay searchable without a guessed type. Labels are split into physical type,
  public purpose, work type and named funding program, and every result opens
  the complete contract record.
- Contractor activity covers 4,297 identities after explicit slash-delimited
  joint ventures are split into their recorded parties. It provides separate
  rankings by project count and associated project budget. Joint-project
  amounts repeat for each party because the source does not state award shares.
  Name-only identities are not silently merged.
- The current PCAB regular-license snapshot contains 18,868 rows and 15,065
  unique normalized license numbers. A current lookup is not presented as
  evidence of license status on the award date.
- The concentration view publishes 737 region, province or district-office,
  and category groups with at least 20 projects. Shares use contractor-party
  associations as the disclosed denominator and are screening measures only.
- Congressional district context covers all 254 legislative districts in a
  versioned 20th Congress roster and 199 mapped DPWH offices. It attributes
  35,166 delivery records to a single-district office, retains all possible
  districts for 14,027 records from shared offices, and leaves 7,694 records
  unassigned. It never selects one representative for a shared office and does
  not imply project sponsorship, authorship, control or responsibility.
- Coordinate checks currently cover missing values, broad Philippine bounds,
  exact coordinate reuse and conflicting source location labels. They do not
  claim point-in-polygon validation against administrative boundaries.
- The contract outcome pack compares the three exact procurement matches with
  their DPWH delivery records. It checks amount consistency, completion-state
  conflicts, event order, planned-versus-actual dates, inspection coverage and
  project-specific payment coverage without inferring missing values.
- Three contract rows extracted from a version-pinned BetterGov PhilGEPS mirror
  add secondary awardee and award-amount comparisons. Each row has a canonical
  SHA-256 and source revision. The complete mirror snapshot is archived and
  hashed. Original PhilGEPS award pages are not archived, and mirror rows are
  not represented as official evidence.
- The contract evidence ledger tracks nine lifecycle targets for each of the
  three contracts, or 27 checks in total. One official source artifact is
  archived and verified, three official-source acquisitions are blocked and
  retryable, three rows are retained as secondary mirror evidence and 20 target
  documents have not been located. Reported dates do not satisfy document
  acquisition.
- The full contract detail publication contains 56,887 contract states, 62,129
  accepted exact secondary rows, 83 quarantined source rows and 166 candidate
  relationships. Contract pages expose provenance and conflicts without
  exposing the mutable acquisition queue or reviewer decisions.
- The local quarantine review workspace contains a SQLite review ledger, CSV
  export and responsive HTML desk. It begins with 83 unresolved cases and
  requires archived evidence identity for any recorded decision.
- Source artifact hashes, row counts and monetary control totals reconcile
  exactly between the canonical SQLite store, the generated D1 bundle and the
  remote D1 database.
- The public surface includes canonical URLs, page descriptions, Open Graph
  metadata, JSON-LD, `robots.txt`, `sitemap.xml` and `llms.txt`. It uses no
  model inference, model API, cookies or application analytics.
- IndexNow submission includes every canonical evidence desk, the release
  ledger, public report and contract pages, and five reviewed dossiers. The
  quarantined dossier and public APIs are excluded from indexing.

Run the reviewed-case harness with:

```bash
PYTHONPATH=. python3 ops/harness/budget_watchdog_golden.py
```

Use `--require-release-ready` in a release workflow. It exits with status 2
while the reviewed sample is below the release minimum.

Build and validate the local preview with:

```bash
PYTHONPATH=. python3 ops/harness/budget_watchdog_site.py
```

The route harness requires every rendered page to include a mobile viewport,
a main landmark and resolvable internal links. Its default output remains under
the gitignored `data/budget_watchdog/site-preview/` directory.

Build and verify the isolated reviewed publication database with:

```bash
PYTHONPATH=. python3 ops/harness/budget_watchdog_publication.py
```

Pass `--serve` to expose the local read-only API on loopback port 8766. It
provides indexed project search, reviewed/quarantine and fiscal-year filters,
stable cursor pagination, deterministic sorting, dossier lookup and filtered
server-generated CSV. The publication database contains only reviewed golden
fixtures and is derived separately from the canonical ingestion database.

Build and verify the Cloudflare asset and D1 seed bundle with:

```bash
PYTHONPATH=. python3 ops/harness/budget_watchdog_cloudflare.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_public_data.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_pcab.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_districts.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_integrity.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_agencies.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_allotment_releases.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_public_value.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_coa.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_procurement.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_contract_evidence.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_acquisition_release.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_acquisition_universe.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_acquisition_retry.py --limit 10
PYTHONPATH=. python3 ops/harness/budget_watchdog_source_monitor.py
cd cloudflare/busisi
npm test
npm run check
```

The reviewed seed and static assets are generated under the gitignored
`data/budget_watchdog/cloudflare-preview/` directory. The source-record bundle
is generated under `data/budget_watchdog/public-d1-bundle/`, verified in an
in-memory database and split into manifest-hashed import chunks. The stage
comparison bundle is built under `data/budget_watchdog/hgab-d1-bundle/` and
uses the same verification contract. The appropriation-head bundle is built
under `data/budget_watchdog/agency-d1-bundle/`, with its source snapshot under
`data/budget_watchdog/agency-2027-snapshot/`. The allotment-release bundle is
built under `data/budget_watchdog/allotment-release-d1-bundle/` from the retained
snapshot under `data/budget_watchdog/allotment-release-2026-snapshot/`. Its parser
checks the XLSX container, source origin, digest, fiscal date, hierarchy and
exact monetary controls before emitting SQL. The delivery-integrity bundle is built
under `data/budget_watchdog/integrity-d1-bundle/`, hashes every import chunk and
verifies the generated SQL in an isolated SQLite database. The public-value
bundle is built under `data/budget_watchdog/public-value-d1-bundle/` from the
official DBM BESF Tables A.1 and A.2 snapshot under
`data/budget_watchdog/public-value-2027-snapshot/`. The reviewed COA evidence
bundle is built under `data/budget_watchdog/coa-d1-bundle/`; it keeps report
discovery, archived copies and project-level observation matches as separate
states. The contract evidence bundle is built under
`data/budget_watchdog/contract-evidence-d1-bundle/`; it validates complete
nine-stage checklists and verifies the generated SQL in an isolated database.
The acquisition-universe release is built under
`data/budget_watchdog/acquisition-universe-d1-bundle/`. Its frozen catalogue
reconciles 56,887 contracts, 511,983 lifecycle tasks, match states, queue states,
fiscal years, category groups and both source fingerprints. The full 5,481,161
row mirror, per-contract scan and mutable acquisition queue remain local and
are never bound to the Worker. `ops/systemd/busisi-acquisition-retry.timer`
runs the bounded official-source retry harness daily on the data host.
The targeted public-value acquisition queue is built under
`data/budget_watchdog/public-value-acquisition/`. It reconciles the selected
multipurpose-building records to the full lifecycle queue and the gated project
media release. Only its public-safe counts are copied into the immutable
research package.
`ops/systemd/busisi-project-image-coverage.timer` runs the gated image-evidence
queue every six hours. It uses a 25-contract canary, 100-contract chunks, four
worker-local HTTP sessions and a shared two-request-per-second host limiter.
The adaptive controller begins at 1,000 contracts per cycle, ramps to 2,000
after eight healthy cycles, and reduces work after source-health failures. Two
rate limits or a source-health failure ratio above 10 percent halt the cycle
before publication. Metadata access, server, network and validation failures
count against that limit. Missing records and inaccessible individual media are
recorded without treating the entire metadata source as unavailable.
The queue selection is deterministic and mixes fiscal years and source image
hints. Publication remains limited to reconciled metadata and inspected JPEG
artifacts; conflicts remain quarantined.
A private outcome table records a reason code and whether the failure happened
while reading metadata, downloading media or validating evidence. Count
conflicts receive one delayed recheck after 24 hours. Rate-limit, server and
network failures receive a bounded delayed check after seven days.
Access-denied records wait 30 days. Permanent absence and invalid evidence
remain held. A cycle with no due task reuses the current release and skips an
unchanged D1 upload.
`npm run check`
enforces at least 95
percent Worker line and function coverage and at least 90 percent branch
coverage, then performs Wrangler dry runs. Verify the production deployment
independently
with:

```bash
cd cloudflare/busisi
npm run verify:live -- --approved-cloudflare-usage
npm run submit:indexnow
```

The live harness verifies DNS, HTTPS, canonical metadata, discovery files,
security headers, exact dataset counts, artifact hashes, representative source
queries, reviewed and quarantined dossier boundaries, redirects and assets.
The GitHub production monitor is manually dispatched after Cloudflare usage
approval. Monitoring is read-only and cannot deploy or mutate D1.

`.github/workflows/source-drift-monitor.yml` independently checks source
revisions and catalogues every six hours and retains the archived responses and
report for 30 days. `ops/systemd/busisi-operational-audit.timer` performs the
same source check on the data host, publishes the status to the read-only public
API, and then checks queue integrity, expired leases, publication markers,
existing acquisition timers and the live production contract. A changed or
unavailable source produces a nonzero result and is not published as replacement
data. The monitored baseline is reviewed and versioned at
`ops/harness/fixtures/source_monitor_baseline.json`.

The public status endpoint is `/api/v1/source-monitor-status`; `/coverage/`
renders the same status for readers. A passing status expires after eight hours
in the live verifier. COA catalogue discovery is listed as a known limitation
because its official catalogue currently blocks unattended acquisition.

The same six-hour source workflow checks the registered DepEd school workbook.
It stores its report and any acquired original bytes separately from the general
source monitor. The public `/api/v1/facility-registry-status` endpoint reports
whether the publisher is under maintenance, access is blocked, validation
passed, review is pending or the measured release gate passed. A bounded error
response is hashed and classified, but never treated as school data. Source
health retains the last success, consecutive failure count, freshness and next
check time across scheduled runs. The newer Annex A PDF remains
`discovered_unarchived` until original bytes can be archived and a validated
parser can reconcile its own scope. An HTTP 403 never becomes an empty school
dataset. Inferred links require a manifest bound to the exact source digest and
candidate-set digest with 100 reviewed cases, 95 percent precision, 95 percent
reviewer agreement and zero critical reconciliation failures.

The Senate monitor uses the same persistent health model. Its GitHub workflow
wakes every 30 minutes but requests the source only when its persisted retry
time is due. The local operational audit supplies a second six-hour vantage. It
stores the final response from each attempted path and treats an interactive
challenge as a single failed observation instead of repeatedly requesting the
same challenge page. A challenged primary render receives one bounded attempt
through the official lowercase page alias before the source is marked
unavailable. Strict automation alerts when evidence becomes stale, when a
catalogue changes or when a source response fails validation. A scheduled
retry of the same reported access block retains its failed observation and
retry time without opening a duplicate alert. A successful check resets that
state. Manual checks still report stale evidence as a failure. No failure
can rewrite the reviewed catalogue.

The FY2027 committee-stage layer is separate from the NEP-to-House comparison.
Its current state watches Committee Report No. 131 without publishing figures
from press reports. A verified release requires an official Senate URL, the
original file hash and size, page citations, integer-centavo values, and an
exact match between every project row and each printed group total. A committee
change is always labelled as a proposed stage change, not a final enacted
amount. Uncertain project identity links are held back.

The first stable local baseline and its limitations are recorded in
`docs/data-snapshots/2026-11-02-budget-watchdog.md`.

## FY2027 House and Senate third-reading comparison

The Budget Trail comparison uses the December 10, 2026 Senate version of
HB 10858. The original BetterGov Budget ZIP and the 12 Senate PDFs are retained
under `data/budget_watchdog/senate-2027-third-reading-source/`. The House baseline
uses the saved FY2027 HGAB snapshot. The release manifest includes the exact
source URLs and SHA-256 values. The direct Senate catalogue still has its
own document count and acquisition status.

Run the verification from the repository root with Poppler installed.

```bash
PYTHONPATH=. python3 ops/harness/budget_watchdog_senate_third_reading.py --verify
```

To generate the release, omit `--verify`. The command verifies the archive
and PDFs, checks the House row IDs, titles and amounts, checks linked pages
for the start of the title and the amount, and checks the four project
program totals against the printed documents. It preserves the two known
printed rounding differences in Annex A and excludes disputed project rows
from the public download. Review those rows in the private source folder's
`needs-review.csv`. Project totals use the complete source tables, including
rows held back from publication. Revisions to the public output need a new
versioned directory and corresponding links.

The Senate's third reading and the signed bicameral report are distinct stages.
For the latter, use the official publication and confirm the fiscal year,
bill number and signature pages before treating it as the signed report.

## Cloudflare spending approval

Automatic project-image publication and full public-site verification defer
until the owner has approved potentially billable usage. The operational and
scheduled audit jobs continue local source checks and record deferred
Cloudflare steps explicitly. The operational audit reads D1 control-plane
24-hour usage metrics without executing SQL.

For a specific operation, obtain prior approval for its expected additional
cost before passing `--approved-cloudflare-usage` to an image publisher, an
operational audit, or a manual Worker command. Use the argument for that run
only. Once approved, use the existing entry points.

```bash
PYTHONPATH=. python3 ops/harness/budget_watchdog_project_image_automation.py --publish --approved-cloudflare-usage
PYTHONPATH=. python3 ops/harness/budget_watchdog_operational_audit.py --approved-cloudflare-usage
cd cloudflare/busisi
npm run deploy:publication -- --approved-cloudflare-usage
npm run verify:live -- --approved-cloudflare-usage
```

Cloudflare Workers spending limits act account-wide, start above zero, and
do not cover D1 or R2. Reporting can lag. Public traffic and existing stored
data can still incur usage charges. The local approval gate controls Busisi
maintenance commands.
