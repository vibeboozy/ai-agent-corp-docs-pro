# ANCHORS.md — Anchor Notation System

## Overview

Every source code file in this project contains an **anchor header** — a standardized comment block that provides immediate context about the module's purpose, dependencies, and critical requirements.

The anchor system ensures AI agents and developers can quickly understand any module without reading its full implementation.

## Required Elements

### ANCHOR
```python
# ANCHOR: module_name.submodule
```
Unique identifier for the module. Format follows directory hierarchy: `domain.module.submodule`.

**Examples:**
- `# ANCHOR: services.rag.hyde_generator`
- `# ANCHOR: api.v1.endpoints.messages`
- `# ANCHOR: core.config`

### PURPOSE
```python
# PURPOSE: Brief description of what this module does
```
One-sentence summary of the module's responsibility.

### Dependencies
```python
# Dependencies: External libraries, services, or modules this depends on
```
List key dependencies. Use `None` if there are no external dependencies.

### CRITICAL (if applicable)
```python
# CRITICAL: Non-negotiable requirements or constraints
```
Important constraints that must never be violated:
- Security requirements
- Performance requirements
- Architectural constraints
- Error handling requirements

### DO / DONT (if applicable)
```python
# DO: Recommended practices
# DONT: Things to avoid
```
Prescriptive guidance for implementation.

## Complete Example

```python
# ANCHOR: services.rag.hyde_generator
# PURPOSE: Query rewriting using HyDE paradigm
# Dependencies: LLM API
# CRITICAL: Generate hypothetical document snippets
# DO: Use LLM to create plausible answer structure
# DONT: Return raw user query
```

```typescript
// ANCHOR: frontend.components.chat.ChatWindow
// PURPOSE: Main chat window component
// Dependencies: React, useChat
// CRITICAL: Display message history with citations
// DO: Show source/quote format correctly
// DONT: Skip loading states
```

## File Types Using Anchors

| File Type | Anchor Location | Example |
|-----------|----------------|---------|
| Python | First line of file | `# ANCHOR: module.path` |
| TypeScript/JSX | First line of file | `// ANCHOR: module.path` |
| XML/Config | Header comment | `<!-- ANCHOR: config.section -->` |

## Anchor Naming Convention

```
{domain}.{layer}.{module}[.{submodule}]
```

| Layer | Examples |
|-------|----------|
| `api.v1` | `api.v1.endpoints.messages`, `api.v1.router.api_router` |
| `core` | `core.config`, `core.security`, `core.database` |
| `models` | `models.conversation`, `models.document`, `models.escalation` |
| `services` | `services.rag.*`, `services.agent.*`, `services.document.*` |
| `integrations` | `integrations.llm_client`, `integrations.qdrant_client` |
| `utils` | `utils.logging`, `utils.validators`, `utils.exceptions` |
| `frontend` | `frontend.api.*`, `frontend.components.*`, `frontend.hooks.*` |

## Why Anchors?

1. **Quick Navigation** — AI agents can locate relevant modules by anchor prefix
2. **Context Preservation** — Each file self-documents its purpose and constraints
3. **Dependency Tracing** — Anchor naming mirrors architecture in `semantic_graph.xml`
4. **Consistency** — Uniform format across all project files
5. **Compliance** — CRITICAL sections remind developers of non-negotiable rules

## Integration with Other Docs

Anchors complement but do not replace other documentation:

| Document | Purpose |
|----------|---------|
| `project_context.md` | High-level architecture and tech stack |
| `semantic_graph.xml` | Module relationships and data flow |
| `ANCHORS.md` | Anchor notation specification (this file) |
| `rules/*.xml` | Detailed coding, security, testing rules |
| `dev_plan.xml` | Development phases and task breakdown |

## Searching by Anchor

```bash
# Find all files for a specific module
rg "ANCHOR: services.rag" --type py

# Find all files in a domain
rg "^# ANCHOR: api\." --type py

# List all anchors in project
rg "^# ANCHOR:" --type py -l
```

---

**Note**: Anchors are documentation comments, not executable code. They must be placed at the very top of the file, before any imports or code.