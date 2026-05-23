# annopi Report System - Simplified Design

## Overview

报告生成已简化为**普通任务**，通过 `depends` 字段声明依赖关系。

## Core Command

```bash
annopi report <template.rst.j2> <output.rst> [--data <path>] [--scan <pattern>]
```

**功能：**
- 扫描 `--data` 目录，提取文件列表
- 渲染 Jinja2 模板到 RST 文件
- 支持 `--scan` 扫描已有报告（用于总报告）

## Workflow

### 1. 模块提供报告模板

```
~/.annopi/tasks/cellranger/v1.0.0/
├── task.yml
└── report.rst.j2          # 报告模板
```

### 2. Pipeline 中定义报告任务

```yaml
tasks:
  cellranger:
    command: cellranger count --id=${sample.id} ...

  cellranger_report:
    command: |
      annopi report \
        ~/.annopi/tasks/cellranger/v1.0.0/report.rst.j2 \
        report/source/cellranger.rst \
        --data upload/cellranger
    depends: [cellranger]

  final_report:
    command: |
      annopi report \
        templates/index.rst.j2 \
        report/source/index.rst \
        --scan "report/source/*.rst"
      sphinx-build report/source report/build/html
    depends: [cellranger_report, qc_report]
```

### 3. 执行

```bash
annopi conf -p pipeline.yml -c project.yml
annopi run
```

报告任务按 DAG 依赖自动执行。

## Directory Structure

```
project/
├── shell/                    # 执行脚本
│   ├── 1-0-cellranger.sh
│   ├── 2-0-cellranger_report.sh
│   └── tasks.yml
├── process/                  # 任务原始输出
│   └── cellranger/
├── upload/                   # 整理后的结果文件
│   └── cellranger/
│       ├── summary.csv
│       └── plots/
└── report/                   # 报告目录
    ├── source/               # RST 源文件
    │   ├── conf.py
    │   ├── index.rst
    │   └── cellranger.rst
    └── build/                # Sphinx 构建输出
        └── html/
```

## Design Principles

✅ **统一模型** - 报告不再特殊，就是普通 task
✅ **依赖清晰** - 通过 `depends` 自然表达依赖关系
✅ **灵活组合** - 可以有多个报告任务，依赖不同的上游任务
✅ **模板复用** - 模板随任务模块分发，可复用

## Documentation

详见：
- `docs/REPORT_SYSTEM.md` - 报告系统设计
- `docs/MODULE_DEVELOPMENT.md` - 模块开发指南
