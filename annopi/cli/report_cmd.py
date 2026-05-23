"""Report rendering command - renders Jinja2 templates to RST."""
import os
import sys
from pathlib import Path

import click


@click.command()
@click.argument("template_path", type=click.Path(exists=True))
@click.argument("output_path", type=click.Path())
@click.option("--data", multiple=True, help="Data directories to scan")
@click.option("--scan", help="Pattern to scan for existing reports")
@click.option("--var", multiple=True, help="Additional variables in key=value format")
def report(template_path, output_path, data, scan, var):
    """Render Jinja2 template to RST file.

    TEMPLATE_PATH: Path to .rst.j2 template file
    OUTPUT_PATH: Path to output .rst file

    Examples:
        # Single module report
        annopi report templates/qc.rst.j2 report/source/qc.rst --data upload/qc

        # With additional variables
        annopi report templates/qc.rst.j2 report/source/qc.rst --data upload/qc --var project_name=MyProject

        # Multi-module report
        annopi report templates/index.rst.j2 report/source/index.rst --scan "report/source/*.rst"
    """
    from annopi.report.template_renderer import TemplateRenderer

    template_path = Path(template_path).resolve()
    output_path = Path(output_path).resolve()

    # Ensure output directory exists
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Initialize renderer
    renderer = TemplateRenderer(template_dir=str(template_path.parent))

    # Prepare context
    context = {}

    # Parse --var options
    if var:
        for v in var:
            if '=' in v:
                key, value = v.split('=', 1)
                context[key] = value

    if data:
        # Scan data directories and categorize files
        all_files = []
        for data_dir in data:
            data_path = Path(data_dir).resolve()
            if data_path.exists():
                for root, dirs, files in os.walk(data_path):
                    root = Path(root)
                    for f in files:
                        file_path = root / f
                        rel_path = file_path.relative_to(data_path)
                        all_files.append(str(rel_path))

        # Categorize files by extension
        tables = [f for f in all_files if f.endswith(('.csv', '.tsv', '.txt'))]
        images = [f for f in all_files if f.endswith(('.png', '.jpg', '.jpeg', '.svg', '.pdf'))]

        context['data'] = {
            'tables': tables,
            'images': images,
            'files': all_files
        }

    if scan:
        # Scan for existing reports
        import glob
        reports = glob.glob(scan)
        context['modules'] = [
            {'name': Path(r).stem, 'path': r}
            for r in reports
        ]

    # Render template
    try:
        renderer.render_template(str(template_path), str(output_path), context)
        click.echo(f"Generated: {output_path}")
    except Exception as e:
        click.echo(f"Error rendering template: {e}", err=True)
        sys.exit(1)
