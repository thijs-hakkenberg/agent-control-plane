"""Guards the discovery job's schedule in workflows/databricks.yml.

The job's SQL tasks keep the configured SQL warehouse awake. A 30-minute
cadence leaves ~22-minute idle gaps, shorter than a typical warehouse
auto-stop, so the warehouse never stops and bills 24 h/day. The cadence is
therefore a bundle variable (overridable per target with
``--var discovery_schedule_cron=...``) whose default is hourly.
"""

from pathlib import Path

import pytest
import yaml

BUNDLE = Path(__file__).resolve().parents[1] / "databricks.yml"


@pytest.fixture(scope="module")
def bundle():
    return yaml.safe_load(BUNDLE.read_text())


def _schedule(bundle):
    return bundle["resources"]["jobs"]["agent_discovery"]["schedule"]


def test_schedule_cron_comes_from_bundle_variable(bundle):
    assert _schedule(bundle)["quartz_cron_expression"] == "${var.discovery_schedule_cron}"


def test_schedule_variable_defaults_to_hourly(bundle):
    var = bundle["variables"]["discovery_schedule_cron"]
    assert var["default"] == "0 0 * * * ?"
    assert var.get("description")


def test_schedule_pause_status_comes_from_bundle_variable(bundle):
    assert _schedule(bundle)["pause_status"] == "${var.discovery_schedule_pause_status}"
    assert bundle["variables"]["discovery_schedule_pause_status"]["default"] == "UNPAUSED"


def test_no_target_overrides_schedule_with_sub_hourly_literal(bundle):
    for name, target in (bundle.get("targets") or {}).items():
        cron = ((target.get("variables") or {}).get("discovery_schedule_cron"))
        if cron is not None:
            minute_field = cron.split()[1]
            assert "/" not in minute_field, f"target {name} schedules sub-hourly: {cron}"
