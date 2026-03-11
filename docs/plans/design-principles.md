# annomonitor 设计原则

本文件是 annomonitor 项目所有设计决策的第一准则，后续功能开发、重构、升级必须遵守。

---

## 核心哲学：易

**所有设计以减少开发者和使用者的心智负担为前提。**

- 能少写一行配置就少写一行
- 能少记一个概念就少一个概念
- 能从文件名/目录结构直接看懂的，不要靠文档解释
- 用户犯错时，给出明确提示而不是静默失败

---

## 三条铁律

### 1. 模块是独立的

模块能独立开发、独立配置、独立运行、独立排查。

- **独立开发**：模块开发者只需要写 `task.yml` 和 command，不需要理解 annomonitor 框架内部机制
- **独立配置**：模块的 software/database 有默认值，不依赖流程配置也能跑
- **独立运行**：一个模块拿到正确的输入参数，不经过 annomonitor 也能手动执行
- **独立排查**：生成的 `.sh` 是人可读的完整 shell 脚本，出问题直接看脚本、手动重跑

**检验标准**：把一个模块目录单独拷给别人，对方能否在不安装 annomonitor 的情况下理解并运行它？

### 2. 流程是模块的编排

流程只负责两件事：**模块的运行顺序**和**模块之间的参数传递**。

- 流程不侵入模块内部逻辑
- 流程不改变模块的行为，只决定"谁先跑、谁后跑"
- `pipeline.yml` 的 `dependencies` 定义 DAG 拓扑，仅此而已
- 模块之间的数据流通过目录/文件路径连接，流程层负责把上游的输出路径传给下游的输入参数

**检验标准**：删掉 `pipeline.yml` 的 `dependencies` 节，每个模块是否还能单独 conf + run？

### 3. 配置驱动，conf/run 分离

- `conf` 阶段是纯静态的：解析配置 → 生成可审查的 shell 脚本，不执行任何东西
- `run` 阶段是纯动态的：按 DAG 顺序启动脚本，不关心脚本内容
- 生成的 `.sh` 和 `.sh.run` 文件是用户可以直接阅读、修改、手动执行的

---

## 三类角色与三类配置文件

### 角色分离

| 角色 | 职责 | 写什么文件 |
|------|------|-----------|
| **模块开发者** | 开发单个分析步骤 | `task.yml` |
| **流程开发者** | 编排多个模块为完整流程 | `pipeline.yml` |
| **项目运行者**（客户） | 提供业务数据运行流程 | `project.yml` |

### 配置文件职责边界

| 文件 | 负责 | 不负责 |
|------|------|--------|
| `task.yml` | command 模板、资源需求、deps 默认值、interface 声明 | 运行顺序、样本数据、环境覆盖 |
| `pipeline.yml` | 模块编排、dependencies、imports、deps 环境覆盖、group_by 声明 | 样本数据、全局参数 |
| `project.yml` | sample 列表（扁平表格）、cmp 比较组、Para 全局参数 | deps 路径、流程编排 |

**原则**：每类配置文件只包含对应角色需要关心的内容，不越界。

---

## 设计决策指南

在做任何设计决策时，按以下顺序检查：

### 会不会增加模块开发者的负担？

模块开发者是最大的用户群体。如果一个功能让模块开发变复杂了，这个功能的设计有问题。

> 例：参数展开（sample/cmp 多行命令）是框架的通用逻辑，不应该让每个模块自己实现。

### 会不会增加流程使用者的负担？

流程使用者（项目运行者）只应该关心 `project.yml` 里的业务数据，不需要理解框架机制。

> 例：用户只需要填 sample 列表和全局参数，不需要知道参数是怎么展开的。

### 能不能从文件系统直接看懂？

好的设计让用户 `ls` 一下就知道发生了什么。

> 例：`1-0-cellranger.sh` 从文件名就能看出层级、顺序、任务名。
> 例：`.sh.sign` 文件存在就是完成了，不存在就是没完成。

---

## 关键设计决策记录

### 决策 1：模块不需要 autoconf

**讨论背景**：是否在每个模块内设计一个 autoconf 来自己生成 `module.sh` 和 `module.sh.run`？

**决策：不做。**

理由：
- 参数展开（`${sample.*}` → 多行命令）是通用逻辑，对每个模块都一样
- 如果放到模块内部，每个模块开发者都要重复实现或依赖公共库，增加构建成本
- annotask wrapper 生成也是标准化的，没有模块差异

替代方案：提供 `conf-task` 子命令，复用框架的生成逻辑但只针对单个模块运行，满足"模块独立运行"的需求而不增加模块开发者的负担。

### 决策 2：输入传目录，interface 只做文档

**讨论背景**：模块输入应该传确定的文件还是目录？

**决策：传目录（简单），通过 interface 声明目录内容（给人看）。**

理由：
- 传文件虽然显式，但一个模块可能用到目录里 5-10 个文件，全列出来 pipeline.yml 会臃肿
- 上游输出结构变了（如软件版本升级多了个文件），所有引用的 pipeline 都要改
- 传目录更符合生信分析的实际习惯

```yaml
# task.yml
interface:
  inputs:
    - name: cellranger_outs
      type: directory
      description: "cellranger count 输出目录"
      required_files:
        - filtered_feature_bc_matrix.h5
        - barcodes.tsv.gz
  outputs:
    - name: qc_result
      type: directory
      provides:
        - qc_report.html
        - cell_stats.csv
```

### 决策 3：interface 不参与参数传递

**讨论背景**：interface 声明了上下游模块的输入输出，能否让框架自动根据 interface 做模块间的路径连接？

**决策：不做。参数传递靠 pipeline.yml 里的显式路径绑定。**

理由：
- 自动连接引入了隐式机制——用户看 pipeline.yml 看不出完整的参数来源
- 出了问题难排查：到底是框架自动推导错了还是配置写错了？
- 违反"易"的原则——增加了一个需要理解的概念（"自动连接是怎么工作的？"）

interface 的正确用途：

| 用途 | 做不做 |
|------|--------|
| 给人看的文档（模块需要什么输入、产出什么输出） | **做** |
| conf 阶段交叉校验（上游 provides 是否覆盖下游 required_files），以 warning 提示 | **可以做** |
| 自动推导路径、自动传递参数 | **不做** |

### 决策 4：统一 deps 概念，取代 software/database 分离

**讨论背景**：最初设计将软件路径（software）和参考数据库路径（database）分为两个配置节。但从传递角度看，两者本质都是"一个名字对应一个路径"，区分它们增加了心智负担。

**决策：合并为统一的 `deps`（dependencies 的缩写），一个概念搞定一切。**

**三层优先级**：

```
task.yml deps.default → pipeline.yml deps 覆盖 → 无则 error
```

**task.yml**（模块开发者写，声明"我需要什么" + 开发环境默认值）：

```yaml
name: cellranger
deps:
  - name: cellranger
    default: /opt/cellranger-7.2.0/bin/cellranger
  - name: cellranger_ref
    default: /nas/public/ref/GRCh38

command: |
  ${deps.cellranger} count \
    --transcriptome=${deps.cellranger_ref} \
    --id=${sample_id}
```

**pipeline.yml**（流程开发者写，按服务器环境覆盖，只写需要覆盖的）：

```yaml
deps:
  cellranger: /opt/cellranger-8.0.0/bin/cellranger
  cellranger_ref: /our_server/ref/GRCh38_custom
  samtools: /opt/samtools-1.19/bin/samtools
```

**project.yml**：不参与 deps，只管业务数据（sample/cmp/Para）。

**同名约定**：多个模块声明同名 deps = 同一个东西。pipeline.yml 配一次就够。如果确实需要不同版本，起不同名字：

```yaml
# task.yml
deps:
  - name: samtools_v117    # 模块 A 用旧版
    default: /opt/samtools-1.17/bin/samtools
  - name: samtools_v119    # 模块 B 用新版
    default: /opt/samtools-1.19/bin/samtools
```

不做自动冲突检测、不做版本协商。命名权在模块开发者手里，简单直接。

**conf 阶段合并逻辑**：

1. 收集所有 task.yml 的 deps → `{ name: default_path }` 全局表（同名取先出现的 default）
2. 用 pipeline.yml 的 deps 覆盖
3. 对每个 task 的 command 中出现的 `${deps.xxx}`：
   - 在合并后的表里查 → 找到则替换
   - 找不到 → **error** 阻断

**conf 阶段校验输出**：

```bash
$ annomonitor conf -p pipeline.yml -c project.yml

[CHECK] deps 'cellranger' ... /opt/cellranger-8.0.0/bin/cellranger (from pipeline.yml)
[CHECK] deps 'cellranger_ref' ... /our_server/ref/GRCh38_custom (from pipeline.yml)
[CHECK] deps 'samtools' ... /opt/samtools-1.17/bin/samtools (from task.yml default)
[WARN]  deps 'samtools': path does not exist (may exist on target machine)
[ERROR] task 'bindiff': ${deps.bindiff_tool} is not declared in any deps
```

**三类角色的体验**：

| 角色 | 要做什么 | 不需要做什么 |
|------|---------|-------------|
| 模块开发者 | task.yml 里声明 deps 列表 + 默认值，command 里用 `${deps.xxx}` | 不需要知道流程环境 |
| 流程开发者 | pipeline.yml 里写 deps 字典覆盖需要改的路径 | 不需要改模块 |
| 项目运行者 | 无 | 不需要知道 deps 的存在 |

### 决策 5：样本关联与参数展开——三层递进设计

**核心洞察**：不同场景需要不同的展开粒度。不要用一个大机制覆盖所有情况，而是分层递进，每一层只在上一层不够用时才启用。

**数据源约束**（铁律）：

> **project.yml 的 sample 部分必须可由一张扁平表格直接映射。**
> 一行 Excel = 一条 sample，一列 = 一个字段。
> 因为 sample 数据的最初始提供者是销售或客户，他们用 Excel 或网页表单填写，不会写嵌套 YAML。

#### 层次 0：`${sample.xxx}` — 每个样本一行命令

最基础的展开模式，覆盖大多数场景。sample 是字典，字段随便加。

**覆盖场景**：alignment、QC、C4 单细胞、VDJ 等。

```yaml
# project.yml — C4 单细胞
sample:
  - sample_name: S1
    oligo_fastq: /data/S1_oligo
    cdna_fastq: /data/S1_cDNA
  - sample_name: S2
    oligo_fastq: /data/S2_oligo
    cdna_fastq: /data/S2_cDNA
```

```yaml
# task.yml command
command: |
  c4_analysis --oligo ${sample.oligo_fastq} --cdna ${sample.cdna_fastq} --name ${sample.sample_name}
```

生成的 `.sh`：

```bash
c4_analysis --oligo /data/S1_oligo --cdna /data/S1_cDNA --name S1
c4_analysis --oligo /data/S2_oligo --cdna /data/S2_cDNA --name S2
```

**可选字段语法**：`${sample.xxx? 内容}` — 字段存在则展开，不存在则整段删除。

```yaml
# project.yml — VDJ（TCR/BCR 可选）
sample:
  - sample_name: P1
    gex_fastq: /data/P1_cDNA
    tcr_fastq: /data/P1_TCR
  - sample_name: P2
    gex_fastq: /data/P2_cDNA
    bcr_fastq: /data/P2_BCR
  - sample_name: P3
    gex_fastq: /data/P3_cDNA
    tcr_fastq: /data/P3_TCR
    bcr_fastq: /data/P3_BCR
```

```yaml
# task.yml command
command: |
  vdj_analysis --gex ${sample.gex_fastq} \
    ${sample.tcr_fastq? --tcr ${sample.tcr_fastq}} \
    ${sample.bcr_fastq? --bcr ${sample.bcr_fastq}} \
    --name ${sample.sample_name}
```

生成的 `.sh`：

```bash
vdj_analysis --gex /data/P1_cDNA --tcr /data/P1_TCR --name P1
vdj_analysis --gex /data/P2_cDNA --bcr /data/P2_BCR --name P2
vdj_analysis --gex /data/P3_cDNA --tcr /data/P3_TCR --bcr /data/P3_BCR --name P3
```

#### 层次 1：`${sample[field=value].xxx}` — 同组内引用另一个样本

一行命令仍然对应一个样本，但需要引用同组内另一个样本的字段。pipeline.yml 的 task 中用 `group_by` 声明分组键。

**覆盖场景**：ChIP-seq call peak（treatment 引用同细胞系的 input）。

**判断标准**：命令的参与方 = 当前样本 + 同组内的 1 个关联样本 → 还在单样本范畴内。

```yaml
# project.yml — ChIP-seq（扁平表格，Excel 直接转换）
sample:
  - sample_name: MCF7_input
    type: input
    origin: MCF7
    fastq: /data/MCF7_input
  - sample_name: MCF7_H3K4me3
    type: IP
    origin: MCF7
    fastq: /data/MCF7_H3K4me3
  - sample_name: MCF7_H3K27ac
    type: IP
    origin: MCF7
    fastq: /data/MCF7_H3K27ac
  - sample_name: HeLa_input
    type: input
    origin: HeLa
    fastq: /data/HeLa_input
  - sample_name: HeLa_CTCF
    type: IP
    origin: HeLa
    fastq: /data/HeLa_CTCF
```

```yaml
# pipeline.yml — call_peak 任务
tasks:
  call_peak:
    group_by: origin                   # 声明分组键
    params:
      treatment_bam: ./process/align/${sample.sample_name}.bam
      input_bam: ./process/align/${sample[type=input].sample_name}.bam
      name: ${sample.sample_name}
    command: |
      macs2 callpeak -t ${treatment_bam} -c ${input_bam} -n ${name}
```

**框架展开逻辑**：

1. 按 `group_by` 字段（origin）将 sample 列表分组
2. 遍历每个样本，遇到 `${sample[type=input].xxx}` 时在同组内查找匹配项
3. 如果当前样本缺少任务所需的必要字段（如 input 样本没有任何 `[type=input]` 引用目标），**跳过该样本**
4. 结果：只有 IP 类型样本生成命令，input 样本被自动跳过

生成的 `.sh`：

```bash
macs2 callpeak -t ./process/align/MCF7_H3K4me3.bam -c ./process/align/MCF7_input.bam -n MCF7_H3K4me3
macs2 callpeak -t ./process/align/MCF7_H3K27ac.bam -c ./process/align/MCF7_input.bam -n MCF7_H3K27ac
macs2 callpeak -t ./process/align/HeLa_CTCF.bam -c ./process/align/HeLa_input.bam -n HeLa_CTCF
```

#### 层次 2：`${cmp.xxx}` — 每个比较组一行命令

当一条命令涉及 N 个 case 样本 + M 个 control 样本时，**超出单 sample 范畴**，必须引入 cmp 概念。

**覆盖场景**：RNA-seq DEG、任何 N vs M 的分组比较。

**判断标准**：命令的参与方 = 一批样本 vs 另一批样本 → 需要新的迭代单位。

```yaml
# project.yml — RNA-seq（sample 表 + cmp 表，都可由 Excel 直接转换）
sample:
  - sample_name: S1
    fastq: /data/S1
    condition: treat
    sex: male
  - sample_name: S2
    fastq: /data/S2
    condition: treat
    sex: female
  - sample_name: S3
    fastq: /data/S3
    condition: ctrl
    sex: male
  - sample_name: S4
    fastq: /data/S4
    condition: ctrl
    sex: female

cmp:
  - name: treat_vs_ctrl
    case: treat
    control: ctrl
    by: condition
  - name: male_vs_female
    case: male
    control: female
    by: sex
```

cmp 的 `by` 字段含义：按 sample 表的哪个字段匹配 case/control 值。

**cmp 的两种写法**（框架同时支持）：

```yaml
# 写法 1：按字段匹配（常用，简洁）
cmp:
  - name: treat_vs_ctrl
    case: treat
    control: ctrl
    by: condition           # 按 condition 字段查找 sample

# 写法 2：直接列样本名（特殊情况，最显式）
cmp:
  - name: custom_compare
    case: [S1, S3]
    control: [S2, S4]
```

框架规则：有 `by` → 按字段查找 sample；`case/control` 是列表 → 直接当样本名。

```yaml
# pipeline.yml — DEG 分析任务
tasks:
  deg_analysis:
    params:
      case_counts: ${cmp.case_samples.counts}       # 逗号分隔的文件列表
      control_counts: ${cmp.control_samples.counts}
      name: ${cmp.name}
    command: |
      DESeq2 --case ${case_counts} --control ${control_counts} --name ${name}
```

生成的 `.sh`：

```bash
DESeq2 --case S1.counts,S2.counts --control S3.counts,S4.counts --name treat_vs_ctrl
DESeq2 --case S1.counts,S3.counts --control S2.counts,S4.counts --name male_vs_female
```

#### 三层对比总结

| 维度 | 层次 0 `${sample.xxx}` | 层次 1 `${sample[f=v].xxx}` | 层次 2 `${cmp.xxx}` |
|------|----------------------|---------------------------|---------------------|
| 迭代单位 | 每个样本 | 每个样本（自动跳过不匹配的） | 每个比较组 |
| 命令参与方 | 1 个样本 | 1 个样本 + 同组内 1 个关联样本 | N 个 case + M 个 control |
| 新增概念 | 0 | group_by + 过滤引用语法 | cmp + by |
| project.yml 要求 | 扁平 sample 表 | 扁平 sample 表（加 type/origin 列） | sample 表 + cmp 表 |
| Excel 友好 | 一张表 | 一张表 | 两张表 |
| 适用场景 | C4、VDJ、alignment、QC | ChIP-seq call peak | RNA-seq DEG |

**设计原则**：

1. 大多数模块停留在层次 0，小部分需要层次 1，极少数需要层次 2
2. 模块开发者不需要理解展开机制，只需在 command 里用对应语法引用
3. 项目运行者只需要填 Excel 表格（sample 表 + 可选的 cmp 表）
4. 展开结果在生成的 `.sh` 里是可读的、可审查的
5. 每一层只在上一层不够用时才启用，不强制使用更高层次

### 决策 6：校验内置于 conf，不做独立命令

**讨论背景**：是否需要单独的模块校验机制（如 `annomonitor validate`）？

**决策：校验嵌入 `annomonitor conf` 阶段，不做独立命令。**

理由：
- 多一个命令 = 多一个要记的东西，违反"易"
- 用户会忘记跑 validate 就直接 conf → run
- conf 已经在解析所有配置，校验是解析的自然延伸，零额外成本

**校验项与级别**：

| 校验项 | 级别 | 在 conf 的哪个阶段 |
|--------|------|-------------------|
| task.yml 格式合法（有 name、有 command） | **error** 阻断 | 解析 task 时 |
| `${deps.xxx}` 引用了未声明的 deps 名 | **error** 阻断 | 参数解析时 |
| `${config.*}` / `${sample.*}` 引用了不存在的字段 | **error** 阻断 | 参数解析时 |
| dependencies 引用了不存在的 task 名 | **error** 阻断 | DAG 构建时（已有） |
| DAG 有环 | **error** 阻断 | DAG 构建时（已有） |
| 声明的 deps 路径不存在 | **warning** 不阻断 | 脚本生成后 |
| interface.inputs.required_files 在上游 outputs.provides 中未声明 | **warning** 不阻断 | DAG 构建后 |

**输出示例**：

```bash
$ annomonitor conf -p pipeline.yml -c project.yml

[CHECK] task 'cellranger' ... OK
[CHECK] task 'qc' ... OK
[WARN]  task 'qc': software.R path '/opt/R-4.3/bin/R' does not exist
        (may exist on target machine)
[WARN]  task 'qc': input 'cellranger_outs' expects 'metrics_summary.csv',
        but upstream 'cellranger' does not declare it in outputs.provides
[CHECK] DAG ... OK (3 tasks, 3 levels)

Generated 3 task scripts in ./shell/
```

**原则**：error 阻断生成，warning 不阻断只提示。用户不需要多跑一步，也不需要多记一个命令。

---

## 反模式清单

以下做法违反设计原则，应避免：

| 反模式 | 为什么不行 | 正确做法 |
|--------|-----------|---------|
| 模块内实现参数展开逻辑 | 增加模块开发者负担，重复造轮子 | 框架统一展开 |
| 模块内实现 autoconf 生成 .sh/.sh.run | 每个模块都要重复实现通用逻辑 | 框架统一生成，或提供 conf-task 子命令 |
| 模块依赖框架内部 API 才能运行 | 破坏独立性 | 生成的 .sh 是自包含的 |
| 把软件路径放在 project.yml | 混淆业务数据和运行环境 | 放 pipeline.yml deps 或 task.yml deps.default |
| command 里硬编码软件绝对路径 | 换服务器就废了 | 用 ${deps.xxx} 引用 |
| 将 software 和 database 分为两个概念 | 本质都是"名字→路径"，分开增加心智负担 | 统一用 deps |
| interface 自动推导参数传递 | 引入隐式机制，增加心智负担，难排查 | pipeline.yml 显式绑定路径 |
| 需要读文档才能理解状态 | 增加排查成本 | 文件系统即状态（.sign 文件） |
| 单独的 validate 命令 | 多一步操作，用户会忘记跑 | 校验嵌入 conf，自动执行 |
| 校验失败静默跳过 | 用户不知道配置有问题 | error 阻断 + warning 提示，信息打印到终端 |
| project.yml sample 用嵌套结构 | Excel/网页表单无法直接映射，增加填写者负担 | 扁平字典列表，一行 Excel = 一条 sample |
| 用一个大机制覆盖所有样本关联场景 | 简单场景被迫承受复杂场景的概念负担 | 三层递进，按需启用 |
| cmp 自动推断 by 哪个字段 | 隐式匹配可能命中错误字段 | cmp 显式声明 by 字段 |
