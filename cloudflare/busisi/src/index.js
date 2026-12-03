import {
  QueryError,
  exportRegisterCsv,
  getProject,
  parseRegisterQuery,
  queryRegister,
} from './query.js';
import {
  getExplorerStats,
  parseExplorerQuery,
  queryExplorer,
} from './explorer-query.js';
import { getChangeStats, parseChangeQuery, queryChanges } from './change-query.js';
import {
  getAgencyBudgetSummary,
  parseAgencyQuery,
  queryAgencyBudgets,
} from './agency-budget-query.js';
import {
  getAllotmentReleaseSummary,
  parseAllotmentReleaseQuery,
  queryAllotmentReleases,
} from './allotment-release-query.js';
import {
  getPublicValueSummary,
  queryPublicValueIndicators,
} from './public-value-query.js';
import {
  getBudgetCycleSummary,
  queryBudgetCycleDocuments,
} from './budget-cycle-query.js';
import { getSenateCommitteeRelease } from './senate-committee-query.js';
import { getCoaSummary, queryCoaReports } from './coa-query.js';
import { getProcurementSummary, queryProcurementRecords } from './procurement-query.js';
import { getAcquisitionCoverage } from './acquisition-coverage-query.js';
import { getCoverageStatus } from './coverage-status-query.js';
import { getSourceMonitorStatus } from './source-monitor-query.js';
import { getContractAcquisition } from './contract-acquisition-query.js';
import {
  exportContractIntelligenceCsv,
  getContractIntelligenceSummary,
  parseContractIntelligenceQuery,
  queryContractIntelligence,
} from './contract-intelligence-query.js';
import { queryContractOutcomes } from './outcome-query.js';
import {
  getContractEvidenceSummary,
  queryContractEvidenceItems,
} from './contract-evidence-query.js';
import {
  exportReviewCsv,
  getReviewSummary,
  parseReviewQuery,
  queryReviewConcentrations,
  queryReviewRankings,
} from './review-query.js';
import {
  exportIntegrityCsv,
  getIntegritySummary,
  parseConcentrationQuery,
  parseContractorQuery,
  parseIntegrityQuery,
  queryContractors,
  queryContractorConcentrations,
  queryIntegritySignals,
} from './integrity-query.js';
import {
  parseContractorProjectQuery,
  queryContractorProjects,
} from './contractor-activity-query.js';
import { getQuestionCatalogue, summarizeQuestionStates } from './questions-query.js';
import {
  getPublicServicesSummary,
  parsePublicServicesQuery,
  queryPublicServices,
} from './public-services-query.js';
import { getFacility } from './facility-query.js';
import { getFacilityRegistryStatus } from './facility-status-query.js';
import { parsePlaceQuery, queryPlaces } from './place-query.js';
import {
  getCommunityNeedsSummary,
  parseCommunityNeedsQuery,
  queryCommunityNeeds,
} from './community-needs-query.js';
import { getPovertyStatus } from './poverty-status-query.js';
import {
  getProjectTypeSummary,
  parseProjectTypeQuery,
  queryProjectTypes,
} from './project-type-query.js';
import {
  getAccountabilitySummary,
  getContractorAccountability,
  queryAccountabilityEvents,
} from './accountability-query.js';
import { getAlertFeed } from './alerts-query.js';
import {
  dpwhProgressRelease,
  fy2027ChangeConcentrationRelease,
  fy2027HealthFacilityChangesRelease,
  fy2027StageChangesRelease,
  multipurposeBuildingsRelease,
  researchCatalogue,
  researchReleaseHistory,
} from './research-data.js';

const API_PREFIX = '/api/v1/projects';
const MAX_SLUG_LENGTH = 160;
const EXPLORER_PATHS = Object.freeze({
  '/api/v1/budgets': 'budgets',
  '/api/v1/delivery': 'delivery',
  '/api/v1/candidates': 'candidates',
});

const API_CATALOGUE = Object.freeze([
  { path: '/api/v1/contracts', description: 'Contract and project evidence' },
  { path: '/api/v1/contractors', description: 'Recorded contractor activity' },
  { path: '/api/v1/places', description: 'Projects grouped by recorded place label' },
  { path: '/api/v1/community-needs', description: 'Official PSA population context by place' },
  { path: '/api/v1/poverty-status', description: 'Official PSA poverty spreadsheet check status' },
  { path: '/api/v1/project-types', description: 'Projects grouped by type, purpose, and work' },
  { path: '/api/v1/integrity-signals', description: 'Deterministic questions to check' },
  { path: '/api/v1/changes', description: 'FY2027 budget-stage comparisons' },
  { path: '/api/v1/senate-committee', description: 'FY2027 Senate committee-stage status' },
  { path: '/api/v1/agency-budgets', description: 'Appropriation-head comparisons' },
  { path: '/api/v1/allotment-releases', description: 'Official DBM allotment releases' },
  { path: '/api/v1/questions', description: 'Supported public evidence questions' },
  { path: '/api/v1/alerts', description: 'Bounded evidence update feed' },
  { path: '/api/v1/research', description: 'Published research package catalogue' },
]);

const jsonResponse = (body, status = 200) => new Response(JSON.stringify(body), {
  status,
  headers: { 'Content-Type': 'application/json; charset=utf-8' },
});

const decodedPathId = (value) => {
  try {
    const decoded = decodeURIComponent(value);
    return decoded && decoded.length <= 512 && !/[\u0000-\u001f\u007f]/.test(decoded)
      ? decoded : null;
  } catch {
    return null;
  }
};

const secure = (response, isApi) => {
  const secured = new Response(response.body, response);
  secured.headers.set('Cache-Control', isApi ? 'public, max-age=60' : 'public, max-age=300');
  secured.headers.set(
    'Content-Security-Policy',
    "default-src 'self'; base-uri 'none'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; img-src 'self' data:; object-src 'none'; script-src 'self'; style-src 'self'",
  );
  secured.headers.set('Permissions-Policy', 'camera=(), geolocation=(), microphone=()');
  secured.headers.set('Referrer-Policy', 'no-referrer');
  secured.headers.set('X-Content-Type-Options', 'nosniff');
  secured.headers.set('X-Frame-Options', 'DENY');
  return secured;
};

const rateLimit = async (request, environment) => {
  if (!environment.PUBLIC_API_RATE_LIMITER) return true;
  const client = request.headers.get('CF-Connecting-IP') || 'local-preview';
  const result = await environment.PUBLIC_API_RATE_LIMITER.limit({ key: client });
  return result.success;
};

const apiResponse = async (request, environment, url) => {
  if (!(await rateLimit(request, environment))) {
    return jsonResponse({ detail: 'too many requests' }, 429);
  }
  if (request.method !== 'GET') {
    return jsonResponse({ detail: 'method not allowed' }, 405);
  }
  if (url.pathname === '/healthz') {
    return jsonResponse({ ok: true, service: 'busisi-publication', read_only: true });
  }
  if (url.pathname === '/api/v1') {
    return jsonResponse({
      name: 'Busisi public evidence API',
      read_only: true,
      endpoints: API_CATALOGUE,
      evidence_boundary: 'A signal or comparison is a review lead, not proof of wrongdoing.',
      documentation: '/sources/',
    });
  }
  if (url.pathname === '/api/v1/places') {
    const query = parsePlaceQuery(url);
    const records = await queryPlaces(environment.DB, query);
    return jsonResponse({
      meta: {
        count: records.length,
        level: query.level,
        review_scope: 'recorded_dpwh_place_labels',
        boundary: 'Source labels are not verified geographic boundaries.',
      },
      data: records,
    });
  }
  if (url.pathname === '/api/v1/community-needs-summary') {
    return jsonResponse({ data: await getCommunityNeedsSummary(environment.DB) });
  }
  if (url.pathname === '/api/v1/poverty-status') {
    return jsonResponse({
      meta: { review_scope: 'official_psa_2023_local_poverty_source' },
      data: await getPovertyStatus(environment.DB),
    });
  }
  if (url.pathname === '/api/v1/community-needs') {
    const query = parseCommunityNeedsQuery(url);
    const records = await queryCommunityNeeds(environment.DB, query);
    return jsonResponse({
      meta: {
        count: records.length,
        level: query.level,
        review_scope: 'official_psa_2024_population_context',
        boundary: 'Population is context for public spending questions, not a red flag or finding.',
      },
      data: records,
    });
  }
  if (url.pathname === '/api/v1/project-types/summary') {
    return jsonResponse({
      meta: { review_scope: 'rule_classified_dpwh_project_records' },
      data: await getProjectTypeSummary(environment.DB),
    });
  }
  if (url.pathname === '/api/v1/project-types') {
    const query = parseProjectTypeQuery(url);
    const page = await queryProjectTypes(environment.DB, query);
    return jsonResponse({
      meta: {
        total: page.total,
        count: page.records.length,
        limit: query.limit,
        next_cursor: page.nextCursor,
        review_scope: 'rule_classified_dpwh_project_records',
        boundary: 'Tags describe source text. One project can have several tags.',
      },
      data: page.records,
    });
  }
  if (url.pathname === '/api/v1/stats') {
    return jsonResponse({ data: await getExplorerStats(environment.DB) });
  }
  if (url.pathname === '/api/v1/questions') {
    const records = await getQuestionCatalogue(environment.DB);
    return jsonResponse({
      meta: {
        total: records.length,
        states: summarizeQuestionStates(records),
        review_scope: 'evidence_question_catalogue',
      },
      data: records,
    });
  }
  if (url.pathname === '/api/v1/alerts') {
    const records = await getAlertFeed(environment.DB);
    return jsonResponse({
      meta: {
        total: records.length,
        review_scope: 'bounded_public_evidence_updates',
        rss: '/feeds/updates.xml',
      },
      data: records,
    });
  }
  if (url.pathname === '/api/v1/research') {
    return jsonResponse({
      meta: { total: researchCatalogue.length, review_scope: 'published_research_releases' },
      data: researchCatalogue,
    });
  }
  if (url.pathname === '/api/v1/research/history') {
    return jsonResponse({
      meta: {
        release_count: researchReleaseHistory.release_count,
        story_count: researchReleaseHistory.story_count,
        review_scope: 'published_research_release_history',
      },
      data: researchReleaseHistory,
    });
  }
  if (url.pathname === '/api/v1/research/multipurpose-buildings') {
    return jsonResponse({
      meta: {
        story_id: multipurposeBuildingsRelease.manifest.story_id,
        version: multipurposeBuildingsRelease.manifest.version,
        review_scope: 'published_multipurpose_building_investigation',
      },
      data: multipurposeBuildingsRelease,
    });
  }
  if (url.pathname === '/api/v1/research/fy2027-nep-house-changes') {
    return jsonResponse({
      meta: {
        story_id: fy2027StageChangesRelease.manifest.story_id,
        version: fy2027StageChangesRelease.manifest.version,
        review_scope: 'published_fy2027_nep_house_project_list_comparison',
      },
      data: fy2027StageChangesRelease,
    });
  }
  if (url.pathname === '/api/v1/research/fy2027-change-concentration') {
    return jsonResponse({
      meta: {
        story_id: fy2027ChangeConcentrationRelease.manifest.story_id,
        version: fy2027ChangeConcentrationRelease.manifest.version,
        review_scope: 'published_fy2027_project_list_concentration',
      },
      data: fy2027ChangeConcentrationRelease,
    });
  }
  if (url.pathname === '/api/v1/research/fy2027-health-facility-changes') {
    return jsonResponse({
      meta: {
        story_id: fy2027HealthFacilityChangesRelease.manifest.story_id,
        version: fy2027HealthFacilityChangesRelease.manifest.version,
        review_scope: 'published_fy2027_health_facility_project_list_comparison',
      },
      data: fy2027HealthFacilityChangesRelease,
    });
  }
  if (url.pathname === '/api/v1/research/dpwh-progress-and-completion') {
    return jsonResponse({
      meta: {
        story_id: dpwhProgressRelease.manifest.story_id,
        version: dpwhProgressRelease.manifest.version,
        review_scope: 'saved_dpwh_contract_status_and_progress',
      },
      data: dpwhProgressRelease,
    });
  }
  if (url.pathname === '/api/v1/public-services-summary') {
    return jsonResponse({
      meta: { review_scope: 'title_classified_public_service_records' },
      data: await getPublicServicesSummary(environment.DB),
    });
  }
  if (url.pathname === '/api/v1/facility-registry-status') {
    return jsonResponse({
      meta: { review_scope: 'official_facility_registry_release_gate' },
      data: await getFacilityRegistryStatus(environment.DB),
    });
  }
  if (url.pathname === '/api/v1/public-services') {
    const query = parsePublicServicesQuery(url);
    const page = await queryPublicServices(environment.DB, query);
    return jsonResponse({
      meta: {
        total: page.total,
        count: page.records.length,
        limit: query.limit,
        next_cursor: page.nextCursor,
        review_scope: 'title_classified_public_service_records',
      },
      data: page.records,
    });
  }
  const facilityMatch = url.pathname.match(/^\/api\/v1\/facilities\/([^/]+)$/);
  if (facilityMatch) {
    const facilityId = decodedPathId(facilityMatch[1]);
    const facility = facilityId ? await getFacility(environment.DB, facilityId) : null;
    if (!facility) return jsonResponse({ detail: 'facility not found' }, 404);
    return jsonResponse({
      meta: { review_scope: 'official_facility_identity_and_linked_records' },
      data: facility,
    });
  }
  if (url.pathname === '/api/v1/change-stats') {
    return jsonResponse({ data: await getChangeStats(environment.DB) });
  }
  if (url.pathname === '/api/v1/agency-budget-summary') {
    return jsonResponse({ data: await getAgencyBudgetSummary(environment.DB) });
  }
  if (url.pathname === '/api/v1/agency-budgets') {
    const query = parseAgencyQuery(url);
    const page = await queryAgencyBudgets(environment.DB, query);
    return jsonResponse({
      meta: {
        total: page.total,
        count: page.records.length,
        limit: query.limit,
        next_cursor: page.nextCursor,
        review_scope: 'reconciled_appropriation_head_totals',
      },
      data: page.records,
    });
  }
  if (url.pathname === '/api/v1/allotment-release-summary') {
    return jsonResponse({ data: await getAllotmentReleaseSummary(environment.DB) });
  }
  if (url.pathname === '/api/v1/allotment-releases') {
    const query = parseAllotmentReleaseQuery(url);
    const page = await queryAllotmentReleases(environment.DB, query);
    return jsonResponse({
      meta: {
        total: page.total,
        count: page.records.length,
        limit: query.limit,
        next_cursor: page.nextCursor,
        review_scope: 'official_dbm_allotment_releases',
      },
      data: page.records,
    });
  }
  if (url.pathname === '/api/v1/public-value-summary') {
    return jsonResponse({ data: await getPublicValueSummary(environment.DB) });
  }
  if (url.pathname === '/api/v1/public-value-indicators') {
    return jsonResponse({
      meta: { review_scope: 'official_dbm_fiscal_program' },
      data: await queryPublicValueIndicators(environment.DB),
    });
  }
  if (url.pathname === '/api/v1/budget-cycle') {
    return jsonResponse({ data: await getBudgetCycleSummary(environment.DB) });
  }
  if (url.pathname === '/api/v1/budget-cycle/documents') {
    const records = await queryBudgetCycleDocuments(environment.DB);
    return jsonResponse({
      meta: {
        total: records.length,
        review_scope: 'source_separated_budget_cycle_catalogue',
      },
      data: records,
    });
  }
  if (url.pathname === '/api/v1/senate-committee') {
    return jsonResponse({
      meta: {
        review_scope: 'official_senate_committee_changes',
        boundary: 'A committee-stage change is not the final enacted budget.',
        displayed_changes_limit: 100,
      },
      data: await getSenateCommitteeRelease(environment.DB),
    });
  }
  if (url.pathname === '/api/v1/coa-summary') {
    return jsonResponse({ data: await getCoaSummary(environment.DB) });
  }
  if (url.pathname === '/api/v1/coa-reports') {
    const records = await queryCoaReports(environment.DB);
    return jsonResponse({
      meta: { total: records.length, review_scope: 'official_coa_report_catalogue' },
      data: records,
    });
  }
  if (url.pathname === '/api/v1/procurement-summary') {
    return jsonResponse({ data: await getProcurementSummary(environment.DB) });
  }
  if (url.pathname === '/api/v1/procurement-records') {
    const records = await queryProcurementRecords(environment.DB);
    return jsonResponse({
      meta: { total: records.length, review_scope: 'exact_official_procurement_evidence' },
      data: records,
    });
  }
  if (url.pathname === '/api/v1/acquisition-coverage') {
    return jsonResponse({
      meta: { review_scope: 'full_contract_universe_acquisition' },
      data: await getAcquisitionCoverage(environment.DB),
    });
  }
  if (url.pathname === '/api/v1/coverage-status') {
    return jsonResponse({
      meta: { review_scope: 'gated_project_image_coverage_release' },
      data: await getCoverageStatus(environment.DB),
    });
  }
  if (url.pathname === '/api/v1/source-monitor-status') {
    return jsonResponse({
      meta: { review_scope: 'automated_source_revision_monitor' },
      data: await getSourceMonitorStatus(environment.DB),
    });
  }
  if (url.pathname === '/api/v1/accountability-summary') {
    return jsonResponse({
      meta: { review_scope: 'strong_identity_official_accountability_evidence' },
      data: await getAccountabilitySummary(environment.DB),
    });
  }
  if (url.pathname === '/api/v1/accountability-events') {
    const records = await queryAccountabilityEvents(environment.DB);
    return jsonResponse({
      meta: {
        total: records.length,
        review_scope: 'strong_identity_official_accountability_evidence',
      },
      data: records,
    });
  }
  if (url.pathname === '/api/v1/contract-intelligence-summary') {
    return jsonResponse({ data: await getContractIntelligenceSummary(environment.DB) });
  }
  if (url.pathname === '/api/v1/contracts' || url.pathname === '/api/v1/contracts.csv') {
    const query = parseContractIntelligenceQuery(url);
    if (url.pathname.endsWith('.csv')) {
      const document = await exportContractIntelligenceCsv(environment.DB, query);
      return new Response(document, {
        headers: {
          'Content-Disposition': 'attachment; filename=busisi-contract-evidence.csv',
          'Content-Type': 'text/csv; charset=utf-8',
          'X-Export-Row-Limit': '10000',
        },
      });
    }
    const page = await queryContractIntelligence(environment.DB, query);
    return jsonResponse({
      meta: {
        total: page.total,
        count: page.records.length,
        limit: query.limit,
        next_cursor: page.nextCursor,
        review_scope: 'contract_intelligence_evidence',
      },
      data: page.records,
    });
  }
  const contractMatch = url.pathname.match(/^\/api\/v1\/contracts\/([^/]+)$/);
  if (contractMatch) {
    let contractId = '';
    try {
      contractId = decodeURIComponent(contractMatch[1]).toUpperCase();
    } catch {
      return jsonResponse({ detail: 'contract not found' }, 404);
    }
    if (!/^[A-Z0-9]{3,12}$/.test(contractId)) {
      return jsonResponse({ detail: 'contract not found' }, 404);
    }
    const contract = await getContractAcquisition(environment.DB, contractId);
    return contract
      ? jsonResponse({
        meta: { review_scope: 'contract_acquisition_evidence' },
        data: contract,
      })
      : jsonResponse({ detail: 'contract not found' }, 404);
  }
  if (url.pathname === '/api/v1/contract-outcomes') {
    const outcomes = await queryContractOutcomes(environment.DB);
    return jsonResponse({
      meta: {
        total: outcomes.length,
        review_scope: 'deterministic_cross_source_contract_outcomes',
      },
      data: outcomes,
    });
  }
  if (url.pathname === '/api/v1/contract-evidence') {
    const [summary, records] = await Promise.all([
      getContractEvidenceSummary(environment.DB),
      queryContractEvidenceItems(environment.DB),
    ]);
    return jsonResponse({
      meta: {
        total: records.length,
        contracts: Number(summary.metadata.contract_count || 0),
        retry_items: Number(summary.metadata.retry_item_count || 0),
        statuses: summary.statuses,
        review_scope: 'contract_lifecycle_document_acquisition',
      },
      data: records,
    });
  }
  if (url.pathname === '/api/v1/changes') {
    const query = parseChangeQuery(url);
    const page = await queryChanges(environment.DB, query);
    return jsonResponse({
      meta: {
        total: page.total,
        count: page.records.length,
        limit: query.limit,
        next_cursor: page.nextCursor,
        review_scope: 'provisional_stage_comparisons',
      },
      data: page.records,
    });
  }
  if (url.pathname === '/api/v1/review-summary') {
    return jsonResponse({ data: await getReviewSummary(environment.DB) });
  }
  if (url.pathname === '/api/v1/review-rankings') {
    const query = parseReviewQuery(url);
    const page = await queryReviewRankings(environment.DB, query);
    return jsonResponse({
      meta: {
        total: page.total,
        count: page.records.length,
        review_scope: 'deterministic_review_candidates',
      },
      data: page.records,
    });
  }
  if (url.pathname === '/api/v1/review-concentrations') {
    const query = parseReviewQuery(url);
    return jsonResponse({
      meta: { review_scope: 'deterministic_aggregate' },
      data: await queryReviewConcentrations(environment.DB, query),
    });
  }
  if (url.pathname === '/api/v1/review.csv') {
    const query = parseReviewQuery(url);
    const document = await exportReviewCsv(environment.DB, query);
    return new Response(document, {
      headers: {
        'Content-Disposition': 'attachment; filename=busisi-review-candidates.csv',
        'Content-Type': 'text/csv; charset=utf-8',
      },
    });
  }
  if (url.pathname === '/api/v1/integrity-summary') {
    return jsonResponse({ data: await getIntegritySummary(environment.DB) });
  }
  if (url.pathname === '/api/v1/integrity-signals') {
    const query = parseIntegrityQuery(url);
    const page = await queryIntegritySignals(environment.DB, query);
    return jsonResponse({
      meta: {
        total: page.total,
        count: page.records.length,
        limit: query.limit,
        next_cursor: page.nextCursor,
        review_scope: 'deterministic_source_review',
      },
      data: page.records,
    });
  }
  if (url.pathname === '/api/v1/integrity.csv') {
    const query = parseIntegrityQuery(url);
    const document = await exportIntegrityCsv(environment.DB, query);
    return new Response(document, {
      headers: {
        'Content-Disposition': 'attachment; filename=busisi-project-integrity-signals.csv',
        'Content-Type': 'text/csv; charset=utf-8',
      },
    });
  }
  if (url.pathname === '/api/v1/contractors') {
    const query = parseContractorQuery(url);
    const page = await queryContractors(environment.DB, query);
    return jsonResponse({
      meta: {
        total: page.total,
        count: page.records.length,
        limit: query.limit,
        next_cursor: page.nextCursor,
        review_scope: 'archived_dpwh_contract_aggregation',
      },
      data: page.records,
    });
  }
  const contractorProjectsMatch = url.pathname.match(
    /^\/api\/v1\/contractors\/([^/]+)\/projects$/,
  );
  const contractorAccountabilityMatch = url.pathname.match(
    /^\/api\/v1\/contractors\/([^/]+)\/accountability$/,
  );
  if (contractorAccountabilityMatch) {
    const contractorKey = decodedPathId(contractorAccountabilityMatch[1]);
    if (!contractorKey || !/^(?:pcab:\d+|name:[a-f0-9]{64})$/.test(contractorKey)) {
      return jsonResponse({ detail: 'contractor not found' }, 404);
    }
    const exists = await environment.DB.prepare(
      'SELECT contractor_key FROM contractor_rankings WHERE contractor_key = ?',
    ).bind(contractorKey).first();
    if (!exists) return jsonResponse({ detail: 'contractor not found' }, 404);
    return jsonResponse({
      meta: { review_scope: 'contractor_accountability_evidence_timeline' },
      data: await getContractorAccountability(environment.DB, contractorKey),
    });
  }
  if (contractorProjectsMatch) {
    let contractorKey = '';
    try {
      contractorKey = decodeURIComponent(contractorProjectsMatch[1]);
    } catch {
      return jsonResponse({ detail: 'contractor not found' }, 404);
    }
    if (!/^(?:pcab:\d+|name:[a-f0-9]{64})$/.test(contractorKey)) {
      return jsonResponse({ detail: 'contractor not found' }, 404);
    }
    const exists = await environment.DB.prepare(
      'SELECT contractor_key FROM contractor_rankings WHERE contractor_key = ?',
    ).bind(contractorKey).first();
    if (!exists) return jsonResponse({ detail: 'contractor not found' }, 404);
    const query = parseContractorProjectQuery(url);
    const page = await queryContractorProjects(environment.DB, contractorKey, query);
    return jsonResponse({
      meta: {
        total: page.total,
        count: page.records.length,
        limit: query.limit,
        next_cursor: page.nextCursor,
        review_scope: 'structured_contractor_project_associations',
        budget_boundary: 'full_project_budget_not_party_share',
      },
      data: page.records,
    });
  }
  if (url.pathname === '/api/v1/contractor-concentrations') {
    const query = parseConcentrationQuery(url);
    return jsonResponse({
      meta: {
        review_scope: 'archived_dpwh_party_association_concentration',
        denominator: 'contractor_party_associations',
      },
      data: await queryContractorConcentrations(environment.DB, query),
    });
  }
  const collection = EXPLORER_PATHS[url.pathname];
  if (collection) {
    const query = parseExplorerQuery(url, collection);
    const page = await queryExplorer(environment.DB, query);
    return jsonResponse({
      meta: {
        total: page.total,
        count: page.records.length,
        limit: query.limit,
        next_cursor: page.nextCursor,
        review_scope: collection === 'candidates' ? 'unreviewed_candidates' : 'official_source_records',
      },
      data: page.records,
    });
  }
  const query = parseRegisterQuery(url);
  if (url.pathname === API_PREFIX) {
    const page = await queryRegister(environment.DB, query);
    return jsonResponse({
      meta: {
        total: page.total,
        count: page.records.length,
        limit: query.limit,
        next_cursor: page.nextCursor,
        release_scope: 'reviewed_golden_set',
      },
      data: page.records,
    });
  }
  if (url.pathname === `${API_PREFIX}.csv`) {
    const document = await exportRegisterCsv(environment.DB, query);
    return new Response(document, {
      headers: {
        'Content-Disposition': 'attachment; filename=busisi-project-records.csv',
        'Content-Type': 'text/csv; charset=utf-8',
      },
    });
  }
  const slug = decodeURIComponent(url.pathname.slice(`${API_PREFIX}/`.length));
  if (!/^[a-z0-9-]+$/.test(slug) || slug.length > MAX_SLUG_LENGTH) {
    return jsonResponse({ detail: 'project not found' }, 404);
  }
  const dossier = await getProject(environment.DB, slug);
  return dossier
    ? jsonResponse({ data: dossier })
    : jsonResponse({ detail: 'project not found' }, 404);
};

const isApiPath = (pathname) => pathname === '/healthz' || pathname.startsWith('/api/');

export default {
  async fetch(request, environment) {
    const url = new URL(request.url);
    const api = isApiPath(url.pathname);
    try {
      const response = api
        ? await apiResponse(request, environment, url)
        : await environment.ASSETS.fetch(request);
      return secure(response, api);
    } catch (error) {
      if (error instanceof QueryError) {
        return secure(jsonResponse({ detail: error.message }, error.status), true);
      }
      console.error('Busisi request failed', error);
      return secure(jsonResponse({ detail: 'service unavailable' }, 503), api);
    }
  },
};
