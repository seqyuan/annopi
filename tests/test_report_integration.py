"""Integration tests for annopi report system."""

import json
import tempfile
from pathlib import Path

import pytest
from click.testing import CliRunner

from annopi.cli.main import cli
from annopi.report.template_renderer import TemplateRenderer


@pytest.fixture
def report_workspace():
    """Create a complete report workspace with modules and templates."""
    with tempfile.TemporaryDirectory() as tmpdir:
        workspace = Path(tmpdir)

        # Create directory structure
        upload_dir = workspace / "upload"
        source_dir = workspace / "source"
        modules_dir = workspace / "modules"

        upload_dir.mkdir()
        source_dir.mkdir()
        modules_dir.mkdir()

        # Create cellranger module with template
        cellranger_dir = modules_dir / "cellranger"
        cellranger_report_dir = cellranger_dir / "report"
        cellranger_report_dir.mkdir(parents=True)

        # Create Jinja2 template
        template_content = """Cell Ranger 分析
================

本模块处理了 {{ samples|length }} 个样本。

样本质控
--------

{% for sample in samples %}
{{ sample.name }}
{% for _ in sample.name %}~{% endfor %}

.. image:: upload/cellranger/images/{{ sample.id }}_qc.png
   :width: 600px
   :alt: {{ sample.name }} QC

{% endfor %}

质控指标
--------

.. csv-table:: 质控统计
   :file: upload/cellranger/tables/metrics_summary.csv
   :header-rows: 1

分析文件
--------

.. raw:: html

   <div class="file-browser">
     <h3>📁 分析结果文件</h3>
     <div class="file-tree" id="cellrangerFiles"></div>
   </div>

   <script>
   const cellrangerFileStructure = {{ file_tree|tojson }};
   renderFileTree(cellrangerFileStructure, document.getElementById('cellrangerFiles'));
   </script>
"""
        (cellranger_report_dir / "template.rst.j2").write_text(template_content)

        # Create manifest
        manifest_content = """title: "Cell Ranger 分析"
order: 10
description: "单细胞测序数据比对和定量"
"""
        (cellranger_report_dir / "manifest.yml").write_text(manifest_content)

        # Create upload files
        cellranger_upload = upload_dir / "cellranger"
        (cellranger_upload / "images").mkdir(parents=True)
        (cellranger_upload / "tables").mkdir(parents=True)
        (cellranger_upload / "files").mkdir(parents=True)

        # Create sample files
        (cellranger_upload / "images" / "sample1_qc.png").write_bytes(b"PNG" * 1000)
        (cellranger_upload / "images" / "sample2_qc.png").write_bytes(b"PNG" * 1000)
        (cellranger_upload / "tables" / "metrics_summary.csv").write_text(
            "sample,cells,genes\nsample1,1000,500\nsample2,1200,550\n"
        )
        (cellranger_upload / "files" / "filtered_feature_bc_matrix.h5").write_bytes(b"H5" * 10000000)

        yield {
            "workspace": workspace,
            "upload_dir": upload_dir,
            "source_dir": source_dir,
            "modules_dir": modules_dir,
        }


class TestReportIntegration:
    """Integration tests for report generation workflow."""

    def test_full_report_generation_workflow(self, report_workspace):
        """Test complete workflow: scan -> render -> assemble."""
        workspace = report_workspace["workspace"]
        upload_dir = report_workspace["upload_dir"]
        source_dir = report_workspace["source_dir"]
        modules_dir = report_workspace["modules_dir"]

        # Step 1: Scan upload directory
        renderer = TemplateRenderer()
        file_tree = renderer.scan_upload_dir(str(upload_dir))

        assert "cellranger" in file_tree
        assert file_tree["cellranger"]["type"] == "directory"

        # Step 2: Generate file tree JSON
        file_tree_json = renderer.generate_file_tree_json(file_tree)

        file_tree_json_path = source_dir / "file_tree.json"
        file_tree_json_path.write_text(file_tree_json)

        assert file_tree_json_path.exists()
        with open(file_tree_json_path) as f:
            loaded_tree = json.load(f)
        assert "cellranger" in loaded_tree

        # Step 3: Render template
        template_path = modules_dir / "cellranger" / "report" / "template.rst.j2"
        output_path = source_dir / "cellranger.rst"

        context = {
            "module_name": "cellranger",
            "samples": [
                {"id": "sample1", "name": "Sample 1"},
                {"id": "sample2", "name": "Sample 2"},
            ],
            "file_tree": file_tree,
        }

        renderer.render_template(str(template_path), str(output_path), context)

        assert output_path.exists()
        content = output_path.read_text()

        # Verify rendered content
        assert "Cell Ranger 分析" in content
        assert "本模块处理了 2 个样本" in content
        assert "Sample 1" in content
        assert "Sample 2" in content
        assert "upload/cellranger/images/sample1_qc.png" in content
        assert "upload/cellranger/images/sample2_qc.png" in content
        assert "cellrangerFileStructure" in content

    def test_multiple_modules_report(self, report_workspace):
        """Test report generation with multiple modules."""
        workspace = report_workspace["workspace"]
        upload_dir = report_workspace["upload_dir"]
        source_dir = report_workspace["source_dir"]
        modules_dir = report_workspace["modules_dir"]

        # Create second module (seurat)
        seurat_dir = modules_dir / "seurat"
        seurat_report_dir = seurat_dir / "report"
        seurat_report_dir.mkdir(parents=True)

        seurat_template = """Seurat 分析
============

聚类分析
--------

.. image:: upload/seurat/images/clustering.png
   :width: 800px
"""
        (seurat_report_dir / "template.rst.j2").write_text(seurat_template)

        # Create seurat upload files
        seurat_upload = upload_dir / "seurat"
        (seurat_upload / "images").mkdir(parents=True)
        (seurat_upload / "images" / "clustering.png").write_bytes(b"PNG" * 2000)

        # Render both modules
        renderer = TemplateRenderer()
        file_tree = renderer.scan_upload_dir(str(upload_dir))

        # Render cellranger
        cellranger_template = modules_dir / "cellranger" / "report" / "template.rst.j2"
        cellranger_output = source_dir / "cellranger.rst"
        renderer.render_template(
            str(cellranger_template),
            str(cellranger_output),
            {
                "module_name": "cellranger",
                "samples": [{"id": "sample1", "name": "Sample 1"}],
                "file_tree": file_tree,
            }
        )

        # Render seurat
        seurat_template_path = seurat_report_dir / "template.rst.j2"
        seurat_output = source_dir / "seurat.rst"
        renderer.render_template(
            str(seurat_template_path),
            str(seurat_output),
            {"module_name": "seurat", "file_tree": file_tree}
        )

        # Verify both outputs
        assert cellranger_output.exists()
        assert seurat_output.exists()

        cellranger_content = cellranger_output.read_text()
        seurat_content = seurat_output.read_text()

        assert "Cell Ranger 分析" in cellranger_content
        assert "Seurat 分析" in seurat_content
        assert "upload/seurat/images/clustering.png" in seurat_content

    def test_template_with_missing_variables(self, report_workspace):
        """Test template rendering with missing optional variables."""
        modules_dir = report_workspace["modules_dir"]
        source_dir = report_workspace["source_dir"]

        # Create template with optional variables
        template_dir = modules_dir / "test_module" / "report"
        template_dir.mkdir(parents=True)

        template_content = """Test Module
===========

Version: {{ version|default("unknown") }}
Samples: {{ samples|length if samples else 0 }}

{% if notes %}
Notes
-----
{{ notes }}
{% endif %}
"""
        template_path = template_dir / "template.rst.j2"
        template_path.write_text(template_content)

        # Render with minimal context
        renderer = TemplateRenderer()
        output_path = source_dir / "test_module.rst"

        context = {}  # Empty context

        renderer.render_template(str(template_path), str(output_path), context)

        content = output_path.read_text()
        assert "Version: unknown" in content
        assert "Samples: 0" in content
        assert "Notes" not in content  # Conditional block should not render

    def test_file_tree_with_nested_structure(self, report_workspace):
        """Test file tree generation with deeply nested directories."""
        upload_dir = report_workspace["upload_dir"]

        # Create nested structure
        nested_path = upload_dir / "module1" / "level1" / "level2" / "level3"
        nested_path.mkdir(parents=True)
        (nested_path / "deep_file.txt").write_text("deep content")

        renderer = TemplateRenderer()
        file_tree = renderer.scan_upload_dir(str(upload_dir))

        # Navigate to deep file
        assert "module1" in file_tree
        level1 = file_tree["module1"]["children"]["level1"]
        level2 = level1["children"]["level2"]
        level3 = level2["children"]["level3"]

        assert "deep_file.txt" in level3["children"]
        assert level3["children"]["deep_file.txt"]["type"] == "file"

    def test_unicode_in_filenames_and_content(self, report_workspace):
        """Test handling of Unicode characters in filenames and content."""
        upload_dir = report_workspace["upload_dir"]
        source_dir = report_workspace["source_dir"]
        modules_dir = report_workspace["modules_dir"]

        # Create files with Unicode names
        unicode_dir = upload_dir / "unicode_module"
        unicode_dir.mkdir()
        (unicode_dir / "中文文件.txt").write_text("中文内容")
        (unicode_dir / "日本語.csv").write_text("データ")

        # Create template with Unicode
        template_dir = modules_dir / "unicode_module" / "report"
        template_dir.mkdir(parents=True)

        template_content = """Unicode 测试
============

文件列表：

{% for filename in filenames %}
- {{ filename }}
{% endfor %}
"""
        template_path = template_dir / "template.rst.j2"
        template_path.write_text(template_content)

        # Scan and render
        renderer = TemplateRenderer()
        file_tree = renderer.scan_upload_dir(str(upload_dir))

        assert "unicode_module" in file_tree
        assert "中文文件.txt" in file_tree["unicode_module"]["children"]

        output_path = source_dir / "unicode_module.rst"
        context = {"filenames": ["中文文件.txt", "日本語.csv"]}

        renderer.render_template(str(template_path), str(output_path), context)

        content = output_path.read_text()
        assert "Unicode 测试" in content
        assert "中文文件.txt" in content
        assert "日本語.csv" in content

    def test_large_file_tree_performance(self, report_workspace):
        """Test performance with large number of files."""
        upload_dir = report_workspace["upload_dir"]

        # Create many files
        large_module = upload_dir / "large_module"
        large_module.mkdir()

        for i in range(100):
            subdir = large_module / f"subdir_{i}"
            subdir.mkdir()
            for j in range(10):
                (subdir / f"file_{j}.txt").write_text(f"content {i}-{j}")

        # Scan should complete without error
        renderer = TemplateRenderer()
        file_tree = renderer.scan_upload_dir(str(upload_dir))

        assert "large_module" in file_tree
        # Should have 100 subdirectories
        assert len(file_tree["large_module"]["children"]) == 100

    def test_empty_upload_directory(self, report_workspace):
        """Test handling of empty upload directory."""
        workspace = report_workspace["workspace"]
        empty_upload = workspace / "empty_upload"
        empty_upload.mkdir()

        renderer = TemplateRenderer()
        file_tree = renderer.scan_upload_dir(str(empty_upload))

        assert file_tree == {}

    def test_symlink_handling(self, report_workspace):
        """Test that symlinks are followed correctly."""
        upload_dir = report_workspace["upload_dir"]

        # Create a real directory with files
        real_dir = upload_dir / "real_module"
        real_dir.mkdir()
        (real_dir / "real_file.txt").write_text("real content")

        # Create symlink
        symlink_dir = upload_dir / "symlink_module"
        symlink_dir.symlink_to(real_dir)

        renderer = TemplateRenderer()
        file_tree = renderer.scan_upload_dir(str(upload_dir))

        # Both should appear in tree
        assert "real_module" in file_tree
        assert "symlink_module" in file_tree

        # Symlink should have same content
        assert "real_file.txt" in file_tree["symlink_module"]["children"]
