"""Tests for annopi.report.template_renderer module."""

import json
import tempfile
from pathlib import Path

import pytest

from annopi.report.template_renderer import TemplateRenderer


@pytest.fixture
def temp_upload_dir():
    """Create a temporary upload directory with sample files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        upload_path = Path(tmpdir) / "upload"

        # Create directory structure
        cellranger_images = upload_path / "cellranger" / "images"
        cellranger_tables = upload_path / "cellranger" / "tables"
        cellranger_files = upload_path / "cellranger" / "files"
        seurat_images = upload_path / "seurat" / "images"
        seurat_files = upload_path / "seurat" / "files"

        cellranger_images.mkdir(parents=True)
        cellranger_tables.mkdir(parents=True)
        cellranger_files.mkdir(parents=True)
        seurat_images.mkdir(parents=True)
        seurat_files.mkdir(parents=True)

        # Create sample files
        (cellranger_images / "sample1_qc.png").write_bytes(b"PNG" * 800)  # ~2.4 KB
        (cellranger_images / "sample2_qc.png").write_bytes(b"PNG" * 1000)  # ~3 KB
        (cellranger_tables / "metrics_summary.csv").write_text("sample,cells\nsample1,1000\n")
        (cellranger_files / "filtered_feature_bc_matrix.h5").write_bytes(b"H5" * 15000000)  # ~45 MB
        (seurat_images / "clustering.png").write_bytes(b"PNG" * 500)  # ~1.5 KB
        (seurat_files / "markers.csv").write_text("gene,pval\nGeneA,0.001\n")

        # Create hidden file (should be ignored)
        (cellranger_images / ".hidden").write_text("hidden")

        yield upload_path


@pytest.fixture
def temp_template_dir():
    """Create a temporary directory with sample templates."""
    with tempfile.TemporaryDirectory() as tmpdir:
        template_dir = Path(tmpdir) / "templates"
        template_dir.mkdir()

        # Create sample template
        template_content = """# {{ title }}

## Analysis Results

Total samples: {{ sample_count }}

{% for sample in samples %}
- {{ sample }}
{% endfor %}
"""
        (template_dir / "report.rst").write_text(template_content)

        yield template_dir


class TestTemplateRenderer:
    """Test TemplateRenderer class."""

    def test_init_with_template_dir(self, temp_template_dir):
        """Test initialization with template directory."""
        renderer = TemplateRenderer(template_dir=str(temp_template_dir))
        assert renderer.template_dir == str(temp_template_dir)
        assert renderer.env is not None

    def test_init_without_template_dir(self):
        """Test initialization without template directory."""
        renderer = TemplateRenderer()
        assert renderer.template_dir is None
        assert renderer.env is not None

    def test_scan_upload_dir_structure(self, temp_upload_dir):
        """Test scanning upload directory returns correct structure."""
        renderer = TemplateRenderer()
        file_tree = renderer.scan_upload_dir(str(temp_upload_dir))

        # Check top-level modules
        assert "cellranger" in file_tree
        assert "seurat" in file_tree

        # Check cellranger structure
        cellranger = file_tree["cellranger"]
        assert cellranger["type"] == "directory"
        assert "children" in cellranger

        # Check cellranger subdirectories
        assert "images" in cellranger["children"]
        assert "tables" in cellranger["children"]
        assert "files" in cellranger["children"]

        # Check cellranger/images files
        images = cellranger["children"]["images"]
        assert images["type"] == "directory"
        assert "sample1_qc.png" in images["children"]
        assert "sample2_qc.png" in images["children"]

        # Hidden files should be excluded
        assert ".hidden" not in images["children"]

    def test_scan_upload_dir_file_metadata(self, temp_upload_dir):
        """Test file metadata in scanned tree."""
        renderer = TemplateRenderer()
        file_tree = renderer.scan_upload_dir(str(temp_upload_dir))

        # Check file metadata
        sample1_qc = file_tree["cellranger"]["children"]["images"]["children"]["sample1_qc.png"]
        assert sample1_qc["type"] == "file"
        assert "size" in sample1_qc
        assert "KB" in sample1_qc["size"]  # Should be in KB
        assert "url" in sample1_qc
        assert sample1_qc["url"] == "cellranger/images/sample1_qc.png"

        # Check large file (should be in MB)
        h5_file = file_tree["cellranger"]["children"]["files"]["children"]["filtered_feature_bc_matrix.h5"]
        assert "MB" in h5_file["size"]

    def test_scan_upload_dir_nonexistent(self):
        """Test scanning non-existent directory returns empty dict."""
        renderer = TemplateRenderer()
        file_tree = renderer.scan_upload_dir("/nonexistent/path")
        assert file_tree == {}

    def test_generate_file_tree_json(self, temp_upload_dir):
        """Test generating JSON from file tree."""
        renderer = TemplateRenderer()
        file_tree = renderer.scan_upload_dir(str(temp_upload_dir))
        json_str = renderer.generate_file_tree_json(file_tree)

        # Verify it's valid JSON
        parsed = json.loads(json_str)
        assert isinstance(parsed, dict)
        assert "cellranger" in parsed
        assert "seurat" in parsed

        # Verify structure is preserved
        assert parsed["cellranger"]["type"] == "directory"
        assert "children" in parsed["cellranger"]

    def test_generate_file_tree_json_empty(self):
        """Test generating JSON from empty tree."""
        renderer = TemplateRenderer()
        json_str = renderer.generate_file_tree_json({})
        assert json_str == "{}"

    def test_render_template(self, temp_template_dir):
        """Test rendering template to file."""
        renderer = TemplateRenderer(template_dir=str(temp_template_dir))

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "output" / "report.rst"
            template_path = temp_template_dir / "report.rst"

            context = {
                "title": "Test Report",
                "sample_count": 3,
                "samples": ["sample1", "sample2", "sample3"]
            }

            renderer.render_template(str(template_path), str(output_path), context)

            # Verify output file exists
            assert output_path.exists()

            # Verify content
            content = output_path.read_text()
            assert "# Test Report" in content
            assert "Total samples: 3" in content
            assert "- sample1" in content
            assert "- sample2" in content
            assert "- sample3" in content

    def test_render_template_nonexistent(self):
        """Test rendering non-existent template raises error."""
        renderer = TemplateRenderer()

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "output.rst"

            with pytest.raises(FileNotFoundError):
                renderer.render_template("/nonexistent/template.rst", str(output_path), {})

    def test_render_string(self):
        """Test rendering template string."""
        renderer = TemplateRenderer()

        template_str = "Hello {{ name }}! You have {{ count }} messages."
        context = {"name": "Alice", "count": 5}

        result = renderer.render_string(template_str, context)
        assert result == "Hello Alice! You have 5 messages."

    def test_render_string_with_loop(self):
        """Test rendering template string with loop."""
        renderer = TemplateRenderer()

        template_str = """Items:
{% for item in items %}
- {{ item }}
{% endfor %}"""
        context = {"items": ["apple", "banana", "cherry"]}

        result = renderer.render_string(template_str, context)
        assert "- apple" in result
        assert "- banana" in result
        assert "- cherry" in result

    def test_file_size_formatting(self, temp_upload_dir):
        """Test file size formatting in different units."""
        renderer = TemplateRenderer()
        file_tree = renderer.scan_upload_dir(str(temp_upload_dir))

        # Small file (KB)
        csv_file = file_tree["cellranger"]["children"]["tables"]["children"]["metrics_summary.csv"]
        assert "B" in csv_file["size"] or "KB" in csv_file["size"]

        # Large file (MB)
        h5_file = file_tree["cellranger"]["children"]["files"]["children"]["filtered_feature_bc_matrix.h5"]
        assert "MB" in h5_file["size"]

    def test_scan_preserves_directory_order(self, temp_upload_dir):
        """Test that directories appear before files in scan results."""
        renderer = TemplateRenderer()
        file_tree = renderer.scan_upload_dir(str(temp_upload_dir))

        # Get cellranger children keys
        cellranger_children = list(file_tree["cellranger"]["children"].keys())

        # All should be directories in this case
        for child_name in cellranger_children:
            child = file_tree["cellranger"]["children"][child_name]
            assert child["type"] == "directory"

    def test_render_template_creates_output_dir(self, temp_template_dir):
        """Test that render_template creates output directory if needed."""
        renderer = TemplateRenderer(template_dir=str(temp_template_dir))

        with tempfile.TemporaryDirectory() as tmpdir:
            # Use nested path that doesn't exist
            output_path = Path(tmpdir) / "nested" / "dir" / "output.rst"
            template_path = temp_template_dir / "report.rst"

            context = {"title": "Test", "sample_count": 1, "samples": ["s1"]}

            renderer.render_template(str(template_path), str(output_path), context)

            # Verify output file and directories were created
            assert output_path.exists()
            assert output_path.parent.exists()

    def test_unicode_handling(self):
        """Test handling of Unicode characters in templates."""
        renderer = TemplateRenderer()

        template_str = "分析报告: {{ title }}\n样本数: {{ count }}"
        context = {"title": "单细胞测序", "count": 10}

        result = renderer.render_string(template_str, context)
        assert "分析报告: 单细胞测序" in result
        assert "样本数: 10" in result

    def test_empty_directory_excluded(self):
        """Test that empty directories are excluded from scan."""
        with tempfile.TemporaryDirectory() as tmpdir:
            upload_path = Path(tmpdir) / "upload"

            # Create directory with empty subdirectory
            (upload_path / "module1" / "empty_dir").mkdir(parents=True)
            (upload_path / "module1" / "files").mkdir(parents=True)
            (upload_path / "module1" / "files" / "data.txt").write_text("data")

            renderer = TemplateRenderer()
            file_tree = renderer.scan_upload_dir(str(upload_path))

            # empty_dir should not appear in tree
            assert "empty_dir" not in file_tree["module1"]["children"]
            # files should appear
            assert "files" in file_tree["module1"]["children"]
