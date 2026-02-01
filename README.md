# INC: Shared Module Blast Radius - Design Failure

**Severity:** SEV-2  
**Service area:** Platform Infrastructure  
**Scope:** Shared Terraform modules across multiple environments

## Current State

No runtime outages. CI/CD pipelines blocked. Guardrails failing.

A shared Terraform module applies default behaviors to all consumers without explicit opt-in, creating unbounded blast radius across environments.

## The Problem

This is a design failure, not a bug. The module has become a hidden control plane: every default value and implicit behavior creates shared impact beyond any single consumer's control.

**Core question:** How do we make shared impact explicit and bounded, not implicit and unbounded?

## Constraints

- Evidence-driven investigation (attach guardrail outputs)
- Production-impacting changes: document blast radius and ownership
- Offline validation only (`terraform init -backend=false`)
- Static analysis guardrails (no cloud credentials)

## Guardrails

**Fail:** `guardrail unmet: shared blast radius`  
**Pass:** `guardrail met`

See `scripts/guardrails/README.md` for runner details.

## Acceptance Criteria

- All guardrails pass
- Shared blast radius explicitly encoded in module design
- Consumers must explicitly opt-in to shared behaviors
- Ownership, scope, and blast radius declarations are explicit and match module capabilities

## What NOT to Do

- Pin module versions
- Add approval gates
- Treat as Terraform refactor only
- Rely on runtime validation

## Repository Structure

```
terraform/
  module_shared/          # Shared module with implicit defaults
  consumers/
    dev/                  # consumer.yaml + main.tf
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
