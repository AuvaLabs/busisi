const safeFacilityRegistryHeadings = Object.freeze([
  'DepEd school list is temporarily under maintenance',
  'Official school list is currently blocked',
  'The official school list needs checking',
  'The school list passed, but links still need review',
  'The school-link review did not pass',
  'The checked school links are ready to publish',
  'The checked school links are published',
]);

export const hasSafeFacilityRegistryState = (document) =>
  safeFacilityRegistryHeadings.some((heading) => document.includes(heading));

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// A response is usable only after its entire body has arrived. HTTP failures
// and content mismatches remain visible to the existing contract assertions.
export const fetchWithTransportRetry = async (
  url,
  options = {},
  { fetcher = fetch, delay = wait, timeoutMs = 15_000 } = {},
) => {
  const method = (options.method ?? 'GET').toUpperCase();
  const attempts = ['GET', 'HEAD'].includes(method) ? 3 : 1;
  for (let attempt = 1; attempt <= attempts; attempt++) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), timeoutMs);
    try {
      const response = await fetcher(url, { ...options, signal: controller.signal });
      if (response.body === null) return response;
      const body = await response.arrayBuffer();
      return new Response(body, {
        status: response.status,
        statusText: response.statusText,
        headers: response.headers,
      });
    } catch (error) {
      if (!(error instanceof TypeError) && error?.name !== 'AbortError') throw error;
      if (attempt === attempts) {
        const path = new URL(url).pathname;
        const reason = error.name === 'AbortError' ? 'read timeout' : 'connection or body read';
        throw new Error(`${path}: transport failure after ${attempts} attempt${attempts === 1 ? '' : 's'} (${reason})`, { cause: error });
      }
    } finally {
      clearTimeout(timeout);
    }
    await delay(500 * attempt);
  }
};
