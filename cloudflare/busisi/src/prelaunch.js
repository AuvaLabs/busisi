import {
  changesBody,
  agenciesBody,
  budgetCycleBody,
  contractExplorerBody,
  document,
  exploreBody,
  favicon,
  homeBody,
  integrityBody,
  methodologyBody,
  projectTypesBody,
  releasesBody,
  signalsBody,
  siteCss,
  sulitBody,
} from './prelaunch-content.js';
import { INDEX_NOW_KEY, SITE } from './prelaunch-config.js';
import dataWorker from './index.js';
import { coaDeskBody, coaReportBody } from './coa-content.js';
import { getCoaDesk, getCoaReport } from './coa-query.js';
import { procurementDeskBody } from './procurement-content.js';
import { getProcurementDesk } from './procurement-query.js';
import { getContractAcquisition } from './contract-acquisition-query.js';
import { coverageStatusBody } from './coverage-status-content.js';
import { getCoverageStatus } from './coverage-status-query.js';
import { getSourceMonitorStatus } from './source-monitor-query.js';
import { questionsBody } from './questions-content.js';
import { getQuestionCatalogue } from './questions-query.js';
import { publicServicesBody } from './public-services-content.js';
import { getPublicServicesSummary } from './public-services-query.js';
import { facilityBody } from './facility-content.js';
import { getFacility } from './facility-query.js';
import {
  contractorDirectoryBody,
  placesBody,
  sourcesBody,
  watchBody,
} from './ecosystem-content.js';
import { accountabilityBody } from './accountability-content.js';
import {
  getAccountabilitySummary,
  queryAccountabilityEvents,
} from './accountability-query.js';
import { alertsRss } from './alerts-feed.js';
import { communityNeedsBody } from './community-needs-content.js';
import { getPovertyStatus } from './poverty-status-query.js';
import { getAlertFeed } from './alerts-query.js';
import { dpwhProgressRelease } from './research-data.js';
import {
  dpwhProgressBody,
  fy2027ChangeConcentrationBody,
  fy2027HealthFacilityChangesBody,
  fy2027StageChangesBody,
  multipurposeBuildingsBody,
  multipurposeEvidenceBody,
  researchIndexBody,
  researchReleaseHistoryBody,
} from './research-content.js';
import {
  budgetRecordBody,
  candidateRecordBody,
  changeRecordBody,
  contractorRecordBody,
  deliveryRecordBody,
  enhancedProjectBody,
  integrityRecordBody,
} from './record-content.js';
import {
  getBudgetRecord,
  getCandidateRecord,
  getChangeRecord,
  getContractorRecord,
  getDeliveryRecord,
  getEnhancedProject,
  getIntegrityRecord,
} from './record-query.js';

const SECURITY_HEADERS = Object.freeze({
  'content-security-policy': "default-src 'self'; base-uri 'none'; connect-src 'self'; font-src 'self'; form-action 'self'; frame-ancestors 'none'; img-src 'self' data:; object-src 'none'; script-src 'self' https://static.cloudflareinsights.com; style-src 'self'",
  'permissions-policy': 'camera=(), geolocation=(), microphone=(), payment=(), usb=()',
  'referrer-policy': 'no-referrer',
  'strict-transport-security': 'max-age=31536000',
  'x-content-type-options': 'nosniff',
  'x-frame-options': 'DENY',
});

const HOME_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'WebSite',
  name: SITE.name,
  url: `${SITE.origin}/`,
  description: SITE.description,
  inLanguage: ['en-PH', 'fil-PH'],
});

const METHODOLOGY_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'WebPage',
  name: 'Methodology',
  url: `${SITE.origin}/methodology/`,
  description: 'How Busisi checks, links, holds back, and publishes Philippine public budget records.',
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const COVERAGE_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi project-image coverage status',
  url: `${SITE.origin}/coverage/`,
  description: 'Latest count of DPWH project-image records checked, published, held back, or still waiting.',
  spatialCoverage: 'Philippines',
  temporalCoverage: '2024/2026',
  isAccessibleForFree: true,
});

const EXPLORE_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi Philippine public budget source record explorer',
  url: `${SITE.origin}/explore/`,
  description: 'Search saved GAA budget records, DPWH delivery records, possible links, and reviewed project pages.',
  temporalCoverage: '2022/2026',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
});

const CONTRACTS_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi Philippine DPWH contract intelligence explorer',
  url: `${SITE.origin}/contracts/`,
  description: 'Search and compare 56,887 saved DPWH contract records by contractor, place, budget, delivery status, and questions to check.',
  temporalCoverage: '2024/2026',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const PROJECT_TYPES_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi DPWH public project type explorer',
  url: `${SITE.origin}/projects/`,
  description: 'Explore saved DPWH project records by physical type, public purpose, type of work, funding program, place, year, and reported status.',
  temporalCoverage: '2024/2026',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const SIGNALS_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi budget review desk',
  url: `${SITE.origin}/signals/`,
  description: 'FY2027 budget changes and areas with many changes, ranked using the same published rules for every record.',
  temporalCoverage: '2027',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const INTEGRITY_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi DPWH project records that need checking and contractor activity',
  url: `${SITE.origin}/integrity/`,
  description: 'DPWH records with missing or conflicting details, location questions, and contractor activity for fiscal years 2024 to 2026.',
  temporalCoverage: '2024/2026',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const ACCOUNTABILITY_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi contractor accountability evidence',
  url: `${SITE.origin}/accountability/`,
  description: 'Strong-identity links to official GPPB restriction and low CPES rating records, with narrowly framed award-timing review questions.',
  temporalCoverage: '2020/2026',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const CHANGES_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi FY2027 NEP to House budget changes',
  url: `${SITE.origin}/changes/`,
  description: 'Provisional project-level comparisons between the FY2027 NEP and House budget bill for four published programs.',
  temporalCoverage: '2027',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
});

const AGENCIES_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi FY2027 Philippine appropriation-head comparison',
  url: `${SITE.origin}/agencies/`,
  description: 'FY2027 NEP and House bill totals checked across 39 national budget groups and five Congress institutions.',
  temporalCoverage: '2026/2027',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
});

const RELEASES_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'FY2026 Philippine allotment releases as of 31 October 2026',
  url: `${SITE.origin}/releases/`,
  description: 'Official DBM allotment-release totals checked across departments, attached agencies, subunits, and Special Purpose Funds.',
  temporalCoverage: '2026-01-01/2026-10-31',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const PUBLIC_VALUE_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'AnalysisNewsArticle',
  headline: '₱7.2 trillion. Sulit ba para sa Pilipino?',
  url: `${SITE.origin}/sulit/`,
  description: 'An evidence-led test of the FY2027 Philippine fiscal program against public need, value, affordability, readiness, opportunity cost, and delivery.',
  datePublished: '2026-11-03',
  dateModified: '2026-11-03',
  inLanguage: ['en-PH', 'fil-PH'],
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const BUDGET_CYCLE_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi FY2027 Philippine budget publication trail',
  url: `${SITE.origin}/budget-trail/`,
  description: 'FY2027 budget documents by stage, showing which source files Busisi found and which are still missing.',
  temporalCoverage: '2027',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
});

const COA_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi Commission on Audit evidence desk',
  url: `${SITE.origin}/audit/`,
  description: 'COA reports Busisi checked, project-level matches, and clearly marked gaps.',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
});

const PROCUREMENT_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi Philippine public procurement evidence desk',
  url: `${SITE.origin}/procurement/`,
  description: 'Exact contract records from official procurement plans, bid notices, and monitoring reports, with missing documents clearly marked.',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
});

const QUESTIONS_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'CollectionPage',
  name: 'Questions Busisi can answer from current evidence',
  url: `${SITE.origin}/questions/`,
  description: 'A scoped catalogue of Philippine budget questions Busisi can answer, partially answer, or cannot yet establish from current evidence.',
  inLanguage: ['en-PH', 'fil-PH'],
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const PUBLIC_SERVICES_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi school and health-facility public-record inventory',
  url: `${SITE.origin}/public-services/`,
  description: 'Budget records and project contracts that name schools, hospitals, and health facilities, with clear explanations of anything that needs checking.',
  temporalCoverage: '2024/2027',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const COMMUNITY_NEEDS_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi Philippine community population context',
  url: `${SITE.origin}/needs/`,
  description: 'Official 2024 PSA population and household counts from regions through barangays, presented as context for public spending questions.',
  temporalCoverage: '2024-07-01',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const RESEARCH_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'CollectionPage',
  name: 'Busisi research and investigations',
  url: `${SITE.origin}/research/`,
  description: 'Dated, evidence-led investigations of Philippine public budget and project records.',
  inLanguage: ['en-PH', 'fil-PH'],
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const MULTIPURPOSE_BUILDINGS_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'AnalysisNewsArticle',
  headline: 'How many multipurpose buildings are being built?',
  url: `${SITE.origin}/research/multipurpose-buildings/`,
  description: 'A reproducible investigation of the ₱88.79 billion active multipurpose-building pipeline, opportunity cost, necessity, location, design, and evidence gaps.',
  datePublished: '2026-11-04',
  dateModified: '2026-11-05',
  inLanguage: ['en-PH', 'fil-PH'],
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const MULTIPURPOSE_EVIDENCE_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name: 'Busisi multipurpose-building public-value evidence queue',
  url: `${SITE.origin}/research/multipurpose-buildings/evidence/`,
  description: 'Project-level evidence states for 43 selected multipurpose-building records, covering identity, need, location, design, cost, delivery, and actual use.',
  datePublished: '2026-11-05',
  dateModified: '2026-11-05',
  temporalCoverage: '2024/2026',
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const FY2027_STAGE_CHANGES_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'AnalysisNewsArticle',
  headline: 'What changed between the FY2027 NEP and House project lists?',
  url: `${SITE.origin}/research/fy2027-nep-house-changes/`,
  description: 'A checked comparison of four FY2027 NEP and House project lists, showing changes, held-back rows, sources, and limits.',
  datePublished: '2026-11-04',
  dateModified: '2026-11-04',
  inLanguage: ['en-PH', 'fil-PH'],
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const FY2027_CHANGE_CONCENTRATION_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'AnalysisNewsArticle',
  headline: 'Where are FY2027 House-stage project-list changes concentrated?',
  url: `${SITE.origin}/research/fy2027-change-concentration/`,
  description: 'A clearly scoped ranking of FY2027 project-list differences by recorded program, region, office, and dataset labels.',
  datePublished: '2026-11-05',
  dateModified: '2026-11-05',
  inLanguage: ['en-PH', 'fil-PH'],
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const FY2027_HEALTH_FACILITY_CHANGES_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'AnalysisNewsArticle',
  headline: 'What changed in the FY2027 health-facility project list?',
  url: `${SITE.origin}/research/fy2027-health-facility-changes/`,
  description: 'A checked comparison of 746 FY2027 health-facility rows in the NEP and House lists, with source and spending limits explained.',
  datePublished: '2026-11-25',
  dateModified: '2026-11-25',
  inLanguage: ['en-PH', 'fil-PH'],
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const DPWH_PROGRESS_PATH = '/research/dpwh-progress-and-completion/';
const DPWH_PROGRESS_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'AnalysisNewsArticle',
  headline: dpwhProgressRelease.story.headline,
  url: dpwhProgressRelease.manifest.canonical_url,
  description: dpwhProgressRelease.story.deck,
  datePublished: dpwhProgressRelease.manifest.published_at,
  dateModified: dpwhProgressRelease.manifest.published_at,
  inLanguage: dpwhProgressRelease.story.language,
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const RESEARCH_RELEASE_HISTORY_SCHEMA = Object.freeze({
  '@context': 'https://schema.org',
  '@type': 'CollectionPage',
  name: 'Busisi corrections and research release history',
  url: `${SITE.origin}/research/releases/`,
  description: 'Earlier Busisi research versions, corrections, data updates, and editorial additions.',
  dateModified: '2026-11-05',
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const page = (html, status = 200) => response(html, {
  status,
  type: 'text/html; charset=utf-8',
  cache: status === 200 ? 'public, max-age=300' : 'no-store',
});

const response = (body, { status = 200, type, cache = 'public, max-age=3600' }) => new Response(body, {
  status,
  headers: {
    ...SECURITY_HEADERS,
    'cache-control': cache,
    'content-type': type,
  },
});

const latestEvidenceCheck = (...values) => values.reduce((latest, value) => {
  if (typeof value !== 'string' || !Number.isFinite(Date.parse(value))) return latest;
  if (!latest || Date.parse(value) > Date.parse(latest)) return value;
  return latest;
}, null);

const home = (checkedAt = null) => page(document({
  title: 'Busisi | Philippine public project evidence',
  description: SITE.description,
  canonicalPath: '/',
  body: homeBody(checkedAt),
  schema: checkedAt ? { ...HOME_SCHEMA, dateModified: checkedAt } : HOME_SCHEMA,
}));

const collectionSchema = (name, description, path) => ({
  '@context': 'https://schema.org',
  '@type': 'CollectionPage',
  name,
  description,
  url: `${SITE.origin}${path}`,
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const contractorDirectory = () => page(document({
  title: 'Philippine public project contractor directory | Busisi',
  description: 'Search contractor identities recorded in Philippine public project records and open source-linked activity profiles.',
  canonicalPath: '/contractors/',
  body: contractorDirectoryBody,
  schema: collectionSchema('Busisi contractor directory', 'Recorded contractor identities and associated Philippine public project evidence.', '/contractors/'),
}));

const places = () => page(document({
  title: 'Philippine public projects by recorded place | Busisi',
  description: 'Browse province, district-office, and region labels stated in Philippine public project records.',
  canonicalPath: '/places/',
  body: placesBody,
  schema: collectionSchema('Busisi place directory', 'Philippine public projects grouped by recorded source place labels.', '/places/'),
}));

const communityNeeds = (poverty = null) => page(document({
  title: 'What do Philippine communities need? | Busisi',
  description: 'Explore official 2024 PSA population and household counts, then use them as context when examining public projects and budgets.',
  canonicalPath: '/needs/',
  body: communityNeedsBody(poverty),
  schema: COMMUNITY_NEEDS_SCHEMA,
}));

const sources = () => page(document({
  title: 'Philippine public project source guide | Busisi',
  description: 'Understand the original publishers, access routes, processing, evidence desks, and source limitations behind Busisi records.',
  canonicalPath: '/sources/',
  body: sourcesBody,
  schema: collectionSchema('Busisi source guide', 'Source roles and evidence desks for Philippine public project records.', '/sources/'),
}));

const watch = (coverageRecord = null, sourceStatus = null) => page(document({
  title: 'Public project source watch | Busisi',
  description: 'See whether monitored sources changed, how many records passed checks, and what Busisi could not verify.',
  canonicalPath: '/watch/',
  body: watchBody(coverageRecord, sourceStatus),
  schema: collectionSchema('Busisi source watch', 'Monitoring status and publication coverage for Busisi public project evidence.', '/watch/'),
}));

const methodology = () => page(document({
  title: 'Methodology | Busisi',
  description: 'How Busisi downloads, checks, links, holds back, and publishes Philippine public budget records.',
  canonicalPath: '/methodology/',
  body: methodologyBody,
  schema: METHODOLOGY_SCHEMA,
}));

const coverage = (record, sourceStatus) => page(document({
  title: 'Evidence coverage status | Busisi',
  description: 'See how many project-image records passed, were held back, or are waiting to be checked again.',
  canonicalPath: '/coverage/',
  body: coverageStatusBody(record, sourceStatus),
  schema: COVERAGE_SCHEMA,
}));

const explore = () => page(document({
  title: 'Explore Philippine budget records | Busisi',
  description: 'Search saved GAA budget records, DPWH delivery records, possible links, and reviewed project pages.',
  canonicalPath: '/explore/',
  body: exploreBody,
  schema: EXPLORE_SCHEMA,
}));

const contracts = () => page(document({
  title: 'Philippine DPWH contract intelligence | Busisi',
  description: 'Search and compare 56,887 DPWH contract records by contractor, place, budget, status, sources, and questions to check.',
  canonicalPath: '/contracts/',
  body: contractExplorerBody,
  schema: CONTRACTS_SCHEMA,
}));

const projectTypes = () => page(document({
  title: 'Explore DPWH public works by project type | Busisi',
  description: 'Find Philippine roads, bridges, flood control, schools, health facilities, multipurpose buildings, and other DPWH projects by place, year, work, and status.',
  canonicalPath: '/projects/',
  body: projectTypesBody,
  schema: PROJECT_TYPES_SCHEMA,
}));

const signals = () => page(document({
  title: 'Philippine budget review desk | Busisi',
  description: 'Rank FY2027 budget changes, inspect concentrations and export source-linked review candidates generated without model inference.',
  canonicalPath: '/signals/',
  body: signalsBody,
  schema: SIGNALS_SCHEMA,
}));

const integrity = () => page(document({
  title: 'DPWH project records to check and contractor activity | Busisi',
  description: 'Find DPWH records with missing or conflicting details, understand each flag, open the source, and compare contractor activity.',
  canonicalPath: '/integrity/',
  body: integrityBody,
  schema: INTEGRITY_SCHEMA,
}));

const accountability = (summary, events) => page(document({
  title: 'Contractor accountability evidence | Busisi',
  description: 'Inspect strongly matched official contractor restrictions, low CPES ratings, and evidence-linked award-timing questions.',
  canonicalPath: '/accountability/',
  body: accountabilityBody(summary, events),
  schema: ACCOUNTABILITY_SCHEMA,
}));

const changes = () => page(document({
  title: 'FY2027 NEP to House budget changes | Busisi',
  description: 'Inspect provisional project-level additions, removals and amount changes between the FY2027 NEP and House bill with page-level evidence.',
  canonicalPath: '/changes/',
  body: changesBody,
  schema: CHANGES_SCHEMA,
}));

const agencies = () => page(document({
  title: 'FY2027 agency budget changes | Busisi',
  description: 'Compare checked FY2027 NEP and House bill totals across national budget groups, including separate Senate and House institutions.',
  canonicalPath: '/agencies/',
  body: agenciesBody,
  schema: AGENCIES_SCHEMA,
}));

const releases = () => page(document({
  title: 'FY2026 Philippine allotment releases | Busisi',
  description: 'Search checked official DBM allotment-release totals by department, attached agency, subunit, and Special Purpose Fund as of 31 October 2026.',
  canonicalPath: '/releases/',
  body: releasesBody,
  schema: RELEASES_SCHEMA,
}));

const sulit = () => page(document({
  title: 'Sulit Ba? FY2027 Philippine budget public value desk | Busisi',
  description: 'Test the ₱7.2 trillion FY2027 Philippine budget against public need, economic and social value, fiscal affordability, readiness, opportunity cost, and delivery evidence.',
  canonicalPath: '/sulit/',
  body: sulitBody,
  schema: PUBLIC_VALUE_SCHEMA,
}));

const budgetCycle = () => page(document({
  title: 'FY2027 Philippine budget publication trail | Busisi',
  description: 'Follow found and missing FY2027 Philippine budget documents from the NEP through House, Senate, bicameral, and enacted stages.',
  canonicalPath: '/budget-trail/',
  body: budgetCycleBody,
  schema: BUDGET_CYCLE_SCHEMA,
}));

const audit = (payload) => page(document({
  title: 'COA audit evidence for Philippine public projects | Busisi',
  description: 'Inspect official COA report coverage, project-level observation matches, cited pages, and explicit evidence gaps.',
  canonicalPath: '/audit/',
  body: coaDeskBody(payload),
  schema: COA_SCHEMA,
}));

const auditReport = (record) => {
  const path = `/audit/reports/${encodeURIComponent(record.report_id)}/`;
  return page(document({
    title: `${record.title} | Busisi`,
    description: `${record.report_type.replaceAll('_', ' ')} record for ${record.audited_entity}, showing source-copy status and report limits.`,
    canonicalPath: path,
    body: coaReportBody(record),
    schema: evidenceSchema(record.title, record.scope_note, path, record.fiscal_year),
  }));
};

const procurement = (payload) => page(document({
  title: 'Philippine public procurement evidence | Busisi',
  description: 'Trace exact contract IDs through official procurement plans, bid notices, and monitoring reports, with missing documents clearly marked.',
  canonicalPath: '/procurement/',
  body: procurementDeskBody(payload),
  schema: PROCUREMENT_SCHEMA,
}));

const questions = (records) => page(document({
  title: 'Questions Busisi can answer | Philippine budget evidence',
  description: 'See which Philippine budget questions current Busisi evidence can answer, partially answer, or cannot yet establish.',
  canonicalPath: '/questions/',
  body: questionsBody(records),
  schema: QUESTIONS_SCHEMA,
}));

const publicServices = (summary) => page(document({
  title: 'Schools and health facilities in Philippine budget records | Busisi',
  description: 'Search budget records and project contracts that name schools, hospitals, or health centers. See the amount, place, source, and anything that needs checking.',
  canonicalPath: '/public-services/',
  body: publicServicesBody(summary),
  schema: PUBLIC_SERVICES_SCHEMA,
}));

const research = () => page(document({
  title: 'Research and investigations | Busisi',
  description: 'Read dated Busisi investigations backed by reproducible Philippine public budget and project evidence.',
  canonicalPath: '/research/',
  body: researchIndexBody,
  schema: RESEARCH_SCHEMA,
}));

const multipurposeBuildings = () => page(document({
  title: 'How many multipurpose buildings are being built? | Busisi',
  description: 'Examine the ₱88.79 billion active multipurpose-building pipeline, whether need can be established, and what location, design, and delivery evidence remains missing.',
  canonicalPath: '/research/multipurpose-buildings/',
  body: multipurposeBuildingsBody,
  schema: MULTIPURPOSE_BUILDINGS_SCHEMA,
}));

const multipurposeEvidence = () => page(document({
  title: 'Multipurpose-building public value evidence | Busisi',
  description: 'Inspect project-level evidence states for 43 selected multipurpose-building records and see what is still needed to assess need, location, design, cost, delivery, and actual use.',
  canonicalPath: '/research/multipurpose-buildings/evidence/',
  body: multipurposeEvidenceBody,
  schema: MULTIPURPOSE_EVIDENCE_SCHEMA,
}));

const fy2027StageChanges = () => page(document({
  title: 'What changed from the FY2027 NEP to the House lists? | Busisi',
  description: 'Compare four FY2027 project lists and see which rows were added, removed, changed, unchanged, or held back, with careful evidence limits.',
  canonicalPath: '/research/fy2027-nep-house-changes/',
  body: fy2027StageChangesBody,
  schema: FY2027_STAGE_CHANGES_SCHEMA,
}));

const fy2027ChangeConcentration = () => page(document({
  title: 'Where are FY2027 project-list changes concentrated? | Busisi',
  description: 'See where FY2027 House-stage project-list differences cluster by recorded program, region, office, and dataset, with evidence limits.',
  canonicalPath: '/research/fy2027-change-concentration/',
  body: fy2027ChangeConcentrationBody,
  schema: FY2027_CHANGE_CONCENTRATION_SCHEMA,
}));

const fy2027HealthFacilityChanges = () => page(document({
  title: 'What changed in the FY2027 health-facility list? | Busisi',
  description: 'Compare 746 FY2027 health-facility rows in the NEP and House lists, see where amounts changed, and understand what the records do not prove.',
  canonicalPath: '/research/fy2027-health-facility-changes/',
  body: fy2027HealthFacilityChangesBody,
  schema: FY2027_HEALTH_FACILITY_CHANGES_SCHEMA,
}));

const dpwhProgress = () => page(document({
  title: `${dpwhProgressRelease.story.headline} | Busisi`,
  description: dpwhProgressRelease.story.deck,
  canonicalPath: DPWH_PROGRESS_PATH,
  body: dpwhProgressBody,
  schema: DPWH_PROGRESS_SCHEMA,
}));

const researchReleaseHistory = () => page(document({
  title: 'Corrections and research release history | Busisi',
  description: 'Inspect every published Busisi research version and see whether it is a correction, data update, or editorial addition.',
  canonicalPath: '/research/releases/',
  body: researchReleaseHistoryBody,
  schema: RESEARCH_RELEASE_HISTORY_SCHEMA,
}));

const facility = (payload) => {
  const { record } = payload;
  const path = `/facilities/${encodeURIComponent(record.facility_id)}/`;
  const description = `Official facility identity ${record.official_id}, its scoped registry evidence, and linked public budget and delivery records.`;
  return page(document({
    title: `${record.official_name} public records | Busisi`,
    description,
    canonicalPath: path,
    body: facilityBody(payload),
    schema: {
      '@context': 'https://schema.org',
      '@type': 'Dataset',
      name: record.official_name,
      identifier: record.official_id,
      description,
      spatialCoverage: `${record.municipality}, ${record.region}`,
      isAccessibleForFree: true,
    },
  }));
};

const evidenceSchema = (name, description, path, year) => ({
  '@context': 'https://schema.org',
  '@type': 'Dataset',
  name,
  description,
  url: `${SITE.origin}${path}`,
  temporalCoverage: String(year),
  spatialCoverage: 'Philippines',
  isAccessibleForFree: true,
  isPartOf: { '@type': 'WebSite', name: SITE.name, url: `${SITE.origin}/` },
});

const project = (payload) => page(document({
  title: `${payload.record.title} | Busisi`,
  description: `Project evidence comparing the FY ${payload.record.fiscal_year} approved budget with DPWH contract ${payload.record.contract_id}.`,
  canonicalPath: `/projects/${payload.record.slug}/`,
  body: enhancedProjectBody(payload),
  noindex: payload.record.is_quarantined,
  schema: {
    '@context': 'https://schema.org',
    '@type': 'Dataset',
    name: payload.record.title,
    description: payload.record.match_limitations,
    temporalCoverage: String(payload.record.fiscal_year),
    spatialCoverage: payload.record.location,
    isAccessibleForFree: true,
  },
}));

const recordPage = (kind, payload) => {
  const record = payload.record;
  const id = {
    budget: record.record_id,
    delivery: record.contract_id,
    candidate: record.candidate_id,
    change: record.record_id,
    integrity: record.signal_id,
  }[kind];
  const path = `/records/${kind}/${encodeURIComponent(id)}/`;
  const config = {
    budget: ['GAA appropriation record', record.description, budgetRecordBody, false],
    delivery: ['DPWH delivery record', record.description, deliveryRecordBody, false],
    candidate: ['Unreviewed candidate comparison', record.budget_description, candidateRecordBody, true],
    change: ['FY2027 budget stage comparison', record.title, changeRecordBody, true],
    integrity: ['Project integrity review signal', record.label, integrityRecordBody, true],
  }[kind];
  const [label, name, renderer, noindex] = config;
  const description = `${label}: ${name}. Supporting records, sources, limits, and related public records.`;
  return page(document({
    title: `${name} | Busisi`,
    description,
    canonicalPath: path,
    body: renderer(payload),
    noindex,
    schema: evidenceSchema(name, description, path, record.fiscal_year),
  }));
};

const contractPage = (payload) => {
  const record = payload.record;
  const path = `/contracts/${encodeURIComponent(record.contract_id)}/`;
  const description = `DPWH contract ${record.contract_id}: delivery details, document matches, sources, limits, and related public records.`;
  return page(document({
    title: `${record.description} | Busisi`,
    description,
    canonicalPath: path,
    body: deliveryRecordBody(payload),
    schema: evidenceSchema(record.description, description, path, record.fiscal_year),
  }));
};

const contractor = (payload) => {
  const record = payload.record;
  const path = `/contractors/${encodeURIComponent(record.contractor_key)}/`;
  const description = `Saved DPWH project-record activity associated with ${record.contractor_name}, with a dated PCAB list check and clear evidence limits.`;
  return page(document({
    title: `${record.contractor_name} project activity | Busisi`,
    description,
    canonicalPath: path,
    body: contractorRecordBody(payload),
    schema: evidenceSchema(record.contractor_name, description, path, `${record.first_year}/${record.last_year}`),
  }));
};

const notFound = (path) => page(document({
  title: 'Page not found | Busisi',
  description: 'The requested Busisi page is not available.',
  canonicalPath: path,
  noindex: true,
  schema: { '@context': 'https://schema.org', '@type': 'WebPage', name: 'Page not found' },
  body: `<section class="not-found"><p class="kicker">404</p><h1>Page not found</h1><p>The public record register is still in verification. Return to the overview or read how records must qualify for publication.</p><div class="actions"><a class="primary" href="/">Return home</a><a class="secondary" href="/methodology/">Read the methodology</a></div></section>`,
}), 404);

const robots = () => response(`User-agent: *
Allow: /
Allow: /api/v1/questions
Allow: /api/v1/public-services
Allow: /api/v1/public-services-summary
Allow: /api/v1/facility-registry-status
Allow: /api/v1/alerts
Allow: /api/v1/research
Allow: /api/v1
Allow: /api/v1/places
Allow: /api/v1/community-needs
Allow: /api/v1/community-needs-summary
Allow: /api/v1/poverty-status
Allow: /api/v1/project-types
Allow: /api/v1/project-types/summary
Allow: /feeds/updates.xml
Disallow: /api/
Disallow: /watchlist/
Sitemap: ${SITE.origin}/sitemap.xml
`, { type: 'text/plain; charset=utf-8' });

const sitemap = () => response(`<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>${SITE.origin}/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/sulit/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/explore/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/contracts/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/projects/</loc><lastmod>2026-11-15</lastmod></url>
  <url><loc>${SITE.origin}/contractors/</loc><lastmod>2026-11-04</lastmod></url>
  <url><loc>${SITE.origin}/places/</loc><lastmod>2026-11-04</lastmod></url>
  <url><loc>${SITE.origin}/needs/</loc><lastmod>2026-11-16</lastmod></url>
  <url><loc>${SITE.origin}/sources/</loc><lastmod>2026-11-04</lastmod></url>
  <url><loc>${SITE.origin}/watch/</loc><lastmod>2026-11-04</lastmod></url>
  <url><loc>${SITE.origin}/changes/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/agencies/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/releases/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/budget-trail/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/audit/</loc><lastmod>2026-11-15</lastmod></url>
  <url><loc>${SITE.origin}/procurement/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/audit/reports/coa-oda-consolidated-2025/</loc><lastmod>2026-11-15</lastmod></url>
  <url><loc>${SITE.origin}/audit/reports/coa-oda-consolidated-2024/</loc><lastmod>2026-11-15</lastmod></url>
  <url><loc>${SITE.origin}/audit/reports/coa-dpwh-region-i-sao-2023-02/</loc><lastmod>2026-11-15</lastmod></url>
  <url><loc>${SITE.origin}/audit/reports/coa-cpa-benguet-local-roads-2022/</loc><lastmod>2026-11-15</lastmod></url>
  <url><loc>${SITE.origin}/audit/reports/coa-cpa-capiz-fmr-2015-01/</loc><lastmod>2026-11-15</lastmod></url>
  <url><loc>${SITE.origin}/signals/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/integrity/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/accountability/</loc><lastmod>2026-11-04</lastmod></url>
  <url><loc>${SITE.origin}/coverage/</loc><lastmod>2026-11-04</lastmod></url>
  <url><loc>${SITE.origin}/questions/</loc><lastmod>2026-11-04</lastmod></url>
  <url><loc>${SITE.origin}/public-services/</loc><lastmod>2026-11-04</lastmod></url>
  <url><loc>${SITE.origin}/research/</loc><lastmod>2026-11-04</lastmod></url>
  <url><loc>${SITE.origin}/research/multipurpose-buildings/</loc><lastmod>2026-11-05</lastmod></url>
  <url><loc>${SITE.origin}/research/multipurpose-buildings/evidence/</loc><lastmod>2026-11-05</lastmod></url>
  <url><loc>${SITE.origin}/research/fy2027-nep-house-changes/</loc><lastmod>2026-11-04</lastmod></url>
  <url><loc>${SITE.origin}/research/fy2027-change-concentration/</loc><lastmod>2026-11-05</lastmod></url>
  <url><loc>${SITE.origin}/research/fy2027-health-facility-changes/</loc><lastmod>2026-11-25</lastmod></url>
  <url><loc>${SITE.origin}${DPWH_PROGRESS_PATH}</loc><lastmod>${dpwhProgressRelease.manifest.published_at}</lastmod></url>
  <url><loc>${SITE.origin}/research/releases/</loc><lastmod>2026-11-05</lastmod></url>
  <url><loc>${SITE.origin}/methodology/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/projects/corazon-2022-combined/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/projects/agoncillo-2023/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/projects/corazon-2024-phase-1/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/projects/corazon-2024-phase-2/</loc><lastmod>2026-11-03</lastmod></url>
  <url><loc>${SITE.origin}/projects/corazon-2025-completion/</loc><lastmod>2026-11-03</lastmod></url>
</urlset>
`, { type: 'application/xml; charset=utf-8' });

const llms = () => response(`# Busisi

Busisi is an independent, nonpartisan, and politically unaffiliated evidence desk helping Filipino citizens follow the records behind Philippine public projects.

Built and maintained by Auva Labs. Official publishers and data-access providers are credited separately and do not control Busisi methodology or publication decisions.

## Current status

Official source records and checked FY2027 stage comparisons are public. Suggested links between sources remain unreviewed unless a project page says Busisi checked them.

## Main pages

- Overview: ${SITE.origin}/
- Public value desk: ${SITE.origin}/sulit/
- Explorer: ${SITE.origin}/explore/
- Contract intelligence: ${SITE.origin}/contracts/
- Project type explorer: ${SITE.origin}/projects/
- Contractor directory: ${SITE.origin}/contractors/
- Place directory: ${SITE.origin}/places/
- Community needs: ${SITE.origin}/needs/
- Source guide: ${SITE.origin}/sources/
- Source watch: ${SITE.origin}/watch/
- Evidence update feed: ${SITE.origin}/feeds/updates.xml
- FY2027 budget changes: ${SITE.origin}/changes/
- Appropriation heads: ${SITE.origin}/agencies/
- FY2026 allotment releases: ${SITE.origin}/releases/
- FY2027 budget publication trail: ${SITE.origin}/budget-trail/
- COA audit evidence: ${SITE.origin}/audit/
- Procurement evidence: ${SITE.origin}/procurement/
- Budget review desk: ${SITE.origin}/signals/
- Project integrity desk: ${SITE.origin}/integrity/
- Contractor accountability evidence: ${SITE.origin}/accountability/
- Evidence coverage status: ${SITE.origin}/coverage/
- Evidence question catalogue: ${SITE.origin}/questions/
- Public services inventory: ${SITE.origin}/public-services/
- Research library: ${SITE.origin}/research/
- Multipurpose-building investigation: ${SITE.origin}/research/multipurpose-buildings/
- Multipurpose-building public-value evidence queue: ${SITE.origin}/research/multipurpose-buildings/evidence/
- FY2027 NEP-to-House project-list investigation: ${SITE.origin}/research/fy2027-nep-house-changes/
- FY2027 change-concentration investigation: ${SITE.origin}/research/fy2027-change-concentration/
- FY2027 health-facility list investigation: ${SITE.origin}/research/fy2027-health-facility-changes/
- DPWH contract progress and completion investigation: ${SITE.origin}${DPWH_PROGRESS_PATH}
- Corrections and research release history: ${SITE.origin}/research/releases/
- Methodology: ${SITE.origin}/methodology/

## Data catalogue

- Evidence questions and scope states: ${SITE.origin}/api/v1/questions
- Title-classified public services records: ${SITE.origin}/api/v1/public-services
- Public services record summary: ${SITE.origin}/api/v1/public-services-summary
- Official school-list check status: ${SITE.origin}/api/v1/facility-registry-status
- Public API catalogue: ${SITE.origin}/api/v1
- Projects grouped by recorded place: ${SITE.origin}/api/v1/places
- Official PSA population context: ${SITE.origin}/api/v1/community-needs
- PSA population coverage summary: ${SITE.origin}/api/v1/community-needs-summary
- PSA local poverty spreadsheet status: ${SITE.origin}/api/v1/poverty-status
- Projects grouped by type, purpose, and work: ${SITE.origin}/api/v1/project-types
- Evidence updates: ${SITE.origin}/api/v1/alerts
- Published research packages: ${SITE.origin}/api/v1/research
- Ready multipurpose-building editorial package: ${SITE.origin}/data/research/multipurpose-buildings/v6/editorial-package.json
- Ready FY2027 stage-change editorial package: ${SITE.origin}/data/research/fy2027-nep-house-changes/v1/editorial-package.json
- Ready FY2027 concentration editorial package: ${SITE.origin}/data/research/fy2027-change-concentration/v1/editorial-package.json
- Ready FY2027 health-facility editorial package: ${SITE.origin}/data/research/fy2027-health-facility-changes/v1/editorial-package.json
- Ready DPWH progress and completion editorial package: ${dpwhProgressRelease.editorial_package.package_base_url}/editorial-package.json
- Research release history: ${SITE.origin}/data/research/release-history.json

## Evidence and publication rules

- Preserve and identify the original source.
- Check calculated totals against published totals.
- Show identity-link evidence and confidence.
- Hold back weak, conflicting, or failed record links.
- Treat anomaly signals as questions for review, not proof of wrongdoing.
- Publish a suggested link as reviewed only after the documented review is complete.

## Editorial independence

- No affiliation with any politician, political party, candidate, or government faction.
- No endorsements and no inferred political motive.
- Apply the same published evidence rules to every agency, district, contractor, project, and public official.
- Publish coverage limits and correction history so possible sources of bias remain inspectable.
`, { type: 'text/plain; charset=utf-8' });

const assets = (path) => {
  if (path === '/assets/site.css' || path === '/assets/site-visual-v2.css' || path === '/assets/site-visual-v3.css' || path === '/assets/site-visual-v4.css' || path === '/assets/site-visual-v5.css' || path === '/assets/site-visual-v6.css' || path === '/assets/site-visual-v7.css' || path === '/assets/site-visual-v8.css' || path === '/assets/site-visual-v9.css' || path === '/assets/site-visual-v10.css' || path === '/assets/site-visual-v11.css' || path === '/assets/site-visual-v12.css' || path === '/assets/site-visual-v13.css' || path === '/assets/site-visual-v14.css' || path === '/assets/site-visual-v15.css' || path === '/assets/site-visual-v16.css' || path === '/assets/site-visual-v17.css' || path === '/assets/site-visual-v18.css' || path === '/assets/site-visual-v19.css' || path === '/assets/site-visual-v20.css' || path === '/assets/site-visual-v21.css' || path === '/assets/site-visual-v22.css') {
    return response(siteCss, { type: 'text/css; charset=utf-8', cache: 'public, max-age=604800, immutable' });
  }
  if (path === '/assets/favicon.svg') {
    return response(favicon, { type: 'image/svg+xml', cache: 'public, max-age=604800, immutable' });
  }
  return null;
};

const projectImage = async (env, imageId) => {
  if (!env.DB || !env.PROJECT_MEDIA || !/^[a-f0-9]{64}$/.test(imageId)) return null;
  const record = await env.DB.prepare(`
    SELECT archive_key, artifact_sha256, content_type
    FROM project_images WHERE image_id = ? AND publication_status = 'verified'
  `).bind(imageId).first();
  if (!record) return null;
  const object = await env.PROJECT_MEDIA.get(record.archive_key);
  if (!object?.body) return null;
  return new Response(object.body, {
    headers: {
      ...SECURITY_HEADERS,
      'cache-control': 'public, max-age=31536000, immutable',
      'content-type': record.content_type,
      etag: `"${record.artifact_sha256}"`,
    },
  });
};

const coaReportFile = async (env, reportId) => {
  if (!env.DB || !env.PROJECT_MEDIA || !/^[a-z0-9-]{1,160}$/.test(reportId)) return null;
  const record = await env.DB.prepare(`
    SELECT artifact_sha256
    FROM coa_reports
    WHERE report_id = ? AND acquisition_status = 'verified_archived'
  `).bind(reportId).first();
  if (!record?.artifact_sha256 || !/^[a-f0-9]{64}$/.test(record.artifact_sha256)) return null;
  const object = await env.PROJECT_MEDIA.get(`coa-reports/${record.artifact_sha256}.pdf`);
  if (!object?.body) return null;
  return new Response(object.body, {
    headers: {
      ...SECURITY_HEADERS,
      'cache-control': 'public, max-age=31536000, immutable',
      'content-disposition': `inline; filename="${reportId}.pdf"`,
      'content-type': 'application/pdf',
      etag: `"${record.artifact_sha256}"`,
    },
  });
};

const decodeRecordId = (value) => {
  try {
    const decoded = decodeURIComponent(value);
    if (!decoded || decoded.length > 512 || /[\u0000-\u001f\u007f]/.test(decoded)) return null;
    return decoded;
  } catch {
    return null;
  }
};

const decodeContractId = (value) => {
  const decoded = decodeRecordId(value)?.toUpperCase() || '';
  return /^[A-Z0-9]{3,12}$/.test(decoded) ? decoded : null;
};

const getRecordPayload = (database, kind, id) => ({
  budget: getBudgetRecord,
  delivery: getDeliveryRecord,
  candidate: getCandidateRecord,
  change: getChangeRecord,
  integrity: getIntegrityRecord,
}[kind])(database, id);

const route = (path) => {
  if (path === '/') return home();
  if (path === '/sulit' || path === '/sulit/') return sulit();
  if (path === '/explore' || path === '/explore/') return explore();
  if (path === '/contracts' || path === '/contracts/') return contracts();
  if (path === '/projects' || path === '/projects/') return projectTypes();
  if (path === '/contractors' || path === '/contractors/') return contractorDirectory();
  if (path === '/places' || path === '/places/') return places();
  if (path === '/needs' || path === '/needs/') return communityNeeds();
  if (path === '/research' || path === '/research/') return research();
  if (path === '/research/multipurpose-buildings' || path === '/research/multipurpose-buildings/') return multipurposeBuildings();
  if (path === '/research/multipurpose-buildings/evidence' || path === '/research/multipurpose-buildings/evidence/') return multipurposeEvidence();
  if (path === '/research/fy2027-nep-house-changes' || path === '/research/fy2027-nep-house-changes/') return fy2027StageChanges();
  if (path === '/research/fy2027-change-concentration' || path === '/research/fy2027-change-concentration/') return fy2027ChangeConcentration();
  if (path === '/research/fy2027-health-facility-changes' || path === '/research/fy2027-health-facility-changes/') return fy2027HealthFacilityChanges();
  if (path === DPWH_PROGRESS_PATH.slice(0, -1) || path === DPWH_PROGRESS_PATH) return dpwhProgress();
  if (path === '/research/releases' || path === '/research/releases/') return researchReleaseHistory();
  if (path === '/sources' || path === '/sources/') return sources();
  if (path === '/watch' || path === '/watch/') return watch();
  if (path === '/changes' || path === '/changes/') return changes();
  if (path === '/agencies' || path === '/agencies/') return agencies();
  if (path === '/releases' || path === '/releases/') return releases();
  if (path === '/budget-trail' || path === '/budget-trail/') return budgetCycle();
  if (path === '/signals' || path === '/signals/') return signals();
  if (path === '/integrity' || path === '/integrity/') return integrity();
  if (path === '/methodology' || path === '/methodology/') return methodology();
  if (path === '/watchlist' || path === '/watchlist/') {
    return Response.redirect(`${SITE.origin}/explore/?view=reviewed`, 302);
  }
  if (path === '/robots.txt') return robots();
  if (path === '/sitemap.xml') return sitemap();
  if (path === '/llms.txt') return llms();
  if (path === `/${INDEX_NOW_KEY}.txt`) {
    return response(`${INDEX_NOW_KEY}\n`, { type: 'text/plain; charset=utf-8' });
  }
  return assets(path);
};

export default {
  async fetch(request, env = {}) {
    const url = new URL(request.url);
    if (url.hostname.endsWith('.workers.dev')
      && (!env.MONITOR_TOKEN
        || request.headers.get('X-Busisi-Monitor-Token') !== env.MONITOR_TOKEN)) {
      return response('Not found\n', {
        status: 404,
        type: 'text/plain; charset=utf-8',
        cache: 'no-store',
      });
    }
    if (url.hostname === 'www.busisi.org') {
      url.hostname = 'busisi.org';
      return Response.redirect(url.toString(), 301);
    }
    if ((url.pathname === '/api/v1/research'
      || url.pathname === '/api/v1/research/history'
      || url.pathname === '/api/v1/research/multipurpose-buildings'
      || url.pathname === '/api/v1/research/fy2027-nep-house-changes'
      || url.pathname === '/api/v1/research/fy2027-change-concentration'
      || url.pathname === '/api/v1/research/fy2027-health-facility-changes'
      || url.pathname === '/api/v1/research/dpwh-progress-and-completion'
      || ((url.pathname === '/healthz' || url.pathname.startsWith('/api/')) && env.DB))) {
      return dataWorker.fetch(request, env);
    }
    if (!['GET', 'HEAD'].includes(request.method)) {
      return response('Method not allowed\n', { status: 405, type: 'text/plain; charset=utf-8', cache: 'no-store' });
    }
    let result = null;
    if (url.pathname === '/' && env.DB) {
      const [coverageResult, sourceResult] = await Promise.allSettled([
        getCoverageStatus(env.DB), getSourceMonitorStatus(env.DB),
      ]);
      const coverageStatus = coverageResult.status === 'fulfilled' ? coverageResult.value : null;
      const sourceStatus = sourceResult.status === 'fulfilled' ? sourceResult.value : null;
      result = home(latestEvidenceCheck(
        coverageStatus?.released_at,
        sourceStatus?.checked_at,
      ));
    }
    const imageMatch = url.pathname.match(/^\/media\/project-images\/([a-f0-9]{64})$/);
    if (imageMatch) result = await projectImage(env, imageMatch[1]);
    const auditFileMatch = url.pathname.match(
      /^\/audit\/reports\/([a-z0-9-]{1,160})\/source\.pdf$/,
    );
    if (!result && auditFileMatch) result = await coaReportFile(env, auditFileMatch[1]);
    const projectMatch = url.pathname.match(/^\/projects\/([a-z0-9-]+)\/?$/);
    if (projectMatch && env.DB) {
      const payload = await getEnhancedProject(env.DB, projectMatch[1]);
      if (payload) result = project(payload);
    }
    if (!result && (url.pathname === '/audit' || url.pathname === '/audit/') && env.DB) {
      result = audit(await getCoaDesk(env.DB));
    }
    if (!result && (url.pathname === '/procurement' || url.pathname === '/procurement/') && env.DB) {
      result = procurement(await getProcurementDesk(env.DB));
    }
    if (!result && (url.pathname === '/coverage' || url.pathname === '/coverage/') && env.DB) {
      const [coverageStatus, sourceStatus] = await Promise.all([
        getCoverageStatus(env.DB), getSourceMonitorStatus(env.DB),
      ]);
      result = coverage(coverageStatus, sourceStatus);
    }
    if (!result && (url.pathname === '/watch' || url.pathname === '/watch/') && env.DB) {
      const [coverageStatus, sourceStatus] = await Promise.all([
        getCoverageStatus(env.DB), getSourceMonitorStatus(env.DB),
      ]);
      result = watch(coverageStatus, sourceStatus);
    }
    if (!result && url.pathname === '/feeds/updates.xml' && env.DB) {
      result = response(alertsRss(await getAlertFeed(env.DB)), {
        type: 'application/rss+xml; charset=utf-8',
        cache: 'public, max-age=300',
      });
    }
    if (!result && (url.pathname === '/questions' || url.pathname === '/questions/') && env.DB) {
      result = questions(await getQuestionCatalogue(env.DB));
    }
    if (!result && (url.pathname === '/accountability' || url.pathname === '/accountability/') && env.DB) {
      const [summary, events] = await Promise.all([
        getAccountabilitySummary(env.DB), queryAccountabilityEvents(env.DB),
      ]);
      result = accountability(summary, events);
    }
    if (!result && (url.pathname === '/public-services' || url.pathname === '/public-services/') && env.DB) {
      result = publicServices(await getPublicServicesSummary(env.DB));
    }
    if (!result && (url.pathname === '/needs' || url.pathname === '/needs/') && env.DB) {
      result = communityNeeds(await getPovertyStatus(env.DB));
    }
    const facilityMatch = url.pathname.match(/^\/facilities\/([^/]+)\/?$/);
    if (!result && facilityMatch && env.DB) {
      const id = decodeRecordId(facilityMatch[1]);
      const payload = id ? await getFacility(env.DB, id) : null;
      if (payload) result = facility(payload);
    }
    const auditReportMatch = url.pathname.match(/^\/audit\/reports\/([a-z0-9-]+)\/?$/);
    if (!result && auditReportMatch && env.DB) {
      const record = await getCoaReport(env.DB, auditReportMatch[1]);
      if (record) result = auditReport(record);
    }
    const formerDeliveryMatch = url.pathname.match(/^\/records\/delivery\/([^/]+)\/?$/);
    if (!result && formerDeliveryMatch && env.DB) {
      const id = decodeContractId(formerDeliveryMatch[1]);
      const payload = id ? await getContractAcquisition(env.DB, id) : null;
      if (payload) {
        result = Response.redirect(`${SITE.origin}/contracts/${encodeURIComponent(id)}/`, 301);
      }
    }
    const contractMatch = url.pathname.match(/^\/contracts\/([^/]+)\/?$/);
    if (!result && contractMatch && env.DB) {
      const id = decodeContractId(contractMatch[1]);
      const payload = id ? await getContractAcquisition(env.DB, id) : null;
      if (payload) result = contractPage(payload);
    }
    const recordMatch = url.pathname.match(/^\/records\/(budget|delivery|candidate|change|integrity)\/([^/]+)\/?$/);
    if (!result && recordMatch && env.DB) {
      const id = decodeRecordId(recordMatch[2]);
      const payload = id ? await getRecordPayload(env.DB, recordMatch[1], id) : null;
      if (payload) result = recordPage(recordMatch[1], payload);
    }
    const contractorMatch = url.pathname.match(/^\/contractors\/([^/]+)\/?$/);
    if (!result && contractorMatch && env.DB) {
      const id = decodeRecordId(contractorMatch[1]);
      const payload = id ? await getContractorRecord(env.DB, id) : null;
      if (payload) result = contractor(payload);
    }
    result ??= route(url.pathname);
    if (!result && (url.pathname.startsWith('/assets/') || url.pathname.startsWith('/data/')) && env.ASSETS) {
      result = await env.ASSETS.fetch(request);
    }
    result ??= notFound(url.pathname);
    return request.method === 'HEAD' ? new Response(null, result) : result;
  },
};
