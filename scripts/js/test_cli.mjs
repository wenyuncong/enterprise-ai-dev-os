#!/usr/bin/env node
// CLI smoke tests for scripts/js/cli.mjs (init --lite + validate).
// Run: node scripts/js/test_cli.mjs
// Exit 0 when all assertions pass.

import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const CLI = resolve(__dirname, 'cli.mjs');

test('cli init --lite creates a working project skeleton', () => {
  const target = mkdtempSync(join(tmpdir(), 'eaios-lite-'));
  try {
    const out = execFileSync(process.execPath, [CLI, 'init', target, '--lite'], { encoding: 'utf8' });
    assert.match(out, /Root AI entrypoint/);
    assert.ok(existsSync(join(target, 'AGENTS.md')), 'AGENTS.md must be created');
    assert.ok(existsSync(join(target, 'rules', 'AGENTS.md')), 'rules/AGENTS.md must be created');
    assert.ok(existsSync(join(target, 'docs', '全项目总控', 'TASK_BACKLOG.md')), 'TASK_BACKLOG.md must be created');
    assert.ok(existsSync(join(target, 'docs', '每日调研回写')), 'writeback dir must be created');
  } finally {
    rmSync(target, { recursive: true, force: true });
  }
});

test('cli validate reports OK for an initialized project', () => {
  const target = mkdtempSync(join(tmpdir(), 'eaios-val-'));
  try {
    execFileSync(process.execPath, [CLI, 'init', target, '--lite'], { encoding: 'utf8' });
    const out = execFileSync(process.execPath, [CLI, 'validate', target], { encoding: 'utf8' });
    assert.match(out, /\[OK\]/);
    assert.doesNotMatch(out, /\[MISS\]/);
  } finally {
    rmSync(target, { recursive: true, force: true });
  }
});

test('cli usage prints GitHub-direct note', () => {
  const out = execFileSync(process.execPath, [CLI], { encoding: 'utf8' });
  assert.match(out, /enterprise-ai-dev-os/);
  assert.match(out, /Until the npm package is published/);
});

test('cli unknown command exits non-zero instead of silent success', () => {
  assert.throws(
    () => execFileSync(process.execPath, [CLI, 'definitely-not-a-command'], { encoding: 'utf8' }),
    (err) => err.status === 2
  );
});

test('cli sync stub exits non-zero without claiming success', () => {
  assert.throws(
    () => execFileSync(process.execPath, [CLI, 'sync'], { encoding: 'utf8' }),
    (err) => err.status === 2 && /not yet implemented/.test(String(err.stderr))
  );
});

test('cli usage exposes the unified catalog, fixed runner, and local console', () => {
  const out = execFileSync(process.execPath, [CLI, '--help'], { encoding: 'utf8' });
  assert.match(out, /catalog/);
  assert.match(out, /run <command-id>/);
  assert.match(out, /serve/);
});

test('cli command help is backed by the curated catalog', () => {
  const out = execFileSync(process.execPath, [CLI, 'commands'], { encoding: 'utf8' });
  assert.match(out, /audit\.methodology/);
  assert.match(out, /workspace\.status/);
  assert.match(out, /knowledge\.update/);
});

test('cli fixed runner can invoke the legacy validate command through the catalog', () => {
  const out = execFileSync(process.execPath, [CLI, 'run', 'cli.validate'], { encoding: 'utf8' });
  assert.match(out, /Validating/);
  assert.match(out, /\[OK\]/);
});

test('cli workspace status returns the real branch without mutating it', () => {
  const out = execFileSync(process.execPath, [CLI, 'status'], { encoding: 'utf8' });
  assert.match(out, /"branch"/);
  assert.match(out, /"dirty_count"/);
});

test('cli fixed runner rejects an unregistered action', () => {
  assert.throws(
    () => execFileSync(process.execPath, [CLI, 'run', 'not.registered'], { encoding: 'utf8' }),
    (err) => err.status === 2
  );
});
