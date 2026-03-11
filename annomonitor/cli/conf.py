import sys
from pathlib import Path

import click

from annomonitor.config.project_parser import parse_project_config
from annomonitor.config.pipeline_parser import parse_pipeline_config
from annomonitor.config.task_loader import TaskLoader
from annomonitor.config.validator import Validator
from annomonitor.executor.dag_builder import DAGBuilder
from annomonitor.generator.param_resolver import ParamResolver
from annomonitor.generator.script_generator import ScriptGenerator
from annomonitor.generator.wrapper_generator import WrapperGenerator


def run_conf(pipeline_path: str, config_path: str, outdir: str):
    project = parse_project_config(Path(config_path))
    pipeline = parse_pipeline_config(Path(pipeline_path))

    # Collect deps from tasks and pipeline
    loader = TaskLoader(
        inline_tasks=pipeline.tasks,
        imports=pipeline.imports,
        project_tasks_dir=Path(config_path).parent,
    )
    merged_deps, deps_source_map = loader.collect_deps(pipeline.deps)

    # Validation phase
    validator = Validator()

    # Validate each task
    for task_name, task_def in pipeline.tasks.items():
        validator.validate_task_format(task_name, task_def)

        # Validate deps references
        undeclared = validator.validate_deps_declared(
            task_def.get("command", ""),
            task_def.get("params", {}),
            merged_deps,
        )
        for dep_name in undeclared:
            validator.errors.append(
                f"task '{task_name}': ${{deps.{dep_name}}} is not declared"
            )

        # Validate config references
        invalid_configs = validator.validate_config_refs(
            task_def.get("command", ""),
            task_def.get("params", {}),
            project.raw,
        )
        for ref in invalid_configs:
            validator.errors.append(
                f"task '{task_name}': ${{config.{ref}}} field not found"
            )

        # Validate sample references
        invalid_samples = validator.validate_sample_refs(
            task_def.get("command", ""),
            task_def.get("params", {}),
            project.samples,
        )
        for field in invalid_samples:
            validator.errors.append(
                f"task '{task_name}': ${{sample.{field}}} field not found in any sample"
            )

    # Validate deps paths
    validator.validate_deps_paths(merged_deps, deps_source_map)

    # Add success checks
    for task_name in pipeline.tasks:
        validator.checks.append(f"task '{task_name}' ... OK")

    for dep_name, dep_path in merged_deps.items():
        source = deps_source_map.get(dep_name, "unknown")
        validator.checks.append(f"deps '{dep_name}' ... {dep_path} (from {source})")

    # Print all results
    validator.print_results()

    # Exit if errors
    if validator.has_errors():
        sys.exit(1)

    resolver = ParamResolver(project.raw, deps=merged_deps)

    task_names = list(pipeline.tasks.keys())
    dag = DAGBuilder(task_names, pipeline.dependencies)
    numbered_names = dag.get_numbered_names()

    shell_dir = Path(outdir) / "shell"
    script_gen = ScriptGenerator(shell_dir)
    wrapper_gen = WrapperGenerator(shell_dir)

    for task_name, task_def in pipeline.tasks.items():
        numbered_name = numbered_names[task_name]
        params = task_def.get("params", {})
        command_template = task_def.get("command", "").strip()
        resources = task_def.get("resources", {})
        annotask_opts = task_def.get("annotask", {})
        group_by = task_def.get("group_by")

        # Resolve ${config.*} references in annotask options
        resolved_annotask_opts = {}
        for k, v in annotask_opts.items():
            resolved_annotask_opts[k] = resolver.resolve_string(str(v))
        annotask_opts = resolved_annotask_opts

        expanded_params_list = resolver.expand(params, group_by=group_by)

        commands = []
        for resolved_params in expanded_params_list:
            cmd = resolver.render_command(command_template, resolved_params)
            commands.append(cmd)

        script_gen.generate_task_script(numbered_name, commands)
        wrapper_gen.generate_wrapper(numbered_name, resources, annotask_opts)

    click.echo(f"Generated {len(pipeline.tasks)} task scripts in {shell_dir}")
