Project Configuration
=====================

项目配置文件（``project.yml``）定义了具体项目的样本信息、比较组和全局分析参数。
它由 **项目运行者** 编写，只包含业务数据，不涉及软件路径或流程编排。

.. important::

   **数据源约束（铁律）：** ``project.yml`` 的 ``sample`` 部分必须可由一张扁平 Excel 表格直接映射。

   **一行 Excel = 一条 sample，一列 = 一个字段。**

   因为 sample 数据的最初始提供者是销售或客户，他们用 Excel 或网页表单填写，不会写嵌套 YAML。
   所以 sample 列表中的每条记录必须是扁平的字典，不允许嵌套结构。

基本结构
--------

.. code-block:: yaml

   version: 1.0.0
   product: 10XGenomics

   sample:
     - sample_name: "0H"
       sample_id: ED261633778
       group: CTRL
       condition: control

   cmp:
     - name: treat_vs_ctrl
       case: treat
       control: ctrl
       by: condition

   Para:
     Para_ref: /path/to/reference
     Para_clean: /path/to/fastq
     Para_project_id: PM-001

**顶层字段说明：**

* ``sample`` -- 样本列表（扁平字典数组）
* ``cmp`` -- 比较组定义（可选）
* ``Para`` -- 全局分析参数
* ``Combine`` -- 样本分组列表（可选）

sample 配置
-----------

样本列表，每个样本是一条扁平字典记录。字段可以灵活添加，没有固定 schema --
你需要什么字段就加什么字段，在流程配置中通过 ``${sample.字段名}`` 引用即可。

.. code-block:: yaml

   sample:
     - sample_name: "0H"
       sample_id: ED261633778
       fastq: /data/0H
       group: CTRL
       condition: control
       tissue: liver

     - sample_name: "24H"
       sample_id: ED261633779
       fastq: /data/24H
       group: Perfu24h
       condition: treat
       tissue: liver

**规则：**

* 所有字段均可在任务定义中通过 ``${sample.字段名}`` 引用
* 当任务参数包含 ``${sample.*}`` 引用时，框架会自动为 **每个样本** 生成一行命令
* 字段名称自由定义，不同流程可以有不同的字段
* 每条 sample 必须是扁平字典（不允许嵌套），确保与 Excel 表格一一对应

**不同场景的 sample 示例：**

scRNA-seq 常规场景：

.. code-block:: yaml

   sample:
     - sample_name: S1
       sample_id: ED001
       fastq: /data/S1
       group: CTRL

C4 单细胞场景（每个样本有 oligo 和 cDNA 两个 fastq 目录）：

.. code-block:: yaml

   sample:
     - sample_name: S1
       oligo_fastq: /data/S1_oligo
       cdna_fastq: /data/S1_cDNA
     - sample_name: S2
       oligo_fastq: /data/S2_oligo
       cdna_fastq: /data/S2_cDNA

VDJ 场景（TCR/BCR 可选）：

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

ChIP-seq 场景（需要标记样本类型和细胞来源）：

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
     - sample_name: HeLa_input
       type: input
       origin: HeLa
       fastq: /data/HeLa_input
     - sample_name: HeLa_CTCF
       type: IP
       origin: HeLa
       fastq: /data/HeLa_CTCF

cmp 配置
--------

比较组定义，用于指定分组比较（如差异分析）。支持两种格式。

格式一：按字段匹配（推荐）
~~~~~~~~~~~~~~~~~~~~~~~~~~

使用 ``by`` 字段指定按 sample 表的哪一列匹配 case 和 control 值：

.. code-block:: yaml

   cmp:
     - name: treat_vs_ctrl
       case: treat
       control: ctrl
       by: condition

     - name: male_vs_female
       case: male
       control: female
       by: sex

**含义：** ``by: condition`` 表示在 sample 列表中查找 ``condition`` 字段值为 ``treat`` 的所有样本作为 case 组，
值为 ``ctrl`` 的所有样本作为 control 组。

**字段说明：**

* ``name`` -- 比较组名称，可通过 ``${cmp.name}`` 引用
* ``case`` -- case 组的匹配值
* ``control`` -- control 组的匹配值
* ``by`` -- 按 sample 表的哪个字段匹配

在任务中通过 ``${cmp.case_samples.字段名}`` 引用匹配到的样本列表（逗号分隔）：

.. code-block:: yaml

   # pipeline.yml 中的任务
   params:
     case_samples: ${cmp.case_samples.sample_name}
     ctrl_samples: ${cmp.control_samples.sample_name}
     name: ${cmp.name}

格式二：直接列样本名
~~~~~~~~~~~~~~~~~~~~

直接指定 case 和 control 的样本名列表：

.. code-block:: yaml

   cmp:
     - name: custom_compare
       case: [S1, S3]
       control: [S2, S4]

**适用场景：** 当比较组无法简单地用某个字段区分时（如需要跨字段组合），直接列出样本名。

**兼容旧格式：**

annomonitor 同时支持 ``cmp`` 直接作为列表和嵌套在 ``cmp.group`` 下的旧格式：

.. code-block:: yaml

   # 新格式（推荐）
   cmp:
     - name: treat_vs_ctrl
       case: treat
       control: ctrl
       by: condition

   # 旧格式（向后兼容）
   cmp:
     group:
       - case: Perfu24h
         control: CTRL

完整 RNA-seq 示例
~~~~~~~~~~~~~~~~~

.. code-block:: yaml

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

对于 ``treat_vs_ctrl``：

* case 组样本 = S1, S2（condition=treat 的样本）
* control 组样本 = S3, S4（condition=ctrl 的样本）

对于 ``male_vs_female``：

* case 组样本 = S1, S3（sex=male 的样本）
* control 组样本 = S2, S4（sex=female 的样本）

Para 配置
---------

全局分析参数，在流程配置中通过 ``${config.Para.字段名}`` 引用：

.. code-block:: yaml

   Para:
     Para_ref: /path/to/reference
     Para_clean: /path/to/fastq
     Para_project_id: PM-001
     Para_species: Sus_scrofa.Sscrofa11.1.90.chr
     Para_mt: 20
     Para_hb: 5
     Para_min_nFeature: 200
     Para_max_nFeature: 10000

**引用示例：**

.. code-block:: yaml

   # 在 pipeline.yml 的任务定义中
   params:
     ref: ${config.Para.Para_ref}
     project: ${config.Para.Para_project_id}

.. note::

   ``Para`` 中应该只放与分析流程相关的参数（如参考基因组路径、阈值等），
   **不要** 在 ``Para`` 中放软件路径 -- 软件路径应通过 ``deps`` 机制管理。

Combine 配置
------------

样本分组列表（可选）：

.. code-block:: yaml

   Combine:
     - CTRL
     - Perfu24h
     - Perfu48h

可在流程配置中通过 ``${config.Combine}`` 引用。

完整示例
--------

以下是几个不同场景的完整 ``project.yml`` 示例。

scRNA-seq 常规项目
~~~~~~~~~~~~~~~~~~

.. code-block:: yaml

   version: 1.0.0
   product: 10XGenomics

   sample:
     - sample_name: "0H"
       sample_id: ED261633778
       fastq: /data/clean/0H
       group: CTRL
       condition: control
     - sample_name: "24H"
       sample_id: ED261633779
       fastq: /data/clean/24H
       group: Perfu24h
       condition: treat
     - sample_name: "48H"
       sample_id: ED261633780
       fastq: /data/clean/48H
       group: Perfu48h
       condition: treat

   cmp:
     - name: Perfu24h_vs_CTRL
       case: Perfu24h
       control: CTRL
       by: group
     - name: Perfu48h_vs_CTRL
       case: Perfu48h
       control: CTRL
       by: group

   Para:
     Para_ref: /nas/public/ref/GRCh38
     Para_clean: /data/clean
     Para_project_id: PM-001
     Para_species: Homo_sapiens

   Combine:
     - CTRL
     - Perfu24h
     - Perfu48h

RNA-seq 差异分析项目
~~~~~~~~~~~~~~~~~~~~

.. code-block:: yaml

   version: 1.0.0
   product: bulk_RNA

   sample:
     - sample_name: WT_rep1
       fastq: /data/WT_rep1
       condition: WT
       batch: 1
     - sample_name: WT_rep2
       fastq: /data/WT_rep2
       condition: WT
       batch: 2
     - sample_name: KO_rep1
       fastq: /data/KO_rep1
       condition: KO
       batch: 1
     - sample_name: KO_rep2
       fastq: /data/KO_rep2
       condition: KO
       batch: 2

   cmp:
     - name: KO_vs_WT
       case: KO
       control: WT
       by: condition

   Para:
     Para_ref: /nas/public/ref/mm10
     Para_clean: /data/clean
     Para_project_id: PM-002
     Para_species: Mus_musculus
     Para_pvalue: 0.05
     Para_fc: 2

ChIP-seq 项目
~~~~~~~~~~~~~~

.. code-block:: yaml

   version: 1.0.0
   product: ChIP-seq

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

   Para:
     Para_ref: /nas/public/ref/hg38
     Para_clean: /data/clean
     Para_project_id: PM-003
