# annomonitor 流程设计快速参考

> 本文件供 AI agent 阅读，快速理解 annomonitor 的使用方法，以便为用户设计流程实例。

## 一句话理解

annomonitor 是生信流程编排框架：**写 YAML 配置 → 自动生成 shell 脚本 → 按 DAG 顺序执行**。

## 工作流程

```bash
# 1. 生成脚本（纯静态，可审查）
annomonitor conf -p pipeline.yml -c project.yml -o ./output

# 2. 执行流程（按 DAG 调度）
annomonitor run -p pipeline.yml -c project.yml -o ./output
```

## 三类配置文件

| 文件 | 谁写 | 内容 |
|------|------|------|
| `task.yml` | 模块开发者 | 单个分析步骤的 command、deps 默认值、资源需求 |
| `pipeline.yml` | 流程开发者 | 模块编排、依赖关系、deps 覆盖 |
| `project.yml` | 项目运行者/客户 | 样本列表、比较组、全局参数 |

---

## task.yml 模板

```yaml
name: task_name
version: 1.0.0
description: 任务描述

# 依赖的软件和数据库路径（默认值）
deps:
  - name: software_name
    default: /default/path/to/software
  - name: database_name
    default: /default/path/to/database

# 接口声明（给人看的文档）
interface:
  inputs:
    - name: input_dir
      type: directory
      description: "上游输出目录"
      required_files:
        - file1.h5
        - file2.tsv.gz
  outputs:
    - name: output_dir
      type: directory
      provides:
        - result.html
        - stats.csv

# 参数定义
params:
  sample_name: ${sample.sample_name}
  input_dir: ./process/upstream/${sample.sample_name}/outs
  ref: ${deps.database_name}

# 命令模板
command: |
  ${deps.software_name} run \
    --input ${input_dir} \
    --ref ${ref} \
    --sample ${sample_name} \
    --output ./process/task_name/${sample_name}

# 资源需求
resources:
  cpu: 8
  mem: 32
  queue: sci.q
  executor: qsubsge    # 或 local
  mode: pe_smp          # 仅 qsubsge 需要

# annotask 并行控制
annotask:
  lines: 1              # 每N行一组
  threads: 3             # 最大并发数
  project: ${config.Para.Para_project_id}
```

## pipeline.yml 模板

```yaml
name: pipeline_name
version: 1.0.0

# deps 覆盖（按服务器环境配置，覆盖 task.yml 的默认值）
deps:
  software_name: /actual/path/on/this/server
  database_name: /actual/path/to/database

# 导入外部模块
imports:
  - github.com/user/repo/taskname@v1.2.3

# 任务定义（可以内联定义，也可以引用本地路径）
tasks:
  task_a:
    # 内联定义（直接写 command）
    params:
      sample_name: ${sample.sample_name}
    command: |
      ${deps.software_name} --sample ${sample_name}
    resources:
      executor: local
    annotask:
      lines: 1
      threads: 3

  task_b:
    # 引用本地模块
    path: ./tasks/task_b          # 从此目录加载 task.yml
    # 以下字段会覆盖 task.yml 中的同名字段
    resources:
      executor: qsubsge
      cpu: 16

  task_c:
    # group_by 交叉引用（Layer 1）
    group_by: origin
    params:
      treatment: ${sample.sample_name}
      input: ${sample[type=input].sample_name}
    command: |
      call_peak -t ${treatment}.bam -c ${input}.bam

# 依赖关系（DAG）
dependencies:
  task_b:
    - task_a
  task_c:
    - task_a
```

## project.yml 模板

**铁律：sample 必须可由扁平 Excel 表格直接映射。一行 Excel = 一条 sample。**

```yaml
version: 1.0.0
product: 产品类型

# 样本列表（扁平字典列表，字段自由定义）
sample:
  - sample_name: S1
    sample_id: ID001
    fastq: /data/S1
    field1: value1          # 按需添加任意字段
    field2: value2

  - sample_name: S2
    sample_id: ID002
    fastq: /data/S2
    field1: value3

# 比较组（可选，用于 DEG 等组间比较分析）
cmp:
  - name: group1_vs_group2
    case: group1
    control: group2
    by: condition             # 按 sample 的哪个字段匹配

# 全局参数
Para:
  Para_ref: /path/to/reference
  Para_project_id: PROJECT-001
  Para_species: human
```

---

## 参数引用语法速查

### ${config.xxx} — 引用 project.yml 全局参数

```yaml
params:
  ref: ${config.Para.Para_ref}           # → /path/to/reference
  project: ${config.Para.Para_project_id} # → PROJECT-001
```

### ${deps.xxx} — 引用软件/数据库路径

```yaml
command: |
  ${deps.cellranger} count --transcriptome=${deps.cellranger_ref}
```

三层优先级：task.yml default → pipeline.yml 覆盖 → 未声明则报错。

### ${sample.xxx} — 引用样本字段（Layer 0）

每个样本生成一行命令：

```yaml
# 3 个样本 → 生成 3 行命令
params:
  name: ${sample.sample_name}
command: |
  process --sample ${name}
```

### ${sample.xxx? content} — 可选字段（Layer 0 扩展）

字段存在则展开，不存在则整段删除：

```yaml
command: |
  vdj --gex ${sample.gex_fastq} \
    ${sample.tcr_fastq? --tcr ${sample.tcr_fastq}} \
    ${sample.bcr_fastq? --bcr ${sample.bcr_fastq}}

# 样本有 tcr 无 bcr → vdj --gex /data/gex --tcr /data/tcr
# 样本有 tcr 有 bcr → vdj --gex /data/gex --tcr /data/tcr --bcr /data/bcr
```

### ${sample[field=value].xxx} + group_by — 同组内交叉引用（Layer 1）

```yaml
# pipeline.yml
tasks:
  call_peak:
    group_by: origin           # 按 origin 字段分组
    params:
      treatment: ${sample.sample_name}
      input: ${sample[type=input].sample_name}   # 同组内找 type=input 的样本
    command: |
      macs2 -t ${treatment}.bam -c ${input}.bam

# project.yml sample 表（扁平）:
# sample_name | type  | origin
# MCF7_input  | input | MCF7
# MCF7_H3K4   | IP    | MCF7     ← 生成命令，引用 MCF7_input
# HeLa_input  | input | HeLa
# HeLa_CTCF   | IP    | HeLa     ← 生成命令，引用 HeLa_input
# input 样本自动跳过（不生成命令）
```

### ${cmp.xxx} + by — 组别比较（Layer 2）

```yaml
# project.yml
cmp:
  - name: treat_vs_ctrl
    case: treat
    control: ctrl
    by: condition              # 按 condition 字段匹配样本

# pipeline.yml
tasks:
  deg:
    params:
      case_samples: ${cmp.case_samples.sample_name}      # → S1,S2
      control_samples: ${cmp.control_samples.sample_name}  # → S3,S4
      name: ${cmp.name}                                    # → treat_vs_ctrl
    command: |
      DESeq2 --case ${case_samples} --control ${control_samples} --name ${name}

# 也支持直接列样本名：
cmp:
  - name: custom
    case: [S1, S3]
    control: [S2, S4]
```

---

## 选择哪个层次？

```
你的 command 涉及几个样本？
│
├── 1 个样本 → Layer 0: ${sample.xxx}
│   └── 有可选参数？ → ${sample.field? content}
│
├── 1 个样本 + 引用同组另 1 个样本 → Layer 1: group_by + ${sample[f=v].xxx}
│
└── N 个 vs M 个样本 → Layer 2: ${cmp.xxx} + by
```

## 生成结果

```
output_dir/
├── shell/
│   ├── 1-0-task_a.sh          # 多行命令（每个样本一行）
│   ├── 1-0-task_a.sh.run      # annotask 包装脚本
│   ├── 1-0-task_a.sh.sign     # 成功标记（执行后出现）
│   ├── 2-0-task_b.sh
│   ├── 2-0-task_b.sh.run
│   └── pipeline.log           # 任务状态日志
├── process/                    # 各任务输出
│   ├── task_a/
│   └── task_b/
└── upload/                     # 整理后输出
```

编号规则：`{DAG层级}-{层内序号}-{任务名}`。同层级的任务可以并行。

## 断点续跑

- `.sh.sign` 文件存在 = 任务已完成，重跑时自动跳过
- 删除 `.sh.sign` → 该任务会被重新执行
- 失败任务的下游会被标记为 blocked

## 设计流程实例的步骤

1. **明确分析步骤**：列出所有分析模块及其先后顺序
2. **画 DAG**：确定依赖关系（谁依赖谁）
3. **确定参数来源**：每个模块需要什么输入，从哪里来
4. **判断层次**：每个模块用 Layer 0/1/2 的哪个
5. **写 task.yml**：每个模块一个，声明 deps + command
6. **写 pipeline.yml**：编排所有模块，配置 deps 覆盖和 dependencies
7. **写 project.yml**：填入样本信息和全局参数

## 完整示例：scRNA-seq 3 步流程

### pipeline.yml

```yaml
name: scrna_pipeline
version: 1.0.0

deps:
  cellranger: /opt/cellranger-8.0.0/bin/cellranger
  cellranger_ref: /nas/ref/GRCh38
  Rscript: /opt/R-4.3.0/bin/Rscript

tasks:
  cellranger:
    deps:
      - name: cellranger
        default: /opt/cellranger-7.0.0/bin/cellranger
      - name: cellranger_ref
        default: /nas/ref/GRCh38
    params:
      sample_name: ${sample.sample_name}
      fastq_dir: ${config.Para.Para_clean}/${sample.sample_name}
      ref: ${deps.cellranger_ref}
    command: |
      ${deps.cellranger} count \
        --id=${sample_name} \
        --transcriptome=${ref} \
        --fastqs=${fastq_dir} \
        --sample=${sample_name}
    resources:
      cpu: 8
      mem: 64
      executor: qsubsge
      queue: sci.q
      mode: pe_smp
    annotask:
      lines: 1
      threads: 3
      project: ${config.Para.Para_project_id}

  qc:
    deps:
      - name: Rscript
        default: /usr/bin/Rscript
    params:
      input_dir: ./process/cellranger/${sample.sample_name}/outs
      sample_name: ${sample.sample_name}
      mt_pct: ${config.Para.Para_mt}
    command: |
      ${deps.Rscript} qc.R \
        --input ${input_dir} \
        --sample ${sample_name} \
        --mt-pct ${mt_pct} \
        --output ./process/qc/${sample_name}
    resources:
      cpu: 4
      mem: 32
      executor: local
    annotask:
      lines: 1
      threads: 3

  bindiff:
    deps:
      - name: Rscript
        default: /usr/bin/Rscript
    params:
      case_samples: ${cmp.case_samples.sample_name}
      control_samples: ${cmp.control_samples.sample_name}
      name: ${cmp.name}
    command: |
      ${deps.Rscript} bindiff.R \
        --case ${case_samples} \
        --control ${control_samples} \
        --name ${name} \
        --input-dir ./process/qc \
        --output ./process/bindiff/${name}
    resources:
      cpu: 4
      mem: 16
      executor: local
    annotask:
      lines: 1
      threads: 2

dependencies:
  qc:
    - cellranger
  bindiff:
    - qc
```

### project.yml

```yaml
version: 1.0.0
product: scRNA-seq

sample:
  - sample_name: CTRL
    sample_id: S001
    fastq: /data/CTRL
    condition: control
  - sample_name: Treat24h
    sample_id: S002
    fastq: /data/Treat24h
    condition: treatment
  - sample_name: Treat48h
    sample_id: S003
    fastq: /data/Treat48h
    condition: treatment

cmp:
  - name: Treat24h_vs_CTRL
    case: treatment
    control: control
    by: condition

Para:
  Para_clean: /data/fastq
  Para_ref: /nas/ref/GRCh38
  Para_project_id: PRJ-001
  Para_mt: 20
  Para_species: human
```

### 生成结果

```bash
$ annomonitor conf -p pipeline.yml -c project.yml -o ./output

[CHECK] task 'cellranger' ... OK
[CHECK] task 'qc' ... OK
[CHECK] task 'bindiff' ... OK
[CHECK] deps 'cellranger' ... /opt/cellranger-8.0.0/bin/cellranger (from pipeline.yml)
[CHECK] deps 'cellranger_ref' ... /nas/ref/GRCh38 (from pipeline.yml)
[CHECK] deps 'Rscript' ... /opt/R-4.3.0/bin/Rscript (from pipeline.yml)
[CHECK] DAG ... OK (3 tasks, 3 levels)
Generated 3 task scripts in ./output/shell

$ cat ./output/shell/1-0-cellranger.sh
/opt/cellranger-8.0.0/bin/cellranger count --id=CTRL --transcriptome=/nas/ref/GRCh38 --fastqs=/data/fastq/CTRL --sample=CTRL
/opt/cellranger-8.0.0/bin/cellranger count --id=Treat24h --transcriptome=/nas/ref/GRCh38 --fastqs=/data/fastq/Treat24h --sample=Treat24h
/opt/cellranger-8.0.0/bin/cellranger count --id=Treat48h --transcriptome=/nas/ref/GRCh38 --fastqs=/data/fastq/Treat48h --sample=Treat48h

$ cat ./output/shell/3-0-bindiff.sh
/opt/R-4.3.0/bin/Rscript bindiff.R --case Treat24h,Treat48h --control CTRL --name Treat24h_vs_CTRL --input-dir ./process/qc --output ./process/bindiff/Treat24h_vs_CTRL
```
