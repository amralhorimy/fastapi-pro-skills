# Mechanical architecture checks

## Choose checks that fit the project
First map the current source layout and architecture. **Profile A** applies when the project already uses, or the user has agreed to adopt, domain/application/adapters (hexagonal) boundaries. Use its configured architecture tests/import-linter contracts where installed and maintained; adapt module paths to this repository. **Profile B** covers a route/service/repository structure or another coherent existing layout: assess its own intended dependency rules rather than imposing Profile A. For a mixed or legacy codebase, report the observed shape and scope checks to the relevant portions.

Do not copy, install, or enforce an architecture tool merely because an example mentions it. Locate the project's configured tools and commands first. If a suitable checker is absent, report that limitation and use a proportionate review; adding an enforcement tool is a separate, agreed change.

## Grep/AST scans: candidate discovery only
The following scans can surface places to inspect. A match **is not by itself a finding or proof of a defect**: aliases, comments, generated code, test fixtures, local conventions, indirection, and project-specific boundaries can cause false positives or hide relevant behavior. Inspect the surrounding implementation, imports/callers, configuration, runtime behavior, and intended architecture. Adapt `src app`, filename globs, and syntax to the actual project; empty results do not prove absence of a problem.

For a project not yet migrated, candidate scans may include:

```bash
# Candidate route modules referring to infrastructure drivers
# Adapt source roots and route names to the project.
grep -rnE "(pymongo|motor|redis|minio|boto3|firebase_admin)" --include='route*.py' --include='routes*.py' src app 2>/dev/null

# Candidate framework imports in business-oriented modules
# Whether this is undesirable depends on the project's chosen boundaries.
grep -rnE "^(from|import) (fastapi|starlette|pydantic)" --include='service*.py' --include='domain*.py' src app 2>/dev/null

# Candidate HTTPException references outside obvious HTTP files; inspect call sites and paths.
grep -rn "HTTPException" --include='*.py' src app 2>/dev/null | grep -vE 'route|handler|auth'

# Candidate swallowed-error or debug-print patterns; inspect whether intentional and what is logged.
grep -rnE "except( Exception)?:[[:space:]]*(pass)?[[:space:]]*$" --include='*.py' src app 2>/dev/null
grep -rn "print(" --include='*.py' src app 2>/dev/null

# Candidate import-time client construction; inspect scope, lifecycle, and matching syntax.
grep -rnE "^[a-z_]+[[:space:]]*=[[:space:]]*(AsyncIOMotorClient|MongoClient|AsyncMongoClient|Redis\(|redis\.)" --include='*.py' src app 2>/dev/null

# Candidate code paths that may log sensitive values. Never print or copy secret values into reports.
grep -rniE "(token|password|secret).*(log|print)" --include='*.py' src app 2>/dev/null

# Candidate role handling. Determine whether the value is trusted, authorized, or only displayed.
grep -rniE "role" --include='schemas*.py' --include='routes*.py' src app 2>/dev/null

# Candidate read-then-write patterns; inspect full control flow, indexes, and concurrency guarantees.
grep -rnE "find_one\(.*\)[[:space:]]*$" -A3 --include='*.py' src app 2>/dev/null | grep -E 'insert_one'

# Candidate naive datetime construction; inspect timezone, library, and serialization behavior.
grep -rnE "datetime\.(now|utcnow)\(\)" --include='*.py' src app 2>/dev/null
```

AST results have the same evidentiary limit: inspect actual nodes, enclosing functions/classes, data flow, imports, and runtime paths. A policy test can enforce an agreed, precisely scoped project rule, but passing/failing a generic template is not a substitute for understanding context.

## Keep agreed rules alive
For Profile A only, if import-linter contracts and architecture tests are part of the adopted project design, update the applicable configured contract lists when adding modules and keep their coverage tests synchronized. Add policy tests for specific, agreed invariants (for example, a named feed version must not call a legacy view) where they prevent meaningful regressions. Do not impose these lists or tests on a Profile B project unless the team explicitly chooses to adopt them.
