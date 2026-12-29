#!/usr/bin/env node
// Enterprise AI Development OS CLI
// Usage: npx enterprise-ai-dev-os <command>

import { readFileSync, writeFileSync, existsSync, mkdirSync, readdirSync, statSync, copyFileSync } from 'node:fs';
import { join, dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const __dirname = dirname(fileURLToPath(import.meta.url));
const PKG_ROOT = resolve(__dirname, '..', '..');
const CATALOG_PATH = join(PKG_ROOT, 'scripts', 'config', 'methodology-command-catalog.json');
let cachedPython = '';

const USAGE = `
enterprise-ai-dev-os <command>

NOTE: Until the npm package is published, run via GitHub instead:
  npx github:wenyuncong/enterprise-ai-dev-os <command>
  Or use scripts/ps1/install.ps1 or scripts/sh/install.sh.

Commands:
  init [path]      Initialize methodology in a project (default: current dir)
    --lite          Use lite version (default: rules, minimal docs)
    --full          Use full version (rules, official skills, tools)

  install [path]   Alias of init
  validate [path]  Check project methodology health
  sync [path]      Reserved; currently returns an explicit not-implemented error

  catalog          Print the complete machine-readable command catalog
  commands         Show curated command help (use --json for curated JSON)
  run <command-id> Run one curated command or fixed group, without extra argv
  status           Read branch, remotes, and working-tree state
  env              Run the existing quick environment check
  discover         Discover existing project automation
  audit            Run all curated quality gates
  test             Run all curated regressions
  knowledge        Refresh architecture and local command-center pages
  generate         Refresh only command catalog and local pages
  serve [--port N] Start the loopback-only local console (default: 8766)

Examples:
  npx enterprise-ai-dev-os init ./my-project --full
  npx enterprise-ai-dev-os validate
  node scripts/js/cli.mjs commands
  node scripts/js/cli.mjs run audit.methodology
  node scripts/js/cli.mjs knowledge
  node scripts/js/cli.mjs serve
`;

function usage(exitCode = 0) {
  console.log(USAGE);
  process.exit(exitCode);
}

function copyDir(src, dest) {
  if (!existsSync(src)) return;
  mkdirSync(dest, { recursive: true });
  for (const entry of readdirSync(src)) {
    const srcPath = join(src, entry);
    const destPath = join(dest, entry);
    if (statSync(srcPath).isDirectory()) {
      copyDir(srcPath, destPath);
    } else {
      copyFileSync(srcPath, destPath);
    }
  }
}

function copyPath(src, dest) {
  if (!existsSync(src)) return;
  const srcStat = statSync(src);
  if (srcStat.isDirectory()) {
    copyDir(src, dest);
    return;
  }
  mkdirSync(dirname(dest), { recursive: true });
  copyFileSync(src, dest);
}

function countFiles(dir) {
  if (!existsSync(dir)) return 0;
  let count = 0;
  for (const entry of readdirSync(dir)) {
    const p = join(dir, entry);
    if (statSync(p).isDirectory()) {
      count += countFiles(p);
    } else {
      count++;
    }
  }
  return count;
}

// ── init ──────────────────────────────────────────────
function cmdInit(targetPath, mode = 'full') {
  const target = resolve(targetPath || '.');
  const sourceRoot = mode === 'lite' ? join(PKG_ROOT, 'lite') : PKG_ROOT;

  console.log(`\n  Initializing ${mode === 'lite' ? 'lite' : 'full'} methodology in:`);
  console.log(`  ${target}\n`);

  const copies = mode === 'lite' ? [
    { src: join(sourceRoot, 'rules', 'AGENTS.md'), dest: join(target, 'AGENTS.md'), label: 'Root AI entrypoint' },
    { src: join(sourceRoot, 'rules'), dest: join(target, 'rules'), label: 'Rules engine' },
    { src: join(sourceRoot, 'docs', '_templates'), dest: join(target, 'docs', '_templates'), label: 'Doc templates' },
  ] : [
    { src: join(sourceRoot, 'AGENTS.md'), dest: join(target, 'AGENTS.md'), label: 'Root AI entrypoint' },
    { src: join(sourceRoot, 'CLAUDE.md'), dest: join(target, 'CLAUDE.md'), label: 'Claude Code entrypoint' },
    { src: join(sourceRoot, 'rules'), dest: join(target, 'rules'), label: 'Rules engine' },
    { src: join(sourceRoot, 'skills'), dest: join(target, 'skills'), label: 'Official skills' },
    { src: join(sourceRoot, 'docs', '_templates'), dest: join(target, 'docs', '_templates'), label: 'Doc templates' },
    { src: join(sourceRoot, 'tools'), dest: join(target, 'tools'), label: 'Adapter tools' },
    { src: join(sourceRoot, 'scripts', 'py'), dest: join(target, 'scripts', 'py'), label: 'Audit scripts' },
  ];

  for (const { src, dest, label } of copies) {
    if (!existsSync(src)) {
      console.log(`  [SKIP] ${label} — source not found`);
      continue;
    }
    copyPath(src, dest);
    const n = statSync(dest).isDirectory() ? countFiles(dest) : 1;
    console.log(`  [OK]   ${label} (${n} files)`);
  }

  const runtimeDirs = ['每日调研回写', '全项目总控'];
  if (mode === 'full') {
    runtimeDirs.push('架构决策记录', '业务流程全案', '部署运维手册', '测试验收报告', '发布闭环');
  }
  for (const d of runtimeDirs) {
    const p = join(target, 'docs', d);
    if (!existsSync(p)) {
      mkdirSync(p, { recursive: true });
      console.log(`  [OK]   Created docs/${d}/`);
    }
  }

  const backlogTemplate = join(target, 'docs', '_templates', '全项目总控', 'TASK_BACKLOG_TEMPLATE.md');
  const backlogFile = join(target, 'docs', '全项目总控', 'TASK_BACKLOG.md');
  if (existsSync(backlogTemplate) && !existsSync(backlogFile)) {
    mkdirSync(dirname(backlogFile), { recursive: true });
    copyFileSync(backlogTemplate, backlogFile);
    console.log(`  [OK]   Created docs/全项目总控/TASK_BACKLOG.md`);
  }

  console.log(`\n  Done. AI will read AGENTS.md on next session.\n`);
}

// ── validate ──────────────────────────────────────────
function cmdValidate(targetPath) {
  const target = resolve(targetPath || '.');
  console.log(`\n  Validating: ${target}\n`);

  const checks = [
    { file: join(target, 'AGENTS.md'), label: 'AGENTS.md' },
    { file: join(target, 'rules', 'AGENTS.md'), label: 'rules/AGENTS.md' },
    { file: join(target, 'docs', '_templates', '每日调研回写', 'DAILY_WRITEBACK_TEMPLATE.md'), label: 'Doc templates' },
    { file: join(target, 'docs', '全项目总控', 'TASK_BACKLOG.md'), label: 'Task backlog' },
    { dir: join(target, 'docs', '每日调研回写'), label: 'docs/每日调研回写/' },
    { dir: join(target, 'docs', '全项目总控'), label: 'docs/全项目总控/' },
  ];

  let ok = 0, fail = 0, warn = 0;
  for (const check of checks) {
    if (check.file) {
      if (existsSync(check.file)) {
        console.log(`  [OK]   ${check.label}`);
        ok++;
      } else {
        console.log(`  [MISS] ${check.label} — not found`);
        fail++;
      }
    }
    if (check.dir) {
      if (existsSync(check.dir)) {
        const files = readdirSync(check.dir).filter(f => f.endsWith('.md'));
        if (files.length > 0) {
          console.log(`  [OK]   ${check.label} (${files.length} records)`);
          ok++;
        } else {
          console.log(`  [WARN] ${check.label} — empty, create your first record`);
          warn++;
        }
      } else {
        console.log(`  [MISS] ${check.dir} — not found`);
        fail++;
      }
    }
  }

  const skillsDir = join(target, 'skills');
  if (existsSync(skillsDir)) {
    const n = countFiles(skillsDir);
    console.log(`  [OK]   skills/ (${n} files)`);
    ok++;
  } else {
    console.log(`  [INFO] No skills/ — lite mode or not yet added`);
  }

  console.log(`\n  ${ok} ok, ${warn} warnings, ${fail} missing\n`);
  process.exit(fail > 0 ? 1 : 0);
}

// ── sync ──────────────────────────────────────────────
function cmdSync(targetPath) {
  const target = resolve(targetPath || '.');
  console.error('\n  Sync is not yet implemented.');
  console.error(`  Target: ${target}`);
  console.error('  Use project_onboarding.py preflight for a non-mutating adoption plan; no files were synchronized.\n');
  process.exit(2);
}

// ── unified catalog and fixed command runner ─────────
function loadCatalog() {
  if (!existsSync(CATALOG_PATH)) {
    throw new Error(`Command catalog not found: ${CATALOG_PATH}`);
  }
  const catalog = JSON.parse(readFileSync(CATALOG_PATH, 'utf8'));
  if (!Array.isArray(catalog.commands)) throw new Error('Command catalog must contain a commands array');
  return catalog;
}

function pythonExecutable() {
  if (cachedPython) return cachedPython;
  const candidates = process.env.PYTHON
    ? [process.env.PYTHON]
    : (process.platform === 'win32' ? ['python', 'py', 'python3'] : ['python3', 'python']);
  for (const candidate of candidates) {
    const probe = spawnSync(candidate, ['--version'], { stdio: 'ignore', shell: false });
    if (!probe.error && probe.status === 0) {
      cachedPython = candidate;
      return candidate;
    }
  }
  throw new Error('Python 3 is required but was not found');
}

function displayCommand(entry) {
  if (entry.steps) return entry.steps.join(' -> ');
  const names = { '{python}': 'python', '{node}': 'node', '{git}': 'git', '{repo}': '.' };
  return (entry.command || []).map(value => names[value] || value).join(' ');
}

function resolveArgv(entry) {
  const runtimes = { '{python}': pythonExecutable(), '{node}': process.execPath, '{git}': 'git' };
  if (!Array.isArray(entry.command) || entry.command.length === 0) {
    throw new Error(`${entry.id} is a group or has no fixed argv`);
  }
  return entry.command.map(argument => {
    if (runtimes[argument]) return runtimes[argument];
    if (argument === '{repo}') return PKG_ROOT;
    if (argument.startsWith('{') && argument.endsWith('}')) throw new Error(`Unsupported placeholder: ${argument}`);
    return argument;
  });
}

function execute(entry) {
  const argv = resolveArgv(entry);
  const result = spawnSync(argv[0], argv.slice(1), {
    cwd: PKG_ROOT,
    stdio: 'inherit',
    shell: false,
  });
  if (result.error) {
    console.error(`  ${entry.id}: ${result.error.message}`);
    return 1;
  }
  return typeof result.status === 'number' ? result.status : 1;
}

function runCatalogCommand(actionId) {
  let catalog;
  try {
    catalog = loadCatalog();
  } catch (error) {
    console.error(`  ${error.message}`);
    return 2;
  }
  const resolvedId = catalog.aliases?.[actionId] || actionId;
  const byId = new Map(catalog.commands.map(entry => [entry.id, entry]));
  const entry = byId.get(resolvedId);
  if (!entry) {
    console.error(`  Unknown or unregistered command: ${actionId}`);
    return 2;
  }
  const steps = entry.steps || [entry.id];
  for (const stepId of steps) {
    const step = byId.get(stepId);
    if (!step || !step.command) {
      console.error(`  Invalid fixed command step: ${stepId}`);
      return 2;
    }
    console.log(`\n>>> ${step.id}`);
    const status = execute(step);
    if (status !== 0) {
      console.error(`\n>>> ${step.id} exited with ${status}; remaining steps were not run.`);
      return status;
    }
  }
  return 0;
}

function runPythonScript(script, args) {
  let executable;
  try {
    executable = pythonExecutable();
  } catch (error) {
    console.error(`  ${error.message}`);
    return 1;
  }
  const result = spawnSync(executable, [script, ...args], {
    cwd: PKG_ROOT,
    stdio: 'inherit',
    shell: false,
  });
  if (result.error) {
    console.error(`  ${result.error.message}`);
    return 1;
  }
  return typeof result.status === 'number' ? result.status : 1;
}

function cmdCommands(asJson = false) {
  try {
    const catalog = loadCatalog();
    if (asJson) {
      console.log(JSON.stringify(catalog.commands, null, 2));
      return 0;
    }
    console.log('Curated commands (only these IDs are accepted by run):');
    for (const entry of catalog.commands) {
      console.log(`\n  ${entry.id}  [${entry.group}]`);
      console.log(`    ${entry.description}`);
      console.log(`    ${displayCommand(entry)}`);
    }
    console.log('\nDiscovered-only scripts are listed by catalog, but are not executable until reviewed and registered.');
    return 0;
  } catch (error) {
    console.error(`  ${error.message}`);
    return 2;
  }
}

// ── main ──────────────────────────────────────────────
const args = process.argv.slice(2);
if (args.length === 0 || args[0] === '--help' || args[0] === '-h') usage();

const cmd = args[0];
const rest = args.slice(1);
const modeFlag = rest.includes('--full') ? 'full' : 'lite';
const pathArg = rest.filter(a => !a.startsWith('--'))[0] || '.';
let exitCode = 0;

switch (cmd) {
  case 'init':
  case 'install':
    cmdInit(pathArg, modeFlag);
    break;
  case 'validate':
    cmdValidate(pathArg);
    break;
  case 'sync':
    cmdSync(pathArg);
    break;
  case 'catalog':
    exitCode = runPythonScript('scripts/py/methodology_command_catalog.py', ['--project-root', PKG_ROOT, '--json']);
    break;
  case 'commands':
    exitCode = cmdCommands(rest.includes('--json'));
    break;
  case 'run':
    if (rest.length !== 1) {
      console.error('  run requires exactly one command ID and accepts no extra argv');
      usage(2);
    }
    exitCode = runCatalogCommand(rest[0]);
    break;
  case 'status':
  case 'env':
  case 'discover':
  case 'audit':
  case 'test':
  case 'knowledge':
  case 'generate':
    exitCode = runCatalogCommand(cmd);
    break;
  case 'serve': {
    let port = '8766';
    if (rest.length === 2 && rest[0] === '--port' && /^\d+$/.test(rest[1])) {
      port = rest[1];
    } else if (rest.length !== 0) {
      console.error('  serve accepts only --port <number>');
      usage(2);
    }
    exitCode = runPythonScript('scripts/py/methodology_knowledge_server.py', ['--project-root', PKG_ROOT, '--port', port]);
    break;
  }
  default:
    console.error(`  Unknown command: ${cmd}`);
    usage(2);
}

process.exit(exitCode);
