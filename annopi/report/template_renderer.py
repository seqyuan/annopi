"""Template renderer for annopi report system.

This module provides Jinja2-based template rendering and file tree generation
for the annopi report system.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any

from jinja2 import Environment, FileSystemLoader, Template


class TemplateRenderer:
    """Render Jinja2 templates and generate file tree structures."""

    def __init__(self, template_dir: str = None):
        """Initialize the template renderer.

        Args:
            template_dir: Directory containing Jinja2 templates. If None, templates
                         must be provided as strings.
        """
        self.template_dir = template_dir
        if template_dir:
            self.env = Environment(loader=FileSystemLoader(template_dir))
        else:
            self.env = Environment()

    def scan_upload_dir(self, upload_path: str) -> Dict[str, Any]:
        """Scan upload/ directory and return file tree structure.

        Args:
            upload_path: Path to the upload directory (e.g., 'work/report/upload')

        Returns:
            Dictionary representing the file tree structure:
            {
                'cellranger': {
                    'type': 'directory',
                    'children': {
                        'images': {
                            'type': 'directory',
                            'children': {
                                'sample1_qc.png': {
                                    'type': 'file',
                                    'size': '2.3 KB',
                                    'url': 'upload/cellranger/images/sample1_qc.png'
                                }
                            }
                        }
                    }
                }
            }
        """
        upload_path = Path(upload_path)
        if not upload_path.exists():
            return {}

        def format_size(size_bytes: int) -> str:
            """Format file size in human-readable format."""
            for unit in ['B', 'KB', 'MB', 'GB']:
                if size_bytes < 1024.0:
                    return f"{size_bytes:.1f} {unit}"
                size_bytes /= 1024.0
            return f"{size_bytes:.1f} TB"

        def scan_directory(dir_path: Path, base_path: Path) -> Dict[str, Any]:
            """Recursively scan directory and build tree structure."""
            result = {}

            try:
                entries = sorted(dir_path.iterdir(), key=lambda x: (not x.is_dir(), x.name))
            except PermissionError:
                return result

            for entry in entries:
                # Skip hidden files and directories
                if entry.name.startswith('.'):
                    continue

                rel_path = entry.relative_to(base_path)
                url_path = str(rel_path).replace(os.sep, '/')

                if entry.is_dir():
                    children = scan_directory(entry, base_path)
                    if children:  # Only include non-empty directories
                        result[entry.name] = {
                            'type': 'directory',
                            'children': children
                        }
                else:
                    try:
                        size = entry.stat().st_size
                        result[entry.name] = {
                            'type': 'file',
                            'size': format_size(size),
                            'url': url_path
                        }
                    except (OSError, PermissionError):
                        continue

            return result

        return scan_directory(upload_path, upload_path)

    def generate_file_tree_json(self, file_tree: Dict[str, Any]) -> str:
        """Generate JSON configuration for file browser.

        Args:
            file_tree: File tree structure from scan_upload_dir()

        Returns:
            JSON string suitable for embedding in HTML/RST templates
        """
        return json.dumps(file_tree, indent=2, ensure_ascii=False)

    def render_template(self, template_path: str, output_path: str, context: Dict[str, Any]) -> None:
        """Render a Jinja2 template to output file.

        Args:
            template_path: Path to the template file
            output_path: Path to write the rendered output
            context: Dictionary of variables to pass to the template

        Raises:
            FileNotFoundError: If template file doesn't exist
            IOError: If output file cannot be written
        """
        template_path = Path(template_path)
        if not template_path.exists():
            raise FileNotFoundError(f"Template not found: {template_path}")

        # Read template content
        with open(template_path, 'r', encoding='utf-8') as f:
            template_content = f.read()

        # Render template
        template = self.env.from_string(template_content)
        rendered = template.render(**context)

        # Write output
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(rendered)

    def render_string(self, template_string: str, context: Dict[str, Any]) -> str:
        """Render a template string with context.

        Args:
            template_string: Template content as string
            context: Dictionary of variables to pass to the template

        Returns:
            Rendered string
        """
        template = self.env.from_string(template_string)
        return template.render(**context)
