import sys
from pathlib import Path

import click

from annopi.config.project_parser import parse_project_config
from annopi.config.pipeline_parser import parse_pipeline_config
from annopi.config.task_loader import TaskLoader
from annopi.config.validator import Validator
from annopi.executor.dag_builder import DAGBuilder
from annopi.generator.param_resolver import ParamResolver
from annopi.generator.script_generator import ScriptGenerator
from annopi.generator.tasks_yml_generator import TasksYmlGenerator


def run_conf(pipeline_path: str, config_path: str, outdir: str):
    project = parse_project_config(Path(config_path))
    pipeline = parse_pipeline_config(Path(pipeline_path))

    loader = TaskLoader(
        inline_tasks=pipeline.tasks,
        imports=pipeline.imports,
        project_tasks_dir=Path(config_path).parent,
    )
    loaded_tasks = loader.load_all()
    merged_deps, deps_source_map = loader.collect_deps(pipeline.deps)

    # Validation
    validator = Validator()
    for task_name, task_def in loaded_tasks.items():
        validator.validate_task_format(task_name, task_def)

        undeclared = validator.validate_deps_declared(
            task_def.get("command", ""),
            task_def.get("params", {}),
            merged_deps,
        )
        for dep_name in undeclared:
            validator.errors.append(
                f"task '{task_name}': ${{deps.{dep_name}}} is not declared"
            )

        invalid_configs = validator.validate_config_refs(
            task_def.get("command", ""),
            task_def.get("params", {}),
            project.raw,
        )
        for ref in invalid_configs:
            validator.errors.append(
                f"task '{task_name}': ${{config.{ref}}} field not found"
            )

        invalid_samples = validator.validate_sample_refs(
            task_def.get("command", ""),
            task_def.get("params", {}),
            project.samples,
        )
        for field in invalid_samples:
            validator.errors.append(
                f"task '{task_name}': ${{sample.{field}}} field not found in any sample"
            )

    validator.validate_deps_paths(merged_deps, deps_source_map)

    for task_name in loaded_tasks:
        validator.checks.append(f"task '{task_name}' ... OK")
    for dep_name, dep_path in merged_deps.items():
        source = deps_source_map.get(dep_name, "unknown")
        validator.checks.append(f"deps '{dep_name}' ... {dep_path} (from {source})")

    validator.print_results()
    if validator.has_errors():
        sys.exit(1)

    resolver = ParamResolver(project.raw, deps=merged_deps)

    task_names = list(loaded_tasks.keys())
    dag = DAGBuilder(task_names, pipeline.dependencies)
    numbered_names = dag.get_numbered_names()

    shell_dir = Path(outdir) / "shell"
    script_gen = ScriptGenerator(shell_dir)
    tasks_yml_gen = TasksYmlGenerator(
        Path(outdir),
        local_runner=merged_deps.get("ata"),
    )

    tasks_meta = []

    for task_name, task_def in loaded_tasks.items():
        numbered_name = numbered_names[task_name]
        params = task_def.get("params", {})
        command_template = task_def.get("command", "").strip()
        resources = task_def.get("resources", {})
        annotask_opts = task_def.get("annotask", {})
        group_by = task_def.get("group_by")

        # Resolve ${config.*} in annotask options
        resolved_annotask_opts = {
            k: resolver.resolve_string(str(v)) for k, v in annotask_opts.items()
        }

        expanded_params_list = resolver.expand(
            params,
            group_by=group_by,
            command=command_template,
        )
        commands = [
            resolver.render_command(command_template, p) for p in expanded_params_list
        ]
        script_gen.generate_task_script(numbered_name, commands)

        # 依赖转换为 numbered_name
        raw_deps = pipeline.dependencies.get(task_name, [])
        numbered_deps = [numbered_names[d] for d in raw_deps]

        tasks_meta.append({
            "numbered_name": numbered_name,
            "resources": resources,
            "annotask_opts": resolved_annotask_opts,
            "depends": numbered_deps,
        })

    tasks_yml_gen.generate(pipeline.name, tasks_meta, shell_dir)

    click.echo(f"Generated {len(loaded_tasks)} task scripts in {shell_dir}")
    click.echo(f"Generated tasks.yml in {Path(outdir)}")
