import pytest
from pathlib import Path
from annomonitor.config.project_parser import ProjectConfig, parse_project_config

FIXTURE_DIR = Path(__file__).parent / "fixtures"


def test_parse_project_config():
    config = parse_project_config(FIXTURE_DIR / "project.yml")
    assert isinstance(config, ProjectConfig)
    assert len(config.samples) == 3
    assert config.samples[0]["sample_name"] == "0H"


def test_parse_project_config_samples():
    config = parse_project_config(FIXTURE_DIR / "project.yml")
    assert config.samples[1]["sample_id"] == "ED261633779"
    assert config.samples[2]["group"] == "Perfu48h"


def test_parse_project_config_comparisons():
    config = parse_project_config(FIXTURE_DIR / "project.yml")
    assert len(config.comparisons) == 3
    assert config.comparisons[0]["case"] == "Perfu24h"
    assert config.comparisons[0]["control"] == "CTRL"


def test_parse_project_config_params():
    config = parse_project_config(FIXTURE_DIR / "project.yml")
    assert config.params["Para_mt"] == 20
    assert config.params["Para_species"] == "Sus_scrofa.Sscrofa11.1.90.chr"


def test_parse_project_config_file_not_found():
    with pytest.raises(FileNotFoundError):
        parse_project_config(Path("nonexistent.yml"))
