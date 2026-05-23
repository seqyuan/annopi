# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

annopi is a Python-based bioinformatics workflow orchestration framework. It uses Poetry for package management and Click for CLI. The underlying task scheduler is [annotask](https://github.com/seqyuan/annotask) (Go binary), which handles parallel task execution with local and SGE cluster support.

Design document: `docs/plans/2026-02-27-annopi-design.md`
Module development guide: `docs/MODULE_DEVELOPMENT.md`

## Architecture: Layered Modular

```
annopi/
├── cli/           # Click CLI: conf, run, install, report
├── config/        # 配置解析: project_parser, pipeline_parser, task_loader
├── generator/     # 脚本生成: script_generator, tasks_yml_generator, param_resolver
├── executor/      # 执行调度: dag_builder
├── state/         # 状态管理: tasks_state
├── modules/       # 模块管理: installer, version_manager, namespace_resolver
├── report/        # 报告生成: template_renderer
└── utils/
```

### Core Workflow

1. `annopi conf -p pipeline.yml -c project.yml` — 解析配置，生成执行脚本到 `./shell/`
2. `annopi run -p pipeline.yml -c project.yml` — 按 DAG 拓扑顺序动态调度执行
3. `annopi install github.com/user/repo/taskname@v1.2.3` — 安装任务模块

### Key Conventions

- 脚本按 DAG 层级编号: `1-0-cellranger.sh`, `2-0-qc.sh`, `2-1-statistics.sh`
- 每个任务生成三类文件: `.sh`(多行命令), `.sh.run`(annotask 包装), `.sh.sign`(成功标记)
- 目录约定: `./shell/`(脚本), `./process/`(任务输出), `./upload/`(整理后输出)
- 状态: pending → running → done / failed (4种状态)
- `tasks.yml` 记录任务状态、依赖关系、起止时间 (start_time/end_time)
- 断点续跑: `.sign` 文件是最终权威，启动时 `refresh_from_signs()` 同步状态

### Parameter Resolution

- `${config.Para.*}` — 引用项目配置全局参数
- `${sample.*}` — 引用样本参数（自动触发多样本模式，每样本一行命令）
- `${cmp.*}` — 引用比较组参数（自动触发多比较组模式）
- 智能检测: 根据参数引用自动判断是否为多样本/比较组任务

### Task Loading Priority

1. 流程配置 `tasks:` 中直接定义
2. 本地路径引用
3. `imports:` 声明（先查 `./tasks/`，再查 `~/.annopi/tasks/`）

### Module Install

- 去中心化: `annopi install github.com/user/repo/taskname@v1.2.3`
- 支持本地路径: `annopi install /path/to/namespace/modulename`
- 存储位置: `~/.annopi/tasks/{namespace}/{version}/`
- 版本: `@vx.x.x`(精确), `@latest`(最新 tag)

### annotask Integration

annotask 是 Go 编写的并行任务执行工具，核心用法:
```bash
# 本地模式
annotask -i input.sh -l 2 -t 4 --project myproject

# SGE 集群模式
annotask qsubsge -i input.sh -l 1 -t 3 --project myproject --cpu 8 --mem 32 --queue sci.q --mode pe_smp
```

- `-i`: 输入脚本（每行一个命令）
- `-l`: 每N行分为一组
- `-t`: 最大并发数
- 成功退出码 0，任何子任务失败则非 0 退出
- 自动生成 `.log` 和 `.db` 文件

## Development Commands

```bash
# Install dependencies
poetry install

# Run CLI
poetry run annopi conf -p pipeline.yml -c project.yml
poetry run annopi run -p pipeline.yml -c project.yml
poetry run annopi install github.com/user/repo/taskname@v1.2.3

# Run tests
poetry run pytest
poetry run pytest tests/test_specific.py -k "test_name"
```
