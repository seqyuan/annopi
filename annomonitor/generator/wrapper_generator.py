from pathlib import Path
from typing import Any


class WrapperGenerator:
    def __init__(self, shell_dir: Path):
        self.shell_dir = Path(shell_dir)

    def generate_wrapper(
        self,
        numbered_name: str,
        resources: dict[str, Any],
        annotask_opts: dict[str, Any],
    ) -> Path:
        self.shell_dir.mkdir(parents=True, exist_ok=True)
        script_path = self.shell_dir / f"{numbered_name}.sh"
        wrapper_path = self.shell_dir / f"{numbered_name}.sh.run"
        # 模块级 .sign 文件：由本 .run 脚本在 annotask 成功退出后生成
        # 注意：annotask 内部还会为每个子任务生成 task_XXXX.sh.sign（子任务级），
        # 那是 annotask 自己管理的，用于 annotask 内部的断点续跑。
        # 这里的模块级 .sign 供 annomonitor run 判断整个模块是否完成。
        sign_path = self.shell_dir / f"{numbered_name}.sh.sign"

        executor = resources.get("executor", "local")
        lines = annotask_opts.get("lines", 1)
        threads = annotask_opts.get("threads", 10)
        project = annotask_opts.get("project", "default")

        parts = ["#!/bin/bash", "set -e", ""]

        if executor == "qsubsge":
            # qsubsge 模式：通过 SGE 集群调度
            # annotask qsubsge 支持 --cpu / --mem / --h_vmem / --queue / --mode / --hostname 等资源参数
            cmd_parts = [
                f"annotask qsubsge \\",
                f"  -i {script_path} \\",
                f"  -l {lines} \\",
                f"  -t {threads} \\",
            ]
            if "cpu" in resources:
                cmd_parts.append(f"  --cpu {resources['cpu']} \\")
            if "mem" in resources:
                cmd_parts.append(f"  --mem {resources['mem']} \\")
            if "h_vmem" in resources:
                cmd_parts.append(f"  --h_vmem {resources['h_vmem']} \\")
            if "queue" in resources:
                cmd_parts.append(f"  --queue {resources['queue']} \\")
            if "mode" in resources:
                cmd_parts.append(f"  --mode {resources['mode']} \\")
            if "hostname" in resources:
                cmd_parts.append(f"  --hostname {resources['hostname']} \\")
            # --project 放最后，不加续行符
            cmd_parts.append(f"  --project {project}")
            parts.extend(cmd_parts)
        else:
            # local 模式：本地并行执行
            # annotask local（或简写 annotask -i）不支持集群资源参数
            # --cpu / --mem / --queue 均不适用，只需 -i / -l / -t / --project
            parts.extend([
                f"annotask local \\",
                f"  -i {script_path} \\",
                f"  -l {lines} \\",
                f"  -t {threads} \\",
                f"  --project {project}",
            ])

        # set -e 保证：annotask 非 0 退出时脚本立即终止，不会执行 touch
        # 只有 annotask 整体成功（所有子任务 exitCode=0）才生成模块级 .sign
        parts.extend(["", f"touch {sign_path}", ""])

        wrapper_path.write_text("\n".join(parts))
        wrapper_path.chmod(0o755)
        return wrapper_path
