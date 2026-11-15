# Command Entry Points and Diagnosis Map

## 1. Primary documents to read first

- `{PROJECT_ROOT}/AGENTS.md`
- The project's own rules file, if it defines one (for example, adapter rules under `.trae/rules/`, `.cursor/rules/`, or a project-level rules/project_rules.md)
- Current task pack or execution record under the project's own docs category folders

## 2. Approved entrypoint priority

Discover the project's approved command entrypoints from its tool registry and registered
scripts before running an ad-hoc shell command:

1. The project's unified command entrypoint (registered in the tool registry)
2. Existing project scripts grouped by purpose (discovered via tool discovery)
3. Helper scripts registered for the relevant tool/domain
4. A custom shell command only when the above do not cover the need

Do not assume a fixed batch/script name; resolve the entrypoint from the target project's
registry or established conventions.

## 3. Scenario-to-entrypoint matrix

| Scenario | First entrypoint | First checks | Evidence |
| --- | --- | --- | --- |
| Data-store connectivity | The project's registered data-store check entrypoint | data-store host / account / process | command result |
| Read-only data check | Registered data-store inspection entrypoint | schema / table / field existence | command output |
| Data write execution | The exact change script under the project's database folder plus the matching data-store entrypoint | target schema, backup need, script path | script + execution output |
| Backend compile/package | Registered backend build entrypoint | module target, package path, build manifest, dependency state | compile/package output |
| Frontend dev/build | Registered frontend entrypoint | app path, port, runtime state, dependency state | dev/build output |
| Runtime diagnosis | Existing script plus matching log path | log file existence, first real error | log excerpt summary |

## 4. Common direct scripts

List the project's direct scripts from its tool registry and scripts tree; do not hard-code
names. If no approved entrypoint exists for a scenario, record the gap rather than inventing
a script.

## 5. Common helper scripts

Registered per tool/domain in the project's tool registry; resolve by purpose, not by a fixed
file name.

## 6. Common log locations

- The project's registered script/log directory
- Module-local build or runtime log directories when explicitly configured

## 7. First-check matrix

| Check type | Typical actions |
| --- | --- |
| Data | inspect tables/collections, describe structure, row count, schema confirmation |
| Code | file-path existence check, text search, config read, module path confirmation |
| Runtime | port, process, PID, log file existence |
| Task boundary | current task pack, delayed restart rule, hot-file conflict |

## 8. Diagnosis categories

| Category | Typical symptom | Required next step |
| --- | --- | --- |
| Environment issue | command not found, port occupied, missing runtime | fix path / port, process, missing runtime |
| Script issue | approved script path wrong or parameter mismatch | correct script usage or script asset |
| Dependency issue | package missing, toolchain not ready | restore dependency or environment |
| Compile issue | compiler error, unresolved symbol | inspect first compile error and target files |
| Runtime issue | service starts then fails, internal error | inspect runtime log and failing stack |
| Data / config issue | wrong schema, missing config, bad sample | verify data/config and patch source |

## 9. Git path reminder

If `git` is not recognized in the current shell, check:

- `where.exe git` on Windows / `which git` on POSIX
- Registered tool paths in `tools/tool-registry.json`
- Package-manager install records

Do not conclude "Git not installed" before checking path resolution and the local tool registry.
