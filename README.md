# Shared Module Blast Radius – Design Failure

**Severity:** SEV-2  
**Service area:** Platform Infrastructure  
**Scope:** Shared Terraform modules across multiple environments

## Current State

No runtime outages. CI/CD pipelines are blocked. Multiple guardrails are failing.

A shared Terraform module applies default behaviors to all consumers without explicit opt-in, creating unbounded blast radius across environments.

Platform engineers are now being asked whether this is a *safe exception* or a *safe rollback*.

Both options reduce pain immediately.  
Both options create audit, drift, or coordination cost later.

The platform provides no encoded guidance — only blocked pipelines and failing guardrails.

## The Problem

This is a design failure, not a bug.

The module has become a hidden control plane: every default value and implicit behavior creates shared impact beyond any single consumer’s control.

**Core question:**  
How do we make shared impact explicit and bounded, rather than implicit and unbounded?

## Constraints

- Evidence-driven investigation (attach guardrail outputs)
- Production-impacting changes must document blast radius and ownership
- Offline validation only (`terraform init -backend=false`)
- Static analysis guardrails only (no cloud credentials)

## Guardrails

Multiple guardrails fail on first run, indicating unbounded shared impact and missing ownership signals.

**Fail:** `guardrail unmet: shared blast radius`  
**Pass:** `guardrail met`

See `scripts/guardrails/README.md` for runner details.

## Acceptance Criteria

- All guardrails pass
- Shared blast radius is explicitly encoded in module and consumer contracts
- Consumers must explicitly declare intent for shared behaviors
- Ownership, scope, and blast radius declarations are explicit and enforced

## What NOT to Do

- Pin module versions
- Add approval gates
- Treat this as a Terraform refactor only
- Rely on runtime validation

## Repository Structure

```
terraform/
  module_shared/          # Shared module with implicit defaults
  consumers/
    dev/                  
    prod/
    staging/
scripts/guardrails/       # run.py + README.md
```

## Workflow

1. **Validate:** `cd terraform/consumers/dev && terraform init -backend=false && terraform validate`

2. **Run guardrails:** 
   ```bash
   python3 -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   python3 scripts/guardrails/run.py --iac-path terraform
   ```
   
3. **Fix:** Make shared impact explicit—remove defaults, require opt-ins, add metadata

---

Follow on LinkedIn: https://www.linkedin.com/in/lam-ai
