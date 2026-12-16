"""Load configuration and fail closed when zero-cost safety rules are violated."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Any
import yaml

# Paths are relative to config/. The provider and schedule files live in config/config/.
CONFIG_FILES = {"settings":"settings.yaml","providers":"config/providers.yaml","schedule":"config/schedule.yaml"}
ALLOWED_COST_MODES={"zero_cost","free_access","free_quota"}

class ConfigurationError(Exception):
    """Invalid or unsafe project configuration."""

class UniqueKeySafeLoader(yaml.SafeLoader):
    """Safe YAML loader that rejects duplicate mapping keys."""

def _construct_unique_mapping(loader,node,deep=False):
    mapping={}
    for key_node,value_node in node.value:
        key=loader.construct_object(key_node,deep=deep)
        if key in mapping: raise ConfigurationError(f"Duplicate YAML key detected: {key!r}")
        mapping[key]=loader.construct_object(value_node,deep=deep)
    return mapping
UniqueKeySafeLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,_construct_unique_mapping)

@dataclass(frozen=True)
class AppConfig:
    project_root: Path
    settings: dict[str,Any]
    providers: dict[str,Any]
    schedule: dict[str,Any]

def _section(data,key,parent="root"):
    value=data.get(key)
    if not isinstance(value,dict): raise ConfigurationError(f"Required mapping missing: {parent}.{key}")
    return value

def _read_yaml(path):
    if not path.is_file(): raise ConfigurationError(f"Required configuration file not found: {path}")
    try:
        with path.open(encoding="utf-8") as handle: value=yaml.load(handle,Loader=UniqueKeySafeLoader)
    except yaml.YAMLError as exc: raise ConfigurationError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(value,dict): raise ConfigurationError(f"{path} must contain a YAML mapping")
    return value

def _zero(value,name):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or value!=0:
        raise ConfigurationError(f"{name} must be exactly zero")

def _false(value,name):
    if value is not False: raise ConfigurationError(f"{name} must be false")

def _validate(settings,providers,schedule):
    system=_section(settings,"system")
    _zero(system.get("monthly_budget_usd"),"system.monthly_budget_usd")
    _false(system.get("allow_paid_services"),"system.allow_paid_services")
    security=_section(settings,"security")
    if security.get("credentials_from_environment") is not True or security.get("never_store_secrets_in_source") is not True:
        raise ConfigurationError("Secrets must come from environment variables and never be stored in source.")
    upload=_section(_section(settings,"youtube"),"upload","youtube")
    if upload.get("privacy_status") not in {"private","unlisted","public"}: raise ConfigurationError("Invalid YouTube privacy status")
    policy=_section(providers,"policy")
    if policy.get("free_only") is not True: raise ConfigurationError("Free-only mode must remain enabled")
    _zero(policy.get("maximum_monthly_cost_usd"),"providers.policy.maximum_monthly_cost_usd")
    for key in ("allow_paid_services","allow_automatic_billing","allow_quota_bypass","allow_account_rotation_to_evade_limits"):
        _false(policy.get(key),f"providers.policy.{key}")
    if policy.get("on_quota_exceeded")!="wait" or policy.get("on_all_providers_unavailable")!="pause_and_queue":
        raise ConfigurationError("Quota/provider failure must pause and wait")
    def inspect(node,where="providers"):
        if isinstance(node,dict):
            for key,value in node.items():
                if key=="providers":
                    if not isinstance(value,list): raise ConfigurationError(f"{where}.providers must be a list")
                    for i,item in enumerate(value):
                        if not isinstance(item,dict): raise ConfigurationError(f"Invalid provider entry: {where}[{i}]")
                        if item.get("enabled") and item.get("cost_mode") not in ALLOWED_COST_MODES:
                            raise ConfigurationError(f"Unverified cost mode at {where}[{i}]")
                else: inspect(value,f"{where}.{key}")
        elif isinstance(node,list):
            for i,item in enumerate(node): inspect(item,f"{where}[{i}]")
    inspect(providers)
    safety=_section(schedule,"safety")
    _zero(safety.get("maximum_spending_usd"),"schedule.safety.maximum_spending_usd")
    for key in ("automatic_billing","paid_services","bypass_rate_limits","publish_incomplete_video"):
        _false(safety.get(key),f"schedule.safety.{key}")
    if _section(schedule,"queue").get("persistent") is not True: raise ConfigurationError("Persistent queue must be enabled")

def load_config(project_root=None):
    root=Path(project_root).expanduser().resolve() if project_root else Path(__file__).resolve().parents[2]
    base=root/"config"
    loaded={name:_read_yaml(base/relative) for name,relative in CONFIG_FILES.items()}
    _validate(loaded["settings"],loaded["providers"],loaded["schedule"])
    return AppConfig(root,loaded["settings"],loaded["providers"],loaded["schedule"])

def get_project_root():
    return Path(__file__).resolve().parents[2]
