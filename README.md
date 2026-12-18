# Busisi

*Follow the evidence behind public projects.*

Busisi is an independent, nonpartisan evidence desk that helps Filipinos
follow the records behind Philippine public projects. It connects budget,
procurement, contractor, delivery, audit and payment evidence while keeping
unsupported stages visible as gaps. Its public ecosystem is organized around
projects, contractors, recorded places, questions that need checking, sources
and source monitoring. It publishes official source records, deterministic
review signals,
an FY2027 NEP-to-House project ledger, a national appropriation-head ledger,
an FY2027 source-separated budget publication trail, a reconciled FY2026
allotment-release ledger, complete delivery-record dossiers and a smaller set
of reviewed cross-source project links. A separate COA evidence layer records which official
audit catalogues were checked, whether source bytes were acquired, and whether a
project-level observation was actually matched. Contract outcome cross-checks
compare exact procurement records with the DPWH delivery snapshot while keeping
award, awardee, inspection and payment evidence states explicit. A complete
version-pinned BetterGov PhilGEPS mirror snapshot is archived with its original
bytes and SHA-256. It remains secondary evidence and is never labelled an
official award notice.
For three reviewed contracts, a separate acquisition ledger tracks nine target
documents from procurement planning through payment. Each target is classified
as archived official evidence, an indexed but unarchived source, a blocked
acquisition, secondary mirror evidence or a document not located. A date
reported in a monitoring row never substitutes for the underlying document.

The acquisition universe covers all 56,887 FY2024 to FY2026 DPWH delivery
contracts. The deterministic scan found usable exact secondary rows for 47,071
contracts, no exact mirror row for 9,655, and conflicting exact identifiers for
161. It retained 62,129 exact rows, quarantined 83 conflicting source rows, and
created 511,983 lifecycle tasks. The canonical queue stays local. Read-only
contract states, exact secondary rows, quarantined conflicts, reconciled
counts, source identity and limitations are published to D1. Every contract
has a human-readable drill-down. Review decisions and the mutable queue remain
local.

The project-type explorer groups the same 56,887 saved DPWH records by the
words stated in each project title and source category. It keeps physical type,
public purpose, work type, and named funding program separate, allows one
project to carry several supported labels, and leaves unclear records without a
guessed type. Every result opens the full contract record and explains whether
its labels came from the project title, source category, or both.

The community needs explorer at `/needs/` adds official 2024 PSA population
and household context for 43,768 geographic rows, including 42,011 barangays.
It keeps the PSA geographic code, date and source table for every row. The
national population count is shown separately from the 18-region sum because
the official tables differ by 1,708 people. The difference is not assigned to
any place. Population context is not a red flag and does not change the
integrity score for a project or contractor. A separate automatic check now
tries the official 2023 city and municipal poverty spreadsheet every six hours.
The public status at `/api/v1/poverty-status` shows whether the complete file
was available and how many of the expected 1,611 rows passed. The current
download is blocked by the publisher, so no poverty values are published.
Public CBMS totals remain a separate future layer and will not be published
until reusable aggregate tables and geographic coverage pass the same checks.

The public review desk ranks stage changes, groups monetary movement by region,
office, program or dataset, identifies conservative cross-year project-family
candidates, and exports source-linked CSV evidence.

The private project-link review workspace prepares the next reviewed-project
expansion without weakening the publication rules. Its first batch selects 120
possible FY2024 and FY2025 links across recorded regions, project types, values,
contractors, joint records and existing questions to check. Each case includes
the two source links and saved-file check codes. Automated source reconciliation
must pass before two independent decisions are accepted. Unclear cases stay
private, and no new link is published until the
100-case, 95 percent confirmation, 95 percent agreement and source-total checks
all pass.

An offline three-seat review council now pre-screens that private batch. Kimi
K3 checks source support, Claude Fable challenges identity, and GPT-6 Astra
checks public wording and evidence limits. Each request contains one project,
every material claim cites a machine-checked path in the same evidence packet,
and a blocking evidence finding prevents confirmation. The completed 120-case
run produced 80 confirmed pre-screening outcomes and 40 unclear outcomes after
the dissent round. Ninety-one cases were unanimous and final seat agreement was
75.83 percent. These model votes are quality-control evidence only. They do not
count as the two independent human decisions required for publication, and no
model is called by the public Worker.

The public evidence question catalogue states what the current publication can
answer, what remains only partially answerable, and what cannot yet be
established. Its counts and dates are derived from the same D1 release controls,
and every supported question links to a reader-facing evidence desk with an
explicit limitation. The catalogue is also available at `/api/v1/questions`.

The research library at `/research/` publishes bounded investigations from the
same evidence system. Each article has an authenticated, versioned data package
with claim states, calculations, sources, limitations, chart data, and project
examples. Discovery services may help locate documents privately, but public
claims identify and archive the underlying publisher's evidence. Published
work currently examines multipurpose-building records at
`/research/multipurpose-buildings/` and FY2027 NEP-to-House project-list
changes at `/research/fy2027-nep-house-changes/`. A separate concentration
investigation at `/research/fy2027-change-concentration/` groups the same
authenticated comparison by recorded program, region, office and dataset
labels without inferring political responsibility or wrongdoing. The first
question-led weekly article at `/research/fy2027-health-facility-changes/`
compares 746 health-facility rows and explains the ₱4.45 billion net document
difference without presenting it as a final budget cut, release or payment.

The multipurpose-building investigation now reconciles ₱88.79 billion in the
active pipeline and ₱129.78 billion across all classified FY2024 to FY2026
records. It also publishes official classroom funding-scale comparisons and
explicit evidence categories for need, location, design, cost, and delivery. Missing
planning evidence is reported as not assessable, never as proof that a project
is unnecessary or improper.

Its public-value evidence layer opens a bounded queue of 43 project records:
31 exact-coordinate history review leads and 12 of the largest active recorded
budgets. The project-level checklist separates source-reported fields from
missing identity, need, site, design, cost, delivery, and actual-use evidence.
Selection is not a risk score or finding of wrongdoing.

The targeted acquisition layer expands those 43 records into 946 evidence
checks. The current reconciliation keeps 28 exact secondary award rows, two
archived DPWH source-media records, and 34 indexed official-procurement records
as separate lead types. Nineteen official DPWH document URLs cover 17 queued
contracts, but no official source file is called verified because the host
returned HTTP 403 and no source bytes were archived. Three contract identity
conflicts are quarantined. A lead never passes an evidence gate by itself.

Its immutable downstream editorial package is published under
`/data/research/multipurpose-buildings/v6/`. The consumption index provides the
finished story, checked claims, chart data, project examples, direct source
links, limitations, API route, and SHA-256 manifest without requiring changes
in a downstream production repository.

The public correction and release register is `/research/releases/`. It keeps
every immutable version visible and distinguishes a correction from a data
update or an editorial expansion. Research ideas, evidence gaps and production
readiness remain in the ignored private queue under
`data/budget_watchdog/research-editor/`; only completed editorial packages are
available for downstream consumption.

The editorial target is one complete research article per week. A second short
update is optional when a checked package is already ready. Missing evidence
delays publication instead of triggering a filler article, so the schedule does
not weaken the source and review requirements.

The public update feed at `/feeds/updates.xml` and `/api/v1/alerts` reports
checked source status, gated coverage releases, newly checked contract evidence
and deterministic review questions. Every item includes an evidence boundary.
The feed is bounded to 30 items and never exposes the private acquisition queue.

The public-services inventory separately classifies acquired budget-stage rows
and DPWH delivery contracts whose titles explicitly name schools, hospitals or
health facilities. It labels work wording and deterministic review flags, but
does not count the rows as unique facilities or claim construction, completion,
payment, quality or public benefit. The reader desk is `/public-services/`; its
machine-readable records and controls are `/api/v1/public-services` and
`/api/v1/public-services-summary`.

A scoped facility-identity pipeline can reconcile school-related records with
the Department of Education's indicative list of 1,095 possible PPP sites in
eight announced regions. It requires the original workbook, its SHA-256 digest,
the 1,095-row control total, valid school IDs and coordinates, and an exact
school-name-and-place match. Repeated names, missing places and conflicts remain
quarantined. The source currently returns a publisher maintenance page, so no
identity from this pilot is published until those controls pass. The pipeline
does not turn a listed school or linked record into a building count.

The DepEd source monitor runs every six hours. It inspects a bounded error body
so the current publisher maintenance page is reported separately from access
denial. It retains the last successful check, consecutive failures, response
digest, freshness and next check time. The current Annex A PDF is recorded as a
discovered candidate only. It is not treated as archived or merged with the
older 1,095-school scope until its original bytes and schema can be validated.
Disappearance, transport failure, schema drift and control-total failure still
require operational review. When the official workbook becomes available, the
pipeline creates a complete candidate packet but withholds every
inferred link until a manifest bound to that exact source and candidate set has
at least 100 reviewed cases, at least 95 percent precision, at least 95 percent
reviewer agreement and zero critical reconciliation failures.

The project-integrity desk publishes deterministic DPWH source contradictions,
coordinate review signals and coverage gaps. Its contractor view separately
ranks archived activity by project count and total project budget. Neither view
produces a corruption score.

The contractor-accountability desk links official GPPB restriction records only
when the normalized DPWH name and current PCAB name agree on one identity. It
links low CPES ratings by exact PCAB ID. Exact rows from the archived secondary
award mirror can create a dated review question, but are never presented as an
official award document or proof of corruption, political connection or an
improper award. Name-only and unmatched records remain quarantined.

Where the listed DPWH office has an exact roster mapping, records also show the
roster-snapshot congressional district and representative. Shared offices retain every
possible district, and unmatched offices remain unassigned. This context does
not imply project sponsorship, control or responsibility.

Production: [busisi.org](https://busisi.org)

## Mission and editorial independence

Busisi exists to help Filipino citizens understand how public money is
proposed, changed, released, procured and implemented. It is nonpartisan and
has no affiliation with any politician, political party, candidate or
government faction. It does not endorse or oppose candidates, parties or
public officials.

Every agency, district, contractor and public official is evaluated under the
same published evidence rules. Busisi does not infer motive from a budget
amount, project location, contractor identity or political name. Records,
derived comparisons, review signals and verified findings remain visibly
separate. Coverage limitations and corrections are published so readers can
inspect where the data ends and challenge an error using source evidence.

## Project and data attribution

Busisi is built and maintained by [Auva Labs](https://auvalabs.com/).
Questions, corrections and collaboration enquiries can be sent to
[dev@auvalabs.com](mailto:dev@auvalabs.com).

Auva Labs is responsible for Busisi's software, data pipeline, methodology,
presentation and publication decisions. Data-source organizations do not
control Busisi classifications or conclusions.

Busisi uses public datasets and API endpoints maintained by
[BetterGov.ph](https://bettergov.ph/) and the
[bettergovph GitHub organization](https://github.com/bettergovph), including
GAA, DPWH delivery and version-pinned PhilGEPS mirror inputs. Busisi preserves
the acquired source bytes and fingerprints, performs its own deterministic
validation and reconciliation, and keeps BetterGov-derived records distinct
from original agency publications. BetterGov does not operate Busisi and is not
responsible for Busisi review signals, interpretations or publication choices.

## Accuracy contract

The publication pipeline follows this order:

1. Acquire and hash official source artifacts.
2. Archive original bytes and record provenance.
3. Validate schemas and fiscal years.
4. Normalize monetary values as integer centavos.
5. Reconcile control totals.
6. Match identities using deterministic evidence.
7. Classify confidence and calculate review signals.
8. Quarantine ambiguous links.
9. Publish read-only records with sources and limitations.

A signal identifies a record for further review. It is not a finding of
wrongdoing. Inferred links do not publish automatically until the reviewed
golden set reaches the documented precision gate.

## Repository layout

| Path | Purpose |
|---|---|
| `engine/budget_watchdog/` | Acquisition, archive, validation, normalization, matching, signals and publication builders |
| `engine/tests/budget_watchdog/` | Unit and integration tests |
| `ops/harness/` | Deterministic data, site and publication verification commands |
| `cloudflare/busisi/` | Production Worker, D1 schema, public interface and live verifier |
| `docs/` | Build contract, design system and dated data snapshots |

## Verify locally

```bash
python -m pip install -r requirements-dev.txt
PYTHONPATH=. pytest engine/tests/budget_watchdog -q
ruff check engine/budget_watchdog engine/tests/budget_watchdog ops/harness
mypy engine/budget_watchdog
PYTHONPATH=. python3 ops/harness/budget_watchdog_golden.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_review_expansion.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_review_council.py --dry-run
PYTHONPATH=. python3 ops/harness/budget_watchdog_evidence_retrieval.py audit
PYTHONPATH=. python3 ops/harness/budget_watchdog_hgab.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_agencies.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_allotment_releases.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_districts.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_integrity.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_senate.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_senate_monitor.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_source_monitor.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_pcab_transition.py --help
PYTHONPATH=. python3 ops/harness/budget_watchdog_coa.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_contract_evidence.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_acquisition_release.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_acquisition_universe.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_acquisition_retry.py --limit 10
PYTHONPATH=. python3 ops/harness/budget_watchdog_facilities.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_facility_monitor.py --reset-output
PYTHONPATH=. python3 ops/harness/budget_watchdog_accountability.py --source-only --reset-output
PYTHONPATH=. python3 ops/harness/budget_watchdog_accountability.py --reset-output
PYTHONPATH=. python3 ops/harness/budget_watchdog_research.py
PYTHONPATH=. python3 ops/harness/budget_watchdog_scheduled_audit.py --cadence weekly
cd cloudflare/busisi
npm ci
npm run check
npm run verify:live -- --approved-cloudflare-usage
```

Generated local data and publication bundles are written under
`data/budget_watchdog/` and are not committed. Authenticated public research
packages under `cloudflare/busisi/public/data/research/` are versioned deployment
inputs and are committed with the code that renders them.

## Runtime

The public service is a read-only Cloudflare Worker backed by an isolated D1
publication database. The canonical acquisition database is never bound to a
public request. The publication database contains derived read-only evidence,
never the local review queue or reviewer decisions. Production monitoring is
credential-free and read-only.

The private evidence-retrieval subsystem indexes hash-verified archived budget
documents by page using SQLite FTS5 and BM25. Its current FY2027 catalogue has
nine documents, 5,999 extracted pages, and 9,838 searchable passages. A tracked
40-question evaluation set checks document recall, answer support, citation
integrity, and unsupported questions. The current index retrieves all 28
expected documents, verifies every citation hash, and correctly refuses all 12
unsupported questions. The private pilot is eligible, but public question
answering remains disabled. Optional vectors are accepted only as precomputed,
hash-bound inputs. The public Worker has no retrieval or model binding. See
[`docs/evidence-retrieval.md`](docs/evidence-retrieval.md).

The Senate catalogue workflow wakes every 30 minutes and is also called by the
data host's six-hour operational audit. It makes a source request only when the
persisted retry time is due. It preserves bounded source responses and their
hashes, recognizes Cloudflare challenge variants, and does not rapidly retry an
interactive challenge. If the primary rendered page is challenged, it checks
the official lowercase page alias through the same bounded secondary reader.
Persistent source health uses 30-minute, two-hour and six-hour retry intervals.
A failed check is degraded for up to 24 hours after a successful check and
stale after that. The GitHub run summary shows when access was blocked, the last
verified check, and when the next scheduled retry becomes eligible. Scheduled
runs during backoff show the waiting status. An attempted check still fails
the strict workflow when the evidence is stale or unverified, the response is
unexpected or invalid, or the catalogue changed. The reviewed baseline is
updated separately after verification.

Committee Report No. 131 is an explicit FY2027 watch target. The public
committee endpoint remains in `awaiting_official_document` state until an
official Senate file and its complete project schedules are available. The
builder refuses news-only amounts, floating-point money, incomplete controls,
and uncertain links. The existing catalogue monitor still raises a review stop
for any new Senate document instead of accepting it automatically.

The source drift monitor independently checks the BetterGov GAA, DPWH and
PhilGEPS revisions, the DBM allotment-release catalogue, the district roster and
the PCAB regular-license table every six hours. Changed source observations are
archived and reported, but never replace a reviewed publication automatically.
The public `/coverage/` page exposes the latest result and its known discovery
limits. The local operational audit also verifies queue integrity, lease age,
publication markers, timer health and the complete live production contract.
The data host remains blocked by the COA site's security layer, so catalogue
discovery remains a reviewed coverage step. Busisi now uses a bounded
Cloudflare-edge download path for known official files. Five report PDFs are
saved with verified hashes and page counts; new reports are not published
until their identity and source bytes pass the same review.

PCAB record-count reductions require a row-level transition review between two
archived, hash-verified official snapshots. The review permits removal only for
licenses whose stated validity date has passed. A still-valid license omitted
from the grid remains blocked unless its individual official detail page says
the license is valid and exactly matches the reviewed identity. Any accepted
grid omission is then checked by record ID, contractor name, license number,
status and validity date on every run. Changed rows and reviewed hashes are
recorded before the floor can be changed.

The 17 November 2026 transition review compared the last passing 18,657-row
official response with the 18,604-row response that crossed the prior floor.
It found 81 removed licenses whose stated validity dates had passed, 28 new
records, no removed active license and no changed retained row. The reviewed
floor is now 18,576. The 12 valid licenses already absent from the grid remain
checked through their exact official detail pages on every run.

The 21 November 2026 review compared the next 18,560-row response with the
previously accepted response. It found 177 expired removals, 138 additions,
five active licenses omitted from the grid and one renewed retained record.
Official detail pages confirmed all six identities and current validity. The
reviewed floor is now 18,422 rows, with 18 exact detail-page checks. See
`docs/data-snapshots/2026-11-21-pcab-source-review.md`.

The project-image evidence queue runs every six hours. Each cycle starts with a
25-contract canary, continues in 100-contract chunks and processes at most
1,000 contracts with four workers paced to two requests per second per source
host. Eight healthy cycles raise the limit to 2,000. Repeated rate limits or a
source-health failure ratio above 10 percent stop the cycle and reduce its next
workload. The safety count includes rate limits, metadata access failures,
server failures, network failures and invalid responses. A missing record or an
access-denied individual image is recorded as a coverage gap without falsely
declaring the whole metadata source unhealthy.
Pending work is ordered by disclosed priority factors: an existing reviewed
dossier, source image availability, project value, a stated joint venture,
repeated contractor activity, deterministic evidence questions and qualifying
COA evidence. Lower priority scores run first. Priority refreshes preserve all
existing task states and require the same source hash, seed count, identifiers,
years and image hints.
Every successful record still requires archived source bytes, detail-to-list
count reconciliation, JPEG inspection and a gated D1 release. The bulk project
feed is used only for discovery because it does not provide the exact image-list
count needed for this evidence contract.

The private queue records a stable reason code and source stage for every final
or failed check. A source-count conflict receives one delayed second look after
24 hours. A blocked rate-limit, server or network condition can be checked
again after seven days. Access-denied records wait 30 days because repeated
checks rarely produce new evidence. Permanent missing records and invalid
evidence remain held until the source or validation rule changes. When no task
is due, the cycle keeps the current release and skips an unchanged D1 upload.

The local acquisition retry timer runs one bounded batch daily. It accepts only
registered official DPWH HTTPS origins, archives successful source bytes, uses
exponential backoff for retryable HTTP failures, and blocks a task after the
configured attempt limit for review.

The six-hour operational audit satisfies the daily freshness requirement. A
weekly timer retains a coverage and source audit report. A monthly timer runs
the operational audit, the complete Python test suite, the Worker tests, every
data-bundle control and a Cloudflare deployment dry run. Any failed or timed-out
check makes the scheduled report fail closed.

## License

Busisi source code and project documentation are licensed under the
[Apache License 2.0](LICENSE), unless a file states otherwise. The license does
not relicense government records, third-party datasets, source media, fonts, or
trademarks. See [NOTICE](NOTICE), [DATA_AND_MEDIA.md](DATA_AND_MEDIA.md), and
[third-party notices](cloudflare/busisi/THIRD_PARTY_NOTICES.md).

Public corrections and software contributions are welcome under
[CONTRIBUTING.md](CONTRIBUTING.md). Report vulnerabilities privately using
[SECURITY.md](SECURITY.md). Questions can be sent to
[dev@auvalabs.com](mailto:dev@auvalabs.com).
