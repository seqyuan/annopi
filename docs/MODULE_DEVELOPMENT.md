# annopi 模块开发指南

本文档面向**模块开发者**和 **AI Agent**，说明如何构建可复用的 annopi 任务模块。

## 核心原则

**模块独立性：** 模块能独立开发、独立配置、独立运行、独立排查。

**检验标准：** 把一个模块目录单独拷给别人，对方能否在不安装 annopi 的情况下理解并运行它？

---

## 模块结构

一个标准的任务模块包含以下文件：

```
my_task/
├── task.yml          # 任务定义（必需）
├── README.md         # 模块说明（推荐）
└── scripts/          # 辅助脚本（可选）
    └── wrapper.sh
```

### 最小示例

```yaml
# task.yml
name: my_task
command: |
  echo "Hello from my_task"
```

---

## task.yml 完整规范

### 必需字段

```yaml
name: cellranger           # 任务名称（必需）
command: |                 # 命令模板（必需，支持多行）
  cellranger count \
    --id=${sample_id} \
    --transcriptome=${ref}
```

### 推荐字段

```yaml
version: 1.2.3             # 模块版本（推荐，用于 @version 引用）
description: 10X Genomics Cell Ranger count  # 任务描述
```

### 依赖声明（deps）

声明模块所需的软件、数据库和工具：

```yaml
deps:
  - name: annotask
    default: /usr/local/bin/annotask
  - name: ata
    default: /usr/local/bin/ata
  - name: cellranger
    default: /opt/cellranger-7.2.0/bin/cellranger
  - name: cellranger_ref
    default: /nas/public/ref/GRCh38
  - name: samtools
    default: /opt/samtools-1.17/bin/samtools
```

**注意：** `resources.executor: local` 使用 `ata` 作为本地并发执行器；`resources.executor: qsubsge` 使用 `annotask qsubsge` 提交到 SGE 集群。建议按模块会用到的执行模式在 deps 中声明对应工具路径，以支持不同环境的自定义路径。

**三层优先级：**

| 优先级 | 来源 | 说明 |
|--------|------|------|
| 1（最低） | `task.yml` 的 `deps[].default` | 模块开发者的开发环境默认值 |
| 2（覆盖） | `pipeline.yml` 的 `deps` | 流程开发者按目标服务器覆盖 |
| 3（报错） | 无 | 命令中引用了 `${deps.xxx}` 但未声明则报错 |

**在 command 中引用：**

```yaml
command: |
  ${deps.cellranger} count --transcriptome=${deps.cellranger_ref}
```

### 接口声明（interface）

**仅作为文档**，帮助流程开发者理解模块的输入输出：

```yaml
interface:
  inputs:
    - name: fastq_dir
      type: directory
      description: "FASTQ 文件目录"
      required_files:
        - R1.fastq.gz
        - R2.fastq.gz
  outputs:
    - name: outs
      type: directory
      description: "Cell Ranger 输出目录"
      provides:
        - filtered_feature_bc_matrix.h5
        - barcodes.tsv.gz
        - metrics_summary.csv
```

### 参数映射（params）

定义命令中使用的参数及其来源：

```yaml
params:
  sample_id: ${sample.sample_id}           # 引用样本参数
  sample_name: ${sample.sample_name}
  ref: ${deps.cellranger_ref}              # 引用依赖路径
  fastq_dir: ${sample.fastq}
  mt_cutoff: ${config.Para.Para_mt}        # 引用项目配置
```

**参数引用语法：**

- `${config.Para.*}` — 引用项目配置全局参数
- `${sample.*}` — 引用样本参数（自动触发多样本模式）
- `${cmp.*}` — 引用比较组参数（自动触发多比较组模式）
- `${deps.*}` — 引用依赖路径

### 资源需求（resources）

```yaml
resources:
  cpu: 8                  # CPU 核心数
  mem: 32                 # 内存（GB）
  queue: sci.q            # SGE 队列名（qsubsge 模式）
  executor: qsubsge       # 执行器：local 或 qsubsge
  mode: pe_smp            # SGE 并行环境（qsubsge 模式）
```

**executor 类型：**

- `local` — 本地执行
- `qsubsge` — SGE 集群执行

### annotask 调度参数

```yaml
annotask:
  lines: 1                # 每 N 行命令分为一组
  threads: 3              # 最大并发数
  project: ${config.Para.Para_project_id}  # 项目标识
```

**执行器参数映射关系：**

annopi 会根据 `resources.executor` 自动生成对应的执行命令。`annotask` 配置节名称保持不变，用于声明命令分组和并发参数；其中 `project` 只在 `qsubsge`/annotask 模式下传递。

**qsubsge 模式（集群执行）：**

```yaml
resources:
  cpu: 8           # → annotask --cpu 8
  mem: 32          # → annotask --mem 32
  h_vmem: 64       # → annotask --h_vmem 64（可选）
  queue: sci.q     # → annotask --queue sci.q
  mode: pe_smp     # → annotask --mode pe_smp
  hostname: node01 # → annotask --hostname node01（可选）
  executor: qsubsge

annotask:
  lines: 1         # → annotask -l 1
  threads: 3       # → annotask -t 3
  project: PM-001  # → annotask --project PM-001
```

生成的 `.sh.run` 包装脚本：
```bash
#!/bin/bash
set -e

annotask qsubsge \
  -i 1-0-cellranger.sh \
  -l 1 \
  -t 3 \
  --cpu 8 \
  --mem 32 \
  --queue sci.q \
  --mode pe_smp \
  --project PM-001

touch 1-0-cellranger.sh.sign
```

**local 模式（本地执行）：**

```yaml
resources:
  executor: local
  # 注意：cpu/mem/queue 等集群参数在 local 模式下会被忽略

annotask:
  lines: 2         # → ata -l 2
  threads: 5       # → ata -t 5
  project: PM-001  # local/ata 模式下忽略
```

生成的 `.sh.run` 包装脚本：
```bash
#!/bin/bash
set -e

ata \
  -i 2-0-qc.sh \
  -l 2 \
  -t 5

touch 2-0-qc.sh.sign
```

**关键说明：**

- `-i` — 输入脚本路径（自动生成）
- `-l` — 每 N 行命令分为一组并行执行
- `-t` — 最大并发任务数
- `--project` — 项目标识（仅 qsubsge/annotask 模式，用于 annotask 日志和资源管理）
- `--cpu/--mem/--queue` 等 — 仅在 qsubsge 模式有效
- `set -e` — 确保执行器失败时不生成 `.sign` 文件

### 辅助脚本（scripts）

```yaml
scripts:
  - scripts/wrapper.sh    # 相对于模块目录的路径
  - scripts/utils.py
```

### 报告模板（可选）

任务模块可以提供 RST 报告模板，用于生成 Sphinx 文档：

```
~/.annopi/tasks/cellranger/v1.0.0/
├── task.yml
└── report.rst.j2          # 报告模板（可选）
```

**report.rst.j2 示例：**

```rst
Cellranger Report
=================

Project: {{ project_name }}

Summary
-------

.. csv-table::
   :file: {{ data.tables[0] }}
   :header-rows: 1

Results
-------

{% for img in data.images %}
.. image:: ../../upload/cellranger/{{ img }}
   :width: 600px

{% endfor %}
```

**在 pipeline.yml 中使用：**

```yaml
tasks:
  cellranger:
    command: cellranger count --id=${sample.id} ...

  cellranger_report:
    command: |
      annopi report \
        ~/.annopi/tasks/cellranger/v1.0.0/report.rst.j2 \
        report/source/cellranger.rst \
        --data upload/cellranger \
        --var project_name=${config.Para.project_name}
    depends: [cellranger]
```

**可用变量：**

- `data.tables` - CSV/TSV 文件列表
- `data.images` - 图片文件列表
- `data.files` - 所有文件列表
- `--var` 传递的自定义变量（如 project_name、description 等）

报告任务就是普通任务，通过 `depends` 声明依赖关系。详见 `docs/REPORT_SYSTEM.md`。

---

## 完整示例

### 示例 1：Cell Ranger 模块

```yaml
name: cellranger
version: 1.2.3
description: 10X Genomics Cell Ranger count

deps:
  - name: annotask
    default: /usr/local/bin/annotask
  - name: cellranger
    default: /opt/cellranger-7.2.0/bin/cellranger
  - name: cellranger_ref
    default: /nas/public/ref/GRCh38

interface:
  inputs:
    - name: fastq_dir
      type: directory
      description: "FASTQ 文件目录"
      required_files:
        - R1.fastq.gz
        - R2.fastq.gz
  outputs:
    - name: outs
      type: directory
      description: "Cell Ranger 输出目录"
      provides:
        - filtered_feature_bc_matrix.h5
        - barcodes.tsv.gz
        - metrics_summary.csv

params:
  sample_id: ${sample.sample_id}
  sample_name: ${sample.sample_name}
  ref: ${deps.cellranger_ref}
  fastq_dir: ${sample.fastq}

command: |
  ${deps.cellranger} count \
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
```

### 示例 2：QC 模块

```yaml
name: qc
version: 1.0.0
description: Single-cell RNA-seq quality control

deps:
  - name: R
    default: /usr/bin/Rscript
  - name: qc_script
    default: /opt/scripts/qc.R

interface:
  inputs:
    - name: cellranger_outs
      type: directory
      description: "Cell Ranger count 输出目录"
      required_files:
        - filtered_feature_bc_matrix.h5
        - barcodes.tsv.gz
  outputs:
    - name: qc_result
      type: directory
      description: "QC 结果目录"
      provides:
        - qc_report.html
        - cell_stats.csv
        - filtered_matrix.h5

params:
  sample_name: ${sample.sample_name}
  input_dir: ./process/cellranger/${sample.sample_name}/outs
  output_dir: ./process/qc/${sample.sample_name}
  mt_cutoff: ${config.Para.Para_mt}
  min_features: ${config.Para.Para_min_nFeature}
  max_features: ${config.Para.Para_max_nFeature}

command: |
  ${deps.R} ${deps.qc_script} \
    --input ${input_dir} \
    --output ${output_dir} \
    --sample ${sample_name} \
    --mt-cutoff ${mt_cutoff} \
    --min-features ${min_features} \
    --max-features ${max_features}

resources:
  cpu: 4
  mem: 16
  executor: local

annotask:
  lines: 1
  threads: 4
  project: ${config.Para.Para_project_id}
```

---

## 模块使用方式

### 1. 本地路径引用

在 `pipeline.yml` 中直接引用本地模块：

```yaml
tasks:
  my_task:
    path: /path/to/my_task  # 指向包含 task.yml 的目录
```

### 2. imports 导入

在 `pipeline.yml` 中声明导入：

```yaml
imports:
  - github.com/user/repo/cellranger@v1.2.3
  - github.com/user/repo/qc@latest

tasks:
  cellranger:
    # 使用导入的模块，可覆盖部分字段
    params:
      ref: /custom/ref/path
```

### 3. 安装到全局

```bash
# 从 Git 安装
annopi install github.com/user/repo/cellranger@v1.2.3

# 从本地路径安装
annopi install /path/to/cellranger

# 安装位置：~/.annopi/tasks/{namespace}/{version}/
```

### 4. 流程内联定义

在 `pipeline.yml` 中直接定义任务（优先级最高）：

```yaml
tasks:
  cellranger:
    name: cellranger
    command: |
      cellranger count --id=${sample_id}
    resources:
      cpu: 8
      executor: qsubsge
```

---

## 加载优先级

当同名任务在多处定义时，按以下优先级加载：

| 优先级 | 来源 | 说明 |
|--------|------|------|
| 1（最高） | `pipeline.yml` 的 `tasks:` 中直接定义（无 `path` 字段） | 流程内联定义 |
| 2（中） | `pipeline.yml` 的 `tasks:` 中 `path` 引用 | 本地路径引用 |
| 3（最低） | `pipeline.yml` 的 `imports:` 声明 | 导入模块 |

**覆盖规则：**

- 本地路径引用会加载 `task.yml`，但 `pipeline.yml` 中的字段会覆盖加载的内容
- 流程内联定义完全覆盖导入的模块

---

## 报告模板开发

### 概述

模块可以包含可选的报告模板，用于生成分析报告。annopi 支持两种模板格式：

- **Jinja2 模板**（推荐）：`template.rst.j2` — 动态模板，支持变量和循环
- **静态 RST 模板**：`template.rst` — 纯 RST 文件，无动态内容

### 目录结构

```bash
modules/cellranger/
├── task.yml
├── scripts/
│   └── organize_report.sh      # 整理报告资源
└── report/                      # 报告模板目录（可选）
    ├── template.rst.j2          # Jinja2 模板（推荐）
    └── manifest.yml             # 模板元数据（可选）
```

### 配置 report_cmd

在 `task.yml` 中添加 `report_cmd` 字段：

```yaml
name: cellranger
version: 1.2.3

command: |
  cellranger count --id=${sample.id}

# 报告整理命令（可选）
report_cmd: |
  bash ${module_dir}/scripts/organize_report.sh ${workdir} ${report_output}

deps:
  - annotask
```

**可用变量：**

- `${module_dir}` — 模块目录路径
- `${workdir}` — 模块工作目录（如 `/work/01.cellranger`）
- `${report_output}` — 报告输出根目录（如 `/work/report/upload`）

### 编写整理脚本

创建 `scripts/organize_report.sh`：

```bash
#!/bin/bash
set -e

workdir=$1           # 模块工作目录
report_output=$2     # 报告输出根目录

# 创建模块的报告目录
mkdir -p ${report_output}/cellranger/images
mkdir -p ${report_output}/cellranger/tables
mkdir -p ${report_output}/cellranger/files

# 复制需要的文件
cp ${workdir}/*/outs/web_summary_files/*.png ${report_output}/cellranger/images/
cp ${workdir}/*/outs/metrics_summary.csv ${report_output}/cellranger/tables/
cp ${workdir}/*/outs/filtered_feature_bc_matrix.h5 ${report_output}/cellranger/files/

echo "Cellranger report organized"
```

**约定：**

- 第一个参数：模块工作目录
- 第二个参数：报告输出根目录
- 在 `${report_output}/<module_name>/` 下组织文件

### 编写 Jinja2 模板

创建 `report/template.rst.j2`：

```jinja2
Cell Ranger 分析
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
```

**可用变量：**

| 变量名 | 类型 | 说明 |
|--------|------|------|
| `module_name` | str | 模块名称 |
| `samples` | list[dict] | 样本列表 |
| `file_tree` | dict | 文件树结构（JSON） |
| `workdir` | str | 模块工作目录 |
| `report_output` | str | 报告输出目录 |

**Jinja2 语法：**

```jinja2
{# 变量输出 #}
{{ module_name }}

{# 条件渲染 #}
{% if samples %}
样本数量：{{ samples|length }}
{% endif %}

{# 循环 #}
{% for sample in samples %}
样本 {{ loop.index }}: {{ sample.name }}
{% endfor %}

{# 过滤器 #}
{{ module_name|upper }}
{{ samples|length }}
{{ value|default("N/A") }}
```

### 完整开发流程

#### 1. 创建模块目录

```bash
mkdir -p my_module/scripts
mkdir -p my_module/report
```

#### 2. 编写 task.yml

```yaml
name: my_module
version: 1.0.0

command: |
  my_tool --input ${sample.fastq} --output ${workdir}/${sample.id}

report_cmd: |
  bash ${module_dir}/scripts/organize_report.sh ${workdir} ${report_output}

deps:
  - name: annotask
    default: /usr/local/bin/annotask
  - name: ata
    default: /usr/local/bin/ata
  - name: my_tool
    default: /opt/my_tool/bin/my_tool

resources:
  cpu: 4
  mem: 16
  executor: local

annotask:
  lines: 1
  threads: 2
```

#### 3. 编写整理脚本

```bash
# scripts/organize_report.sh
#!/bin/bash
set -e

workdir=$1
report_output=$2

mkdir -p ${report_output}/my_module/images
mkdir -p ${report_output}/my_module/tables

# 复制结果文件
cp ${workdir}/*/output/*.png ${report_output}/my_module/images/
cp ${workdir}/*/output/*.csv ${report_output}/my_module/tables/

echo "Report organized"
```

#### 4. 编写报告模板

```jinja2
# report/template.rst.j2
My Module 分析
==============

{% for sample in samples %}
{{ sample.name }}
--------

.. image:: upload/my_module/images/{{ sample.id }}_result.png
   :width: 600px

{% endfor %}
```

#### 5. 测试模块

```bash
# 在 pipeline.yml 中引用
tasks:
  my_module:
    path: /path/to/my_module

# 生成脚本
annopi conf -p pipeline.yml -c project.yml

# 执行分析
cd work/shell
bash 1.1_my_module.sh.run

# 整理报告
bash 1.1_my_module.sh.report

# 生成报告
annopi report generate
```

### 示例参考

完整示例见 `examples/cellranger_report_template.rst.j2`。

---

## 开发建议

### 1. 模块命名

- 使用小写字母和下划线：`cellranger`, `qc_filter`, `merge_samples`
- 避免使用特殊字符和空格

### 2. 版本管理

- 使用语义化版本：`v1.2.3`
- 在 Git 仓库中打 tag：`git tag v1.2.3`

### 3. 依赖声明

- 提供开发环境的默认路径，方便其他开发者理解
- 使用绝对路径，避免相对路径
- 如果需要不同版本的同一工具，使用不同名称：`samtools_v117`, `samtools_v119`

### 4. 参数设计

- 优先使用 `${sample.*}` 和 `${config.Para.*}` 引用，避免硬编码
- 路径参数使用相对路径（相对于项目根目录）：`./process/cellranger/${sample.sample_name}/outs`

### 5. 命令模板

- 使用多行格式提高可读性
- 使用 `\` 续行符
- 避免在命令中使用 shell 变量（如 `$VAR`），使用 annopi 参数引用（如 `${var}`）

### 6. 测试

创建测试用的 `pipeline.yml` 和 `project.yml`：

```yaml
# test_pipeline.yml
tasks:
  my_task:
    path: ./my_task

# test_project.yml
Para:
  Para_project_id: test_project

Sample:
  - sample_id: S1
    sample_name: Sample1
```

运行测试：

```bash
annopi conf -p test_pipeline.yml -c test_project.yml
annopi run -p test_pipeline.yml -c test_project.yml
```

---

## 发布模块

### 1. 创建 Git 仓库

```bash
mkdir -p scrna-tasks/cellranger
cd scrna-tasks/cellranger
# 编写 task.yml
git init
git add .
git commit -m "Initial commit"
git tag v1.0.0
git remote add origin https://github.com/user/scrna-tasks.git
git push -u origin master
git push --tags
```

### 2. 目录结构

```
scrna-tasks/
├── cellranger/
│   ├── task.yml
│   └── README.md
├── qc/
│   ├── task.yml
│   └── scripts/
│       └── qc.R
└── README.md
```

### 3. 引用方式

```yaml
# pipeline.yml
imports:
  - github.com/user/scrna-tasks/cellranger@v1.0.0
  - github.com/user/scrna-tasks/qc@latest
```

或安装到全局：

```bash
annopi install github.com/user/scrna-tasks/cellranger@v1.0.0
```

---

## 常见问题

### Q: 如何调试模块？

A: 使用 `annopi conf` 生成脚本后，检查 `./shell/` 目录中的 `.sh` 和 `.sh.run` 文件。

### Q: 如何处理多样本任务？

A: 在 `params` 中引用 `${sample.*}`，annopi 会自动检测并为每个样本生成一行命令。

### Q: 如何在模块中使用辅助脚本？

A: 在 `scripts` 字段中声明，脚本会被复制到执行目录。在 `command` 中使用相对路径引用。

### Q: 如何覆盖导入模块的参数？

A: 在 `pipeline.yml` 的 `tasks:` 中重新定义需要覆盖的字段：

```yaml
imports:
  - github.com/user/repo/cellranger@v1.2.3

tasks:
  cellranger:
    params:
      ref: /custom/ref/path  # 覆盖模块中的 ref 参数
```

---

## 参考资料

- [annopi 设计文档](./plans/2026-02-27-annopi-design.md)
- [参数语法说明](./source/usage/param_syntax.rst)
- [流程配置说明](./source/usage/pipeline_config.rst)
