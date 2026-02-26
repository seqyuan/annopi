from pathlib import Path

import click

from annomonitor.config.project_parser import parse_project_config
from annomonitor.config.pipeline_parser import parse_pipeline_config
from annomonitor.executor.dag_builder import DAGBuilder
from annomonitor.generator.param_resolver import ParamResolver
from annomonitor.generator.script_generator import ScriptGenerator
from annomonitor.generator.wrapper_generator import WrapperGenerator


def run_conf(pipeline_path: str, config_path: str, outdir: str):
    project = parse_project_config(Path(config_path))
    pipeline = parse_pipeline_config(Path(pipeline_path))

    resolver = ParamResolver(project.raw)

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

        # Resolve ${config.*} references in annotask options
        resolved_annotask_opts = {}
        for k, v in annotask_opts.items():
            resolved_annotask_opts[k] = resolver.resolve_string(str(v))
        annotask_opts = resolved_annotask_opts

        expanded_params_list = resolver.expand(params)

        commands = []
        for resolved_params in expanded_params_list:
            cmd = resolver.render_command(command_template, resolved_params)
            commands.append(cmd)

        script_gen.generate_task_script(numbered_name, commands)
        wrapper_gen.generate_wrapper(numbered_name, resources, annotask_opts)

    click.echo(f"Generated {len(pipeline.tasks)} task scripts in {shell_dir}")
