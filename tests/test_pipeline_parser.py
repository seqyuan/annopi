import pytest
from pathlib import Path
from annomonitor.config.pipeline_parser import PipelineConfig, parse_pipeline_config

FIXTURE_DIR = Path(__file__).parent / "fixtures"


def test_parse_pipeline_config():
    config = parse_pipeline_config(FIXTURE_DIR / "pipeline.yml")
    assert isinstance(config, PipelineConfig)
    assert config.name == "scRNA_pipeline"
    assert config.version == "1.0.0"


def test_parse_pipeline_tasks():
    config = parse_pipeline_config(FIXTURE_DIR / "pipeline.yml")
    assert "cellranger" in config.tasks
    assert "qc" in config.tasks
    assert config.tasks["cellranger"]["resources"]["cpu"] == 8


def test_parse_pipeline_dependencies():
    config = parse_pipeline_config(FIXTURE_DIR / "pipeline.yml")
    assert config.dependencies["qc"] == ["cellranger"]


def test_parse_pipeline_imports():
    config = parse_pipeline_config(FIXTURE_DIR / "pipeline.yml")
    assert len(config.imports) == 1
    assert "cellranger@v1.2.3" in config.imports[0]


def test_parse_pipeline_file_not_found():
    with pytest.raises(FileNotFoundError):
        parse_pipeline_config(Path("nonexistent.yml"))
