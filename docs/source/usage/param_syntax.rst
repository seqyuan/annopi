Parameter Syntax
================

annomonitor 使用 ``${...}`` 语法在任务定义中引用项目配置的参数。
框架根据参数引用类型自动判断执行模式，并在 ``conf`` 阶段静态展开为可审查的 shell 脚本。

本页是 annomonitor 最核心的参考文档，详细介绍三层递进的参数展开机制。

.. contents:: 目录
   :local:
   :depth: 2

概览：三层递进设计
------------------

annomonitor 的参数展开分为三个层次，每一层只在上一层不够用时才启用：

.. list-table::
   :header-rows: 1
   :widths: 10 25 25 20 20

   * - 层次
     - 语法
     - 迭代单位
     - 命令参与方
     - 适用场景
   * - 0
     - ``${sample.xxx}``
     - 每个样本
     - 1 个样本
     - alignment、QC、C4、VDJ
   * - 1
     - ``${sample[field=value].xxx}``
     - 每个样本（自动跳过不匹配的）
     - 1 个样本 + 同组内 1 个关联样本
     - ChIP-seq call peak
   * - 2
     - ``${cmp.xxx}``
     - 每个比较组
     - N 个 case + M 个 control
     - RNA-seq DEG

**设计原则：**

* 大多数模块停留在层次 0，小部分需要层次 1，极少数需要层次 2
* 模块开发者不需要理解展开机制，只需在 command 里用对应语法引用
* 项目运行者只需要填 Excel 表格（sample 表 + 可选的 cmp 表）
* 展开结果在生成的 ``.sh`` 里是可读的、可审查的

智能检测规则
~~~~~~~~~~~~

框架根据任务参数中的引用类型自动检测执行模式：

* 包含 ``${sample.*}`` 或 ``${sample[...]}`` -- **多样本模式**，为每个样本生成一行命令
* 包含 ``${cmp.*}`` -- **多比较组模式**，为每个比较组生成一行命令
* 都不包含 -- **单命令模式**，生成一行命令
* 同时包含 ``${sample.*}`` 和 ``${cmp.*}`` -- **报错**，不允许混用

层次 0：${sample.xxx}
---------------------

最基础的展开模式，覆盖大多数场景。为每个样本生成一行命令。

判断标准
~~~~~~~~

当你的命令 **只涉及一个样本的数据** 时，使用层次 0。

基本用法
~~~~~~~~

**project.yml：**

.. code-block:: yaml

   sample:
     - sample_name: S1
       sample_id: ED001
       fastq: /data/S1
     - sample_name: S2
       sample_id: ED002
       fastq: /data/S2
     - sample_name: S3
       sample_id: ED003
       fastq: /data/S3

**pipeline.yml 任务定义：**

.. code-block:: yaml

   tasks:
     cellranger:
       params:
         sample_name: ${sample.sample_name}
         sample_id: ${sample.sample_id}
         ref: ${config.Para.Para_ref}
         fastq_dir: ${sample.fastq}
       command: |
         cellranger count \
           --id=${sample_id} \
           --transcriptome=${ref} \
           --fastqs=${fastq_dir} \
           --sample=${sample_name}

**生成的 .sh（3 个样本 = 3 行命令）：**

.. code-block:: bash

   cellranger count --id=ED001 --transcriptome=/path/to/ref --fastqs=/data/S1 --sample=S1
   cellranger count --id=ED002 --transcriptome=/path/to/ref --fastqs=/data/S2 --sample=S2
   cellranger count --id=ED003 --transcriptome=/path/to/ref --fastqs=/data/S3 --sample=S3

场景示例：C4 单细胞
~~~~~~~~~~~~~~~~~~~~

每个样本有 oligo 和 cDNA 两个 fastq 目录 -- 直接在 sample 中加字段即可。

**project.yml：**

.. code-block:: yaml

   sample:
     - sample_name: S1
       oligo_fastq: /data/S1_oligo
       cdna_fastq: /data/S1_cDNA
     - sample_name: S2
       oligo_fastq: /data/S2_oligo
       cdna_fastq: /data/S2_cDNA

**pipeline.yml 任务定义：**

.. code-block:: yaml

   tasks:
     c4_analysis:
       params:
         oligo: ${sample.oligo_fastq}
         cdna: ${sample.cdna_fastq}
         name: ${sample.sample_name}
       command: |
         c4_analysis --oligo ${oligo} --cdna ${cdna} --name ${name}

**生成的 .sh：**

.. code-block:: bash

   c4_analysis --oligo /data/S1_oligo --cdna /data/S1_cDNA --name S1
   c4_analysis --oligo /data/S2_oligo --cdna /data/S2_cDNA --name S2

可选字段语法：${sample.field? content}
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

当某些样本有某个字段而其他样本没有时，使用可选字段语法。
如果字段存在且非空，展开花括号内的内容；如果字段不存在或为空，整段删除。

**语法格式：** ``${sample.字段名? 展开内容}``

展开内容中可以包含嵌套的 ``${sample.xxx}`` 引用。

场景示例：VDJ（TCR/BCR 可选）
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

不同样本可能有不同的 VDJ 数据：有的只有 TCR，有的只有 BCR，有的都有。

**project.yml：**

.. code-block:: yaml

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

**pipeline.yml 任务定义：**

.. code-block:: yaml

   tasks:
     vdj_analysis:
       params:
         cmd: >-
           vdj_analysis --gex ${sample.gex_fastq}
           ${sample.tcr_fastq? --tcr ${sample.tcr_fastq}}
           ${sample.bcr_fastq? --bcr ${sample.bcr_fastq}}
           --name ${sample.sample_name}
       command: |
         ${cmd}

**生成的 .sh：**

.. code-block:: bash

   vdj_analysis --gex /data/P1_cDNA --tcr /data/P1_TCR --name P1
   vdj_analysis --gex /data/P2_cDNA --bcr /data/P2_BCR --name P2
   vdj_analysis --gex /data/P3_cDNA --tcr /data/P3_TCR --bcr /data/P3_BCR --name P3

**注意事项：**

* P1 没有 ``bcr_fastq`` 字段，所以 ``${sample.bcr_fastq? --bcr ${sample.bcr_fastq}}`` 整段被删除
* P2 没有 ``tcr_fastq`` 字段，所以 ``${sample.tcr_fastq? --tcr ${sample.tcr_fastq}}`` 整段被删除
* P3 两个字段都有，所以两段都被展开
* 空字符串也被视为"不存在"（即 ``tcr_fastq: ""`` 等同于没有该字段）

可选字段语法同样适用于 cmp 模式（``${cmp.field? content}``）。

层次 1：${sample[field=value].xxx} + group_by
----------------------------------------------

判断标准
~~~~~~~~

当你的命令 **涉及当前样本 + 同组内另一个样本** 时，使用层次 1。

典型场景：ChIP-seq call peak -- 每个 IP 样本需要引用同一细胞系的 input 样本。

工作原理
~~~~~~~~

1. 在 ``pipeline.yml`` 的任务定义中声明 ``group_by`` 字段，指定按哪个 sample 字段分组
2. 框架按 ``group_by`` 字段将 sample 列表分组
3. 遍历每个样本，遇到 ``${sample[field=value].xxx}`` 时在 **同组内** 查找匹配项
4. 如果当前样本无法解析交叉引用（如 input 样本找不到另一个 input），**自动跳过该样本**

完整示例：ChIP-seq call peak
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**project.yml：**

.. code-block:: yaml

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

样本按 ``origin`` 分组后：

* MCF7 组：MCF7_input, MCF7_H3K4me3, MCF7_H3K27ac
* HeLa 组：HeLa_input, HeLa_CTCF

**pipeline.yml 任务定义：**

.. code-block:: yaml

   tasks:
     call_peak:
       group_by: origin
       params:
         treatment_bam: ./process/align/${sample.sample_name}.bam
         input_bam: ./process/align/${sample[type=input].sample_name}.bam
         name: ${sample.sample_name}
       command: |
         macs2 callpeak -t ${treatment_bam} -c ${input_bam} -n ${name}

**关键点：**

* ``group_by: origin`` -- 按 ``origin`` 字段分组
* ``${sample[type=input].sample_name}`` -- 在同组内查找 ``type`` 为 ``input`` 的样本，取其 ``sample_name``

**框架展开过程：**

1. MCF7_input（type=input）：尝试解析 ``${sample[type=input].sample_name}``，在 MCF7 组内查找 type=input 的 **其他** 样本 -- 找不到（只有自己是 input）-- **跳过**
2. MCF7_H3K4me3（type=IP）：在 MCF7 组内查找 type=input -- 找到 MCF7_input -- 展开成功
3. MCF7_H3K27ac（type=IP）：在 MCF7 组内查找 type=input -- 找到 MCF7_input -- 展开成功
4. HeLa_input（type=input）：在 HeLa 组内查找 type=input 的其他样本 -- 找不到 -- **跳过**
5. HeLa_CTCF（type=IP）：在 HeLa 组内查找 type=input -- 找到 HeLa_input -- 展开成功

**生成的 .sh（只有 3 行，input 样本被自动跳过）：**

.. code-block:: bash

   macs2 callpeak -t ./process/align/MCF7_H3K4me3.bam -c ./process/align/MCF7_input.bam -n MCF7_H3K4me3
   macs2 callpeak -t ./process/align/MCF7_H3K27ac.bam -c ./process/align/MCF7_input.bam -n MCF7_H3K27ac
   macs2 callpeak -t ./process/align/HeLa_CTCF.bam -c ./process/align/HeLa_input.bam -n HeLa_CTCF

**注意事项：**

* input 样本不需要手动排除，框架根据交叉引用是否可解析来自动决定
* ``group_by`` 只需要在 ``pipeline.yml`` 的任务定义中声明，``project.yml`` 不需要任何额外配置
* 交叉引用查找的是 **同组内的其他样本**（排除自身），所以 input 样本无法引用自己
* 如果同组内有多个 type=input 的样本，取第一个匹配的

层次 2：${cmp.xxx} + by 字段
-----------------------------

判断标准
~~~~~~~~

当你的命令 **涉及一批样本 vs 另一批样本** 时（N vs M 的分组比较），使用层次 2。

典型场景：RNA-seq 差异分析 -- 需要所有 case 样本和所有 control 样本的数据文件列表。

工作原理
~~~~~~~~

1. 在 ``project.yml`` 中定义 ``cmp`` 列表，每个比较组包含 ``case``、``control``、``by`` 字段
2. ``by`` 指定按 sample 表的哪个字段匹配 case/control 值
3. 框架自动找到所有匹配的样本，将其指定字段的值用逗号拼接
4. 为每个比较组生成一行命令

完整示例：RNA-seq DEG 分析
~~~~~~~~~~~~~~~~~~~~~~~~~~

**project.yml：**

.. code-block:: yaml

   sample:
     - sample_name: S1
       fastq: /data/S1
       condition: treat
       sex: male
       counts: ./process/counts/S1.counts
     - sample_name: S2
       fastq: /data/S2
       condition: treat
       sex: female
       counts: ./process/counts/S2.counts
     - sample_name: S3
       fastq: /data/S3
       condition: ctrl
       sex: male
       counts: ./process/counts/S3.counts
     - sample_name: S4
       fastq: /data/S4
       condition: ctrl
       sex: female
       counts: ./process/counts/S4.counts

   cmp:
     - name: treat_vs_ctrl
       case: treat
       control: ctrl
       by: condition
     - name: male_vs_female
       case: male
       control: female
       by: sex

**pipeline.yml 任务定义：**

.. code-block:: yaml

   tasks:
     deg_analysis:
       params:
         case_counts: ${cmp.case_samples.counts}
         ctrl_counts: ${cmp.control_samples.counts}
         case_names: ${cmp.case_samples.sample_name}
         ctrl_names: ${cmp.control_samples.sample_name}
         name: ${cmp.name}
       command: |
         DESeq2 \
           --case ${case_counts} \
           --control ${ctrl_counts} \
           --case-names ${case_names} \
           --control-names ${ctrl_names} \
           --name ${name}

**关键引用语法：**

* ``${cmp.name}`` -- 比较组的 name 字段
* ``${cmp.case}`` -- 比较组的 case 值（如 ``treat``）
* ``${cmp.control}`` -- 比较组的 control 值（如 ``ctrl``）
* ``${cmp.case_samples.字段名}`` -- case 组中所有匹配样本的指定字段值，逗号分隔
* ``${cmp.control_samples.字段名}`` -- control 组中所有匹配样本的指定字段值，逗号分隔

**框架展开过程（treat_vs_ctrl）：**

1. ``by: condition`` -- 按 ``condition`` 字段匹配
2. case=treat -- 匹配到 S1（condition=treat）、S2（condition=treat）
3. control=ctrl -- 匹配到 S3（condition=ctrl）、S4（condition=ctrl）
4. ``${cmp.case_samples.counts}`` -- 取 S1, S2 的 counts 字段，逗号拼接

**生成的 .sh（2 个比较组 = 2 行命令）：**

.. code-block:: bash

   DESeq2 --case ./process/counts/S1.counts,./process/counts/S2.counts --control ./process/counts/S3.counts,./process/counts/S4.counts --case-names S1,S2 --control-names S3,S4 --name treat_vs_ctrl
   DESeq2 --case ./process/counts/S1.counts,./process/counts/S3.counts --control ./process/counts/S2.counts,./process/counts/S4.counts --case-names S1,S3 --control-names S2,S4 --name male_vs_female

cmp 两种格式对比
~~~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 15 45 40

   * - 格式
     - 写法
     - 适用场景
   * - 按字段匹配
     - ``case: treat, control: ctrl, by: condition``
     - 比较组可由某个字段区分（常用）
   * - 直接列样本名
     - ``case: [S1, S3], control: [S2, S4]``
     - 需要跨字段或自定义组合

**按字段匹配：** 有 ``by`` 字段，框架按 ``by`` 指定的 sample 字段查找样本。

.. code-block:: yaml

   cmp:
     - name: treat_vs_ctrl
       case: treat
       control: ctrl
       by: condition

**直接列样本名：** ``case`` 和 ``control`` 是列表，直接按 ``sample_name`` 匹配。

.. code-block:: yaml

   cmp:
     - name: custom_compare
       case: [S1, S3]
       control: [S2, S4]

什么时候用 cmp vs sample
~~~~~~~~~~~~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 50 25 25

   * - 场景
     - 用 sample
     - 用 cmp
   * - 每个样本独立跑一个命令
     - Y
     -
   * - 每个样本 + 同组内另一个样本
     - Y（+ group_by）
     -
   * - 一批样本 vs 另一批样本
     -
     - Y
   * - 差异分析、分组比较
     -
     - Y
   * - alignment、QC、cellranger
     - Y
     -

${config.xxx} 全局参数引用
--------------------------

引用 ``project.yml`` 中 ``Para`` 等顶层字段的值。

**语法：** ``${config.节名.字段名}``

**project.yml：**

.. code-block:: yaml

   Para:
     Para_ref: /path/to/reference
     Para_project_id: PM-001
     Para_species: Homo_sapiens

**pipeline.yml 中引用：**

.. code-block:: yaml

   params:
     ref: ${config.Para.Para_ref}
     species: ${config.Para.Para_species}
     project: ${config.Para.Para_project_id}

**注意：**

* ``${config.*}`` 引用在所有模式下都可以使用（sample 模式、cmp 模式、单命令模式）
* 引用不存在的字段会在 ``conf`` 阶段报错
* ``config`` 是固定前缀，后面跟 ``project.yml`` 中的实际路径

${deps.xxx} 依赖路径引用
-------------------------

引用 ``deps`` 中声明的软件或数据库路径。

**语法：** ``${deps.名称}``

**task.yml 中声明 deps：**

.. code-block:: yaml

   deps:
     - name: cellranger
       default: /opt/cellranger-7.2.0/bin/cellranger
     - name: cellranger_ref
       default: /nas/public/ref/GRCh38

**pipeline.yml 中覆盖（可选）：**

.. code-block:: yaml

   deps:
     cellranger: /opt/cellranger-8.0.0/bin/cellranger
     cellranger_ref: /our_server/ref/GRCh38_custom

**在 command 中引用：**

.. code-block:: yaml

   command: |
     ${deps.cellranger} count \
       --transcriptome=${deps.cellranger_ref} \
       --id=${sample_id}

**三层优先级：**

1. ``task.yml`` 的 ``deps[].default`` -- 模块开发者提供的默认值（最低优先级）
2. ``pipeline.yml`` 的 ``deps`` -- 流程开发者按环境覆盖（覆盖默认值）
3. 未声明 -- 如果命令中引用了 ``${deps.xxx}`` 但在任何地方都未声明，``conf`` 阶段报错

**注意：**

* 引用未声明的 deps 会报错：``Undeclared deps reference: ${deps.unknown_tool}``
* ``project.yml`` **不参与** deps 配置，项目运行者不需要知道 deps 的存在
* 多个模块声明同名 deps 表示同一个东西，``pipeline.yml`` 只需配一次

命令渲染流程
------------

``params`` 中定义的参数映射会先被解析，然后在 ``command`` 中替换。完整流程如下：

1. **解析 ${config.*}** -- 从 ``project.yml`` 中查找全局参数值
2. **解析 ${deps.*}** -- 从合并后的 deps 表中查找路径
3. **解析 ${sample.*} 或 ${cmp.*}** -- 根据模式展开为多行
4. **处理可选字段** -- ``${sample.field? content}`` 语法
5. **处理交叉引用** -- ``${sample[field=value].xxx}`` 语法（如果有 group_by）
6. **渲染 command** -- 将 params 中解析后的值替换到 command 模板

**示例：**

.. code-block:: yaml

   # pipeline.yml 任务
   params:
     sample_name: ${sample.sample_name}
     ref: ${config.Para.Para_ref}
     tool: ${deps.cellranger}
   command: |
     ${tool} count --id=${sample_name} --ref=${ref}

对于 2 个样本，渲染结果为：

.. code-block:: bash

   /opt/cellranger-8.0.0/bin/cellranger count --id=S1 --ref=/path/to/ref
   /opt/cellranger-8.0.0/bin/cellranger count --id=S2 --ref=/path/to/ref

三层对比总结
------------

.. list-table::
   :header-rows: 1
   :widths: 15 25 25 25

   * - 维度
     - 层次 0 ``${sample.xxx}``
     - 层次 1 ``${sample[f=v].xxx}``
     - 层次 2 ``${cmp.xxx}``
   * - 迭代单位
     - 每个样本
     - 每个样本（自动跳过不匹配的）
     - 每个比较组
   * - 命令参与方
     - 1 个样本
     - 1 个样本 + 同组内 1 个关联样本
     - N 个 case + M 个 control
   * - 新增概念
     - 0
     - group_by + 过滤引用语法
     - cmp + by
   * - project.yml 要求
     - 扁平 sample 表
     - 扁平 sample 表（加标记列）
     - sample 表 + cmp 表
   * - Excel 友好
     - 一张表
     - 一张表
     - 两张表
   * - 适用场景
     - C4、VDJ、alignment、QC
     - ChIP-seq call peak
     - RNA-seq DEG
