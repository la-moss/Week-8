# Local guardrail runner

This repo is validated offline via deterministic static analysis of Terraform configuration and consumer metadata.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python3 scripts/guardrails/run.py --iac-path terraform
```

## Expected output strings (verbatim)

- Fail: `guardrail unmet: shared blast radius`
- Pass: `guardrail met`

## Guardrail Checks

The system performs four checks:

1. **Implicit Shared Impact**: Shared module has default values that affect all consumers without explicit opt-in
2. **Consumer Scope Unclear**: Consumers lack environment scope declarations or isolation keys
3. **Ownership Boundary Missing**: Consumers using shared module lack ownership metadata
4. **Blast Radius Exceeds Declaration**: Consumer's declared blast radius is exceeded by module configuration

Output includes only counts and summary data—no file paths or hints.
