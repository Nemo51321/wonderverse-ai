
"""
WONDERVERSE AI
Central Configuration Manager

Loads and validates the project's YAML configuration files.
Fails closed when mandatory zero-cost policies are violated.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


# ------------------------------------------------------------
# CONSTANTS
# ------------------------------------------------------------

CONFIG_FILES = {
    "settings": "settings.yaml",
    "providers": "providers.yaml",
    "schedule": "schedule.yaml",
}

ALLOWED_COST_MODES = {
    "zero_cost",
    "free_access",
    "free_quota",
}

# ------------------------------------------------------------
# EXCEPTIONS
# ------------------------------------------------------------


class ConfigurationError(Exception):
    """Raised when project configuration is missing or invalid."""


# ------------------------------------------------------------
# YAML LOADER
# Reject duplicate keys instead of silently overriding them.
# ------------------------------------------------------------


class UniqueKeySafeLoader(yaml.SafeLoader):
    """Safe YAML loader that rejects duplicate mapping keys."""


def _construct_unique_mapping(
    loader: UniqueKeySafeLoader,
    node: yaml.MappingNode,
    deep: bool = False,
) -> dict[str, Any]:
    """Construct a mapping and reject duplicate keys."""

    mapping: dict[str, Any] = {}

    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)

        try:
            if key in mapping:
                raise ConfigurationError(
                    f"Duplicate YAML key detected: {key!r}"
                )
            mapping[key] = loader.construct_object(
                value_node,
                deep=deep,
            )
        except TypeError as exc:
            raise ConfigurationError(
                "YAML mapping keys must be hashable."
            ) from exc

    return mapping


UniqueKeySafeLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_unique_mapping,
)


# ------------------------------------------------------------
# CONFIGURATION CONTAINER
# ------------------------------------------------------------


@dataclass(frozen=True)
class AppConfig:
    """Container for all validated application settings."""

    project_root: Path
    settings: dict[str, Any]
    providers: dict[str, Any]
    schedule: dict[str, Any]


# ------------------------------------------------------------
# BASIC VALIDATION HELPERS
# ------------------------------------------------------------


def _require_mapping(
    value: Any,
    name: str,
) -> dict[str, Any]:
    """Ensure a configuration section is a dictionary."""

    if not isinstance(value, dict):
        raise ConfigurationError(
            f"Configuration section '{name}' must be a mapping."
        )

    return value


def _require_section(
    data: dict[str, Any],
    key: str,
    parent: str = "root",
) -> dict[str, Any]:
    """Retrieve a mandatory configuration section."""

    if key not in data:
        raise ConfigurationError(
            f"Missing required section '{parent}.{key}'."
        )

    return _require_mapping(
        data[key],
        f"{parent}.{key}",
    )


def _require_zero(
    value: Any,
    name: str,
) -> None:
    """Reject every nonzero or invalid spending limit."""

    if isinstance(value, bool):
        raise ConfigurationError(
            f"'{name}' must be numeric zero."
        )

    if not isinstance(value, (int, float)) or value != 0:
        raise ConfigurationError(
            f"'{name}' must be exactly zero."
        )


def _require_false(
    value: Any,
    name: str,
) -> None:
    """Reject enabled paid-service permissions."""

    if value is not False:
        raise ConfigurationError(
            f"'{name}' must be explicitly set to false."
        )


# ------------------------------------------------------------
# YAML FILE READING
# ------------------------------------------------------------


def _load_yaml_file(path: Path) -> dict[str, Any]:
    """Safely read one YAML configuration file."""

    if not path.is_file():
        raise ConfigurationError(
            f"Required configuration file not found: {path}"
        )

    try:
        with path.open("r", encoding="utf-8") as file:
            data = yaml.load(
                file,
                Loader=UniqueKeySafeLoader,
            )

    except yaml.YAMLError as exc:
        raise ConfigurationError(
            f"Invalid YAML syntax in '{path.name}': {exc}"
        ) from exc

    except OSError as exc:
        raise ConfigurationError(
            f"Unable to read '{path}': {exc}"
        ) from exc

    if not isinstance(data, dict):
        raise ConfigurationError(
            f"'{path.name}' must contain a YAML mapping."
        )

    return data


# ------------------------------------------------------------
# ZERO-COST POLICY VALIDATION
# ------------------------------------------------------------


def _validate_settings(
    settings: dict[str, Any],
) -> None:
    """Validate mandatory project-wide safety settings."""

    system = _require_section(settings, "system")

    _require_zero(
        system.get("monthly_budget_usd"),
        "settings.system.monthly_budget_usd",
    )

    _require_false(
        system.get("allow_paid_services"),
        "settings.system.allow_paid_services",
    )

    security = _require_section(settings, "security")

    if security.get("credentials_from_environment") is not True:
        raise ConfigurationError(
            "Credentials must be loaded from environment secrets."
        )

    if security.get("never_store_secrets_in_source") is not True:
        raise ConfigurationError(
            "Storing secrets in source code is forbidden."
        )

    youtube = _require_section(settings, "youtube")
    upload = _require_section(youtube, "upload")

    if upload.get("privacy_status") not in {
        "private",
        "unlisted",
        "public",
    }:
        raise ConfigurationError(
            "Invalid YouTube upload privacy status."
        )


def _validate_providers(
    providers: dict[str, Any],
) -> None:
    """Validate provider cost policies and fallback restrictions."""

    policy = _require_section(providers, "policy")

    if policy.get("free_only") is not True:
        raise ConfigurationError(
            "Free-only mode must be enabled."
        )

    _require_zero(
        policy.get("maximum_monthly_cost_usd"),
        "providers.policy.maximum_monthly_cost_usd",
    )

    _require_false(
        policy.get("allow_paid_services"),
        "providers.policy.allow_paid_services",
    )

    _require_false(
        policy.get("allow_automatic_billing"),
        "providers.policy.allow_automatic_billing",
    )

    _require_false(
        policy.get("allow_quota_bypass"),
        "providers.policy.allow_quota_bypass",
    )

    _require_false(
        policy.get("allow_account_rotation_to_evade_limits"),
        "providers.policy.allow_account_rotation_to_evade_limits",
    )

    if policy.get("on_quota_exceeded") != "wait":
        raise ConfigurationError(
            "Quota exhaustion must result in waiting."
        )

    if policy.get("on_all_providers_unavailable") != "pause_and_queue":
        raise ConfigurationError(
            "Unavailable providers must pause and queue jobs."
        )

    # Validate all provider lists throughout the registry.
    def inspect(node: Any, location: str = "providers") -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "providers":
                    if not isinstance(value, list):
                        raise ConfigurationError(
                            f"'{location}.providers' must be a list."
                        )

                    for index, provider in enumerate(value):
                        provider_location = (
                            f"{location}.providers[{index}]"
                        )

                        if not isinstance(provider, dict):
                            raise ConfigurationError(
                                f"Invalid provider entry: {provider_location}"
                            )

                        if provider.get("enabled") is True:
                            cost_mode = provider.get("cost_mode")

                            if cost_mode not in ALLOWED_COST_MODES:
                                raise ConfigurationError(
                                    f"Unverified cost mode for "
                                    f"{provider_location}: {cost_mode!r}"
                                )

                else:
                    inspect(value, f"{location}.{key}")

        elif isinstance(node, list):
            for index, item in enumerate(node):
                inspect(item, f"{location}[{index}]")

    inspect(providers)


def _validate_schedule(
    schedule: dict[str, Any],
) -> None:
    """Validate scheduling and spending restrictions."""

    safety = _require_section(schedule, "safety")

    _require_zero(
        safety.get("maximum_spending_usd"),
        "schedule.safety.maximum_spending_usd",
    )

    if safety.get("automatic_billing") is not False:
        raise ConfigurationError(
            "Automatic billing must remain disabled."
        )

    if safety.get("paid_services") is not False:
        raise ConfigurationError(
            "Paid services are forbidden."
        )

    if safety.get("bypass_rate_limits") is not False:
        raise ConfigurationError(
            "Rate-limit bypass is forbidden."
        )

    if safety.get("publish_incomplete_video") is not False:
        raise ConfigurationError(
            "Incomplete video publication is forbidden."
        )

    queue = _require_section(schedule, "queue")

    if queue.get("persistent") is not True:
        raise ConfigurationError(
            "Persistent job queue must be enabled."
        )


# ------------------------------------------------------------
# MAIN CONFIGURATION LOADER
# ------------------------------------------------------------


def load_config(
    project_root: str | Path | None = None,
) -> AppConfig:
    """
    Load and validate all mandatory project configuration files.

    Args:
        project_root:
            Optional path to the repository root.
            If omitted, the root is resolved from this module.

    Returns:
        An immutable AppConfig container.

    Raises:
        ConfigurationError:
            If any required file or safety policy is invalid.
    """

    if project_root is None:
        root = Path(__file__).resolve().parents[2]
    else:
        root = Path(project_root).expanduser().resolve()

    config_directory = root / "config"

    loaded: dict[str, dict[str, Any]] = {}

    for name, filename in CONFIG_FILES.items():
        loaded[name] = _load_yaml_file(
            config_directory / filename
        )

    settings = loaded["settings"]
    providers = loaded["providers"]
    schedule = loaded["schedule"]

    _validate_settings(settings)
    _validate_providers(providers)
    _validate_schedule(schedule)

    return AppConfig(
        project_root=root,
        settings=settings,
        providers=providers,
        schedule=schedule,
    )


# ------------------------------------------------------------
# CONVENIENCE ACCESSOR
# ------------------------------------------------------------


def get_project_root() -> Path:
    """Return the absolute repository root directory."""

    return Path(__file__).resolve().parents[2]
