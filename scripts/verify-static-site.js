// Retain the legacy command while using the current static SEO pipeline.
const { spawnSync } = require('node:child_process');
const path = require('node:path');

const result = spawnSync('python3', [path.join(__dirname, 'seo.py'), 'check'], { stdio: 'inherit' });
if (result.error) throw result.error;
process.exitCode = result.status ?? 1;
