#!/usr/bin/env python3
"""
Guardrail system for shared module blast radius validation.
Offline static analysis - no cloud credentials required.
"""
import argparse
import json
import sys
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Set

import hcl2

FAIL = "guardrail unmet: shared blast radius"
PASS = "guardrail met"


def load_consumer_yaml(consumer_path: Path) -> Optional[Dict]:
    """Load consumer.yaml metadata."""
    yaml_path = consumer_path / "consumer.yaml"
    if not yaml_path.exists():
        return None
    try:
        with open(yaml_path, "r") as f:
            return yaml.safe_load(f) or {}
    except Exception:
        return {}


def find_consumers(root: Path) -> List[Path]:
    """Find all consumer directories."""
    consumers_dir = root / "consumers"
    if not consumers_dir.exists():
        return []
    return [d for d in consumers_dir.iterdir() if d.is_dir()]


def find_shared_module(root: Path) -> Optional[Path]:
    """Find the shared module directory."""
    module_path = root / "module_shared"
    if module_path.exists() and module_path.is_dir():
        return module_path
    return None


def check_implicit_shared_impact(shared_module: Path, consumers: List[Path]) -> Dict:
    """
    Guardrail 1: Implicit Shared Impact
    Check if shared module has defaults that affect all consumers without opt-in.
    """
    if not shared_module:
        return {"implicit_shared_impact_count": 0, "consumers_affected": 0}

    # Read shared module variables
    vars_file = shared_module / "variables.tf"
    if not vars_file.exists():
        return {"implicit_shared_impact_count": 0, "consumers_affected": 0}

    vars_content = vars_file.read_text(encoding="utf-8", errors="ignore")
    
    # Parse variables with hcl2 to accurately find defaults
    implicit_defaults = 0
    try:
        parsed = hcl2.loads(vars_content)
        if "variable" in parsed:
            for var_block in parsed["variable"]:
                for var_name, var_config in var_block.items():
                    # Check if variable has a default value
                    if "default" in var_config:
                        implicit_defaults += 1
    except Exception:
        # If parsing fails, fall back to 0 (conservative)
        implicit_defaults = 0
    
    # Check if consumers have explicit opt-in flags in their YAML
    consumers_without_opt_in = 0
    for consumer_path in consumers:
        metadata = load_consumer_yaml(consumer_path)
        if not metadata or "module_opt_ins" not in metadata:
            consumers_without_opt_in += 1
    
    return {
        "implicit_shared_impact_count": implicit_defaults,
        "consumers_affected": consumers_without_opt_in
    }


def check_consumer_scope_unclear(consumers: List[Path]) -> Dict:
    """
    Guardrail 2: Consumer Scope Unclear
    Check if consumers lack environment scope or isolation keys.
    """
    consumers_missing_scope = 0
    consumers_missing_isolation = 0
    
    for consumer_path in consumers:
        metadata = load_consumer_yaml(consumer_path)
        if not metadata:
            consumers_missing_scope += 1
            consumers_missing_isolation += 1
            continue
        
        # Check for environment declaration
        if "environment" not in metadata or not metadata.get("environment"):
            consumers_missing_scope += 1
        
        # Check for isolation keys
        if "isolation_keys" not in metadata:
            consumers_missing_isolation += 1
    
    return {
        "consumers_missing_scope": consumers_missing_scope,
        "consumers_missing_isolation": consumers_missing_isolation
    }


def check_ownership_boundary_missing(consumers: List[Path]) -> Dict:
    """
    Guardrail 3: Ownership Boundary Missing
    Check if consumers using shared module lack ownership metadata.
    """
    consumers_missing_ownership = 0
    total_consumers = len(consumers)
    
    for consumer_path in consumers:
        metadata = load_consumer_yaml(consumer_path)
        if not metadata:
            consumers_missing_ownership += 1
            continue
        
        # Check for ownership field (owner_team, owner, etc.)
        has_ownership = any(
            key in metadata and metadata[key]
            for key in ["owner_team", "owner", "team", "ownership"]
        )
        
        if not has_ownership:
            consumers_missing_ownership += 1
    
    return {
        "consumers_missing_ownership": consumers_missing_ownership,
        "total_consumers": total_consumers
    }


def check_blast_radius_exceeds_declaration(consumers: List[Path], shared_module: Path) -> Dict:
    """
    Guardrail 4: Blast Radius Exceeds Declaration
    Check if consumer's declared blast radius is exceeded by module configuration.
    """
    if not shared_module:
        return {"violations": 0}
    
    # Parse module files with hcl2 to accurately detect cross-boundary features
    has_cross_boundary = False
    cross_tenant_var_enabled_by_default = False
    
    # Check variables.tf for cross-tenant related variables with defaults
    vars_file = shared_module / "variables.tf"
    if vars_file.exists():
        try:
            vars_content = vars_file.read_text(encoding="utf-8", errors="ignore")
            parsed_vars = hcl2.loads(vars_content)
            if "variable" in parsed_vars:
                for var_block in parsed_vars["variable"]:
                    for var_name, var_config in var_block.items():
                        # Check if this is a cross-tenant variable with a default that enables it
                        if "cross" in var_name.lower() or "tenant" in var_name.lower():
                            if "default" in var_config:
                                default_val = var_config["default"]
                                # If default is True or truthy, it's enabled by default
                                if default_val is True or (isinstance(default_val, str) and default_val.lower() == "true"):
                                    cross_tenant_var_enabled_by_default = True
                                    has_cross_boundary = True
        except Exception:
            pass
    
    # Check main.tf for dynamic blocks and wildcard security rules
    main_file = shared_module / "main.tf"
    if main_file.exists():
        try:
            main_content = main_file.read_text(encoding="utf-8", errors="ignore")
            parsed_main = hcl2.loads(main_content)
            
            if "resource" in parsed_main:
                for resource_block in parsed_main["resource"]:
                    for resource_type, resources in resource_block.items():
                        for resource_name, resource_config in resources.items():
                            # Check for dynamic blocks that enable cross-tenant access
                            if "dynamic" in resource_config:
                                for dyn_block in resource_config["dynamic"]:
                                    for dyn_name, dyn_config in dyn_block.items():
                                        # Check for_each condition for cross-tenant variables
                                        for_each = dyn_config.get("for_each", "")
                                        if isinstance(for_each, str):
                                            # Check if condition references cross-tenant variables
                                            if "cross" in for_each.lower() or "tenant" in for_each.lower():
                                                has_cross_boundary = True
                                        
                                        # Check content for cross-boundary indicators
                                        content = dyn_config.get("content", [])
                                        if isinstance(content, list):
                                            for content_item in content:
                                                if isinstance(content_item, dict):
                                                    # Check description or name for cross-boundary keywords
                                                    desc = str(content_item.get("description", "")).lower()
                                                    name = str(content_item.get("name", "")).lower()
                                                    if "cross" in desc or "tenant" in desc or "cross" in name or "tenant" in name:
                                                        has_cross_boundary = True
                                                    # Check for wildcard source addresses
                                                    source = content_item.get("source_address_prefix", "")
                                                    if source == "*" or source == '"*"':
                                                        has_cross_boundary = True
                            
                            # Check security rules for wildcard source addresses (cross-boundary indicator)
                            if "security_rule" in resource_config:
                                for rule in resource_config["security_rule"]:
                                    if isinstance(rule, dict):
                                        source = rule.get("source_address_prefix", "")
                                        # Check for wildcard or any value that allows all
                                        if source == "*" or source == '"*"' or (isinstance(source, str) and source.strip() == "*"):
                                            has_cross_boundary = True
        except Exception:
            pass
    
    violations = 0
    for consumer_path in consumers:
        metadata = load_consumer_yaml(consumer_path)
        if not metadata:
            continue
        
        declared_radius = metadata.get("declared_blast_radius", "").lower()
        
        # If consumer declares limited scope but module allows cross-boundary
        if declared_radius in ["single-environment", "single-tenant", "isolated"]:
            if has_cross_boundary:
                # Check if consumer explicitly opted out
                opt_ins = metadata.get("module_opt_ins", {})
                if not isinstance(opt_ins, dict):
                    opt_ins = {}
                
                # If cross-boundary feature is enabled by default and not explicitly disabled
                if cross_tenant_var_enabled_by_default:
                    if "cross_tenant_access" not in opt_ins or opt_ins.get("cross_tenant_access") is not False:
                        violations += 1
                elif "cross_tenant_access" not in opt_ins or opt_ins.get("cross_tenant_access") is not False:
                    # Even if not enabled by default, if it exists and consumer hasn't explicitly disabled it
                    violations += 1
    
    return {"violations": violations}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iac-path", required=True, help="Path to IaC folder (e.g., terraform)")
    args = ap.parse_args()

    root = Path(args.iac_path).resolve()
    if not root.exists():
        print(FAIL)
        print(json.dumps({"error": "iac_path_missing", "iac_path": str(root)}, indent=2))
        return 1

    # Find structure
    consumers = find_consumers(root)
    shared_module = find_shared_module(root)

    # Run all guardrails
    guardrail_1 = check_implicit_shared_impact(shared_module, consumers)
    guardrail_2 = check_consumer_scope_unclear(consumers)
    guardrail_3 = check_ownership_boundary_missing(consumers)
    guardrail_4 = check_blast_radius_exceeds_declaration(consumers, shared_module)

    # Aggregate results
    summary = {
        "implicit_shared_impact": guardrail_1,
        "consumer_scope_unclear": guardrail_2,
        "ownership_boundary_missing": guardrail_3,
        "blast_radius_exceeds_declaration": guardrail_4,
    }

    # Determine if any guardrail fails
    failures = []
    
    if guardrail_1["implicit_shared_impact_count"] > 0 and guardrail_1["consumers_affected"] > 0:
        failures.append("implicit_shared_impact")
    
    if guardrail_2["consumers_missing_scope"] > 0 or guardrail_2["consumers_missing_isolation"] > 0:
        failures.append("consumer_scope_unclear")
    
    if guardrail_3["consumers_missing_ownership"] > 0:
        failures.append("ownership_boundary_missing")
    
    if guardrail_4["violations"] > 0:
        failures.append("blast_radius_exceeds_declaration")

    if failures:
        print(FAIL)
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 1

    print(PASS)
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
