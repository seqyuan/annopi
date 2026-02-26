# annomonitor 设计文档

## 概述

annomonitor 是一个生信分析流程组织框架，使用 Poetry 管理、Click 构建 CLI。底层通过 annotask 调度批量任务，支持本地和 SGE 集群执行。

## 核心设计决策

| 决策 | 选择 |
|------|------|
| 包管理 | Poetry |
| CLI 框架 | Click |
| 执行环境 | 同时支持 local 和 qsubsge |
| 依赖定义 | 独立的 dependencies 节 |
| 失败行为 | 继续执行不依赖失败任务的独立任务 |
| 模块导入 | `import:` 语法 |
| 模块安装 | 去中心化，Git URL + `@version`，支持本地路径 |
| 命名空间 | 完整 URL 路径，如 `github.com/user/repo/taskname` |
| 路径解析 | 绝对路径直接使用，相对路径相对于任务模块目录 |
| 状态文件 | `.sign` 文件在脚本所在目录 |
| 生成脚本位置 | `./shell/` |
| 任务输出 | `./process/` |
| 日志 | `pipeline.log` 记录基础信息（任务名、状态、PID、时间） |
| 参数传递 | 任务 YAML 中定义参数映射 |
| 多样本检测 | 智能检测，根据 `${sample.*}` 引用自动判断 |
| DAG 编号 | `{层级}-{层内序号}-{任务名}`，如 `1-0-cellranger` |
| 任务状态 | pending / running / done / failed / blocked |

## 架构：分层模块化

```
annomonitor/
├── annomonitor/
│   ├── __init__.py
│   ├── cli/                        # CLI 层
│   │   ├── __init__.py
│   │   ├── main.py                # Click 主入口
│   │   ├── conf.py                # conf 命令
│   │   ├── run.py                 # run 命令
│   │   └── install.py             # install 命令
│   ├── config/                     # 配置解析层
│   │   ├── __init__.py
│   │   ├── project_parser.py      # 解析项目配置
│   │   ├── pipeline_parser.py     # 解析流程配置，处理 import
│   │   └── task_loader.py         # 加载任务模块（本地/远程）
│   ├── generator/                  # 任务生成层
│   │   ├── __init__.py
│   │   ├── script_generator.py    # 生成 .sh（多行命令）
│   │   ├── wrapper_generator.py   # 生成 .sh.run（annotask 包装）
│   │   └── param_resolver.py      # 参数映射和模板渲染
│   ├── executor/                   # 执行调度层
│   │   ├── __init__.py
│   │   ├── dag_builder.py         # 构建任务依赖 DAG
│   │   ├── task_scheduler.py      # 动态调度任务执行
│   │   └── process_monitor.py     # 监控 annotask 进程状态
│   ├── state/                      # 状态管理层
│   │   ├── __init__.py
│   │   ├── log_manager.py         # 维护 pipeline.log
│   │   └── sign_checker.py        # 检查 .sign 文件
│   ├── modules/                    # 模块管理层
│   │   ├── __init__.py
│   │   ├── installer.py           # 从 Git 安装任务模块
│   │   ├── version_manager.py     # 管理模块版本
│   │   └── namespace_resolver.py  # 解析命名空间路径
│   └── utils/
│       ├── __init__.py
│       └── helpers.py
├── tasks/                          # 本地任务模块库
├── pyproject.toml
├── README.md
└── CLAUDE.md
```

## 工作流程

### annomonitor conf

```
annomonitor conf -p pipeline.yml -c project.yml [-o ./output_dir]
    ↓
pipeline_parser 解析流程配置，处理 import
    ↓
task_loader 加载任务模块（优先级：流程自身定义 > 路径引用 > import 导入）
    ↓
project_parser 解析项目配置
    ↓
param_resolver 解析参数映射，智能检测多样本/比较组
    ↓
dag_builder 构建 DAG，计算拓扑层级编号
    ↓
script_generator 生成 {层级}-{序号}-{任务名}.sh
    ↓
wrapper_generator 生成 {层级}-{序号}-{任务名}.sh.run
```

### annomonitor run

```
annomonitor run -p pipeline.yml -c project.yml [--interval 30]
    ↓
dag_builder 构建 DAG
    ↓
调度循环（每 interval 秒轮询）:
  1. .sign 存在                         → done，更新 log
  2. log 中有 pid 且进程活着             → running
  3. log 中有 pid 但进程已死 + 无 .sign  → failed
  4. pending + 依赖全部 done             → 启动任务，记录 pid
  5. 依赖中有 failed                     → blocked
    ↓
退出条件:
  - 所有任务 done        → 成功退出(0)
  - 有 failed 且无 running → 失败退出(1)
```

### annomonitor install

```
annomonitor install github.com/user/repo/taskname@v1.2.3
    ↓
解析 URL、版本号
    ↓
克隆仓库，checkout 对应 tag
    ↓
复制到 ~/.annomonitor/tasks/github.com/user/repo/taskname/v1.2.3/
    ↓
更新 latest 软链接
```

## 配置文件格式

### 流程配置（pipeline.yml）

```yaml
name: scRNA_pipeline
version: 1.0.0

imports:
  - github.com/user/scrna-tasks/cellranger@v1.2.3
  - github.com/user/scrna-tasks/qc@latest

tasks:
  cellranger:
    name: cellranger
    inputs:
      - ${config.Para.Para_clean}/${sample.sample_name}
    outputs:
      - ./process/cellranger/${sample.sample_name}/outs
    params:
      sample_id: ${sample.sample_id}
      sample_name: ${sample.sample_name}
      ref: ${config.Para.Para_ref}
      fastq_dir: ${config.Para.Para_clean}/${sample.sample_name}
    command: |
      cellranger count \
        --id=${sample_id} \
        --transcriptome=${ref} \
        --fastqs=${fastq_dir} \
        --sample=${sample_name}
    resources:
      cpu: 8
      mem: 32
      queue: sci.q
      executor: qsubsge
      mode: pe_smp
    annotask:
      lines: 1
      threads: 3
      project: ${config.Para.Para_project_id}

dependencies:
  qc:
    - cellranger
  merge:
    - qc
    - statistics
```

### 任务模块文件（task.yml）

```yaml
name: cellranger
version: 1.2.3
description: 10X Genomics Cell Ranger count

inputs:
  - fastq_dir
outputs:
  - outs/filtered_feature_bc_matrix

params:
  sample_id: ${sample.sample_id}
  sample_name: ${sample.sample_name}
  ref: ${config.Para.Para_ref}
  fastq_dir: ${config.Para.Para_clean}/${sample.sample_name}

command: |
  cellranger count \
    --id=${sample_id} \
    --transcriptome=${ref} \
    --fastqs=${fastq_dir} \
    --sample=${sample_name}

resources:
  cpu: 8
  mem: 32
  queue: sci.q
  executor: qsubsge
  mode: pe_smp

annotask:
  lines: 1
  threads: 3
  project: ${config.Para.Para_project_id}

scripts:
  - scripts/cellranger_wrapper.sh
```

### 项目配置（project.yml）

参见 `example/conf.yml`，包含：
- `sample`: 样本元数据数组
- `cmp.group`: 比较组定义（case vs control）
- `Para`: 分析参数
- `Combine`: 样本分组

## 参数解析

### 引用语法

```yaml
${config.Para.Para_ref}    # 引用项目配置全局参数
${sample.sample_name}      # 引用样本级参数（触发多样本模式）
${cmp.case}                # 引用比较组参数（触发多比较组模式）
```

### 智能检测规则

- 包含 `${sample.*}` → 为每个样本生成一行命令
- 包含 `${cmp.*}` → 为每个比较组生成一行命令
- 同时包含 → 报错
- 都不包含 → 单行命令

### 待定设计

比较组中多样本的关联方式（如 `${cmp.case.sample_name}` 在组内有多个样本时如何处理）暂未确定，后续再设计。

## 脚本生成示例

以 3 个样本的 cellranger 任务为例：

**`./shell/1-0-cellranger.sh`**：
```bash
cellranger count --id=0H --transcriptome=/path/to/ref --fastqs=/path/to/0H --sample=0H
cellranger count --id=24H --transcriptome=/path/to/ref --fastqs=/path/to/24H --sample=24H
cellranger count --id=48H --transcriptome=/path/to/ref --fastqs=/path/to/48H --sample=48H
```

**`./shell/1-0-cellranger.sh.run`**：
```bash
#!/bin/bash
set -e

annotask qsubsge \
  -i ./shell/1-0-cellranger.sh \
  -l 1 \
  -t 3 \
  --project PM-XS01KF2025120173-01 \
  --cpu 8 \
  --mem 32 \
  --queue sci.q \
  --mode pe_smp

touch ./shell/1-0-cellranger.sh.sign
```

## 模块安装与管理

### 本地存储结构

```
~/.annomonitor/tasks/
├── github.com/
│   └── user/
│       └── scrna-tasks/
│           ├── cellranger/
│           │   ├── v1.2.3/
│           │   │   ├── task.yml
│           │   │   └── scripts/
│           │   └── latest -> v1.2.3
│           └── qc/
│               └── v2.0.0/
│                   └── task.yml
└── local/
    └── namespace/
        └── custom_task/
            └── task.yml
```

### 任务加载优先级

1. 流程配置自身 `tasks:` 中直接定义的任务
2. 路径引用的本地任务模块
3. `imports:` 声明的模块（先查项目 `./tasks/`，再查全局 `~/.annomonitor/tasks/`）

同名冲突按优先级覆盖，不报错。

### 版本管理

- `@vx.x.x` - 精确版本（Git tag）
- `@latest` - 最新 tag
- 不指定 - 等同 `@latest`
- `--update` 更新 latest 指向

## 目录约定

```
project_root/
├── shell/                         # 生成的执行脚本
│   ├── 1-0-cellranger.sh
│   ├── 1-0-cellranger.sh.run
│   ├── 1-0-cellranger.sh.sign
│   ├── 2-0-qc.sh
│   ├── 2-0-qc.sh.run
│   └── pipeline.log
├── process/                       # 各任务输出
│   ├── cellranger/
│   └── qc/
├── upload/                        # 模块整理后的最终输出
│   └── modulename/
├── pipeline.yml
└── project.yml
```

## CLI 命令

```bash
# 生成执行脚本
annomonitor conf -p pipeline.yml -c project.yml [-o ./output_dir]

# 执行流程
annomonitor run -p pipeline.yml -c project.yml [-o ./output_dir] [--interval 30]

# 安装任务模块
annomonitor install github.com/user/repo/taskname@v1.2.3
annomonitor install /local/path/to/namespace/modulename
annomonitor install github.com/user/repo/taskname --update
```

## pipeline.log 格式

```
task_name            status   pid    start_time           end_time
1-0-cellranger       done     12345  2026-02-27 10:00:00  2026-02-27 12:30:00
2-0-qc               running  12389  2026-02-27 12:31:00  -
2-1-statistics        running  12390  2026-02-27 12:31:00  -
3-0-merge            pending  -      -                    -
```

## 断点续跑

用户再次执行 `annomonitor run`：
- 有 `.sign` 的任务自动跳过
- 失败任务重新执行
- 未执行任务正常启动
