import { spawnSync } from 'node:child_process';

const approval = '--approved-cloudflare-usage';
const argumentsForWrangler = process.argv.slice(2);

if (!argumentsForWrangler.includes(approval)) {
  console.error('Cloudflare usage requires explicit approval before deployment.');
  process.exitCode = 2;
} else {
  const result = spawnSync(
    'wrangler',
    ['deploy', '--config', 'wrangler.jsonc', ...argumentsForWrangler.filter((value) => value !== approval)],
    { stdio: 'inherit' },
  );
  if (result.error) console.error(result.error.message);
  process.exitCode = result.status ?? 1;
}
