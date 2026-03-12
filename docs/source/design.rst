设计哲学
========

本页阐述 annomonitor 的设计原则和关键决策。这些原则是所有功能开发的第一准则。

核心哲学：易
------------

**所有设计以减少开发者和使用者的心智负担为前提。**

- 能少写一行配置就少写一行
- 能少记一个概念就少一个概念
- 能从文件名/目录结构直接看懂的，不要靠文档解释
- 用户犯错时，给出明确提示而不是静默失败

三条铁律
--------

铁律 1：模块是独立的
~~~~~~~~~~~~~~~~~~~~

模块能独立开发、独立配置、独立运行、独立排查。

- **独立开发** -- 模块开发者只需要写 ``task.yml`` 和 command，不需要理解 annomonitor 框架内部机制
- **独立配置** -- 模块的 deps 有默认值，不依赖流程配置也能跑
- **独立运行** -- 一个模块拿到正确的输入参数，不经过 annomonitor 也能手动执行
- **独立排查** -- 生成的 ``.sh`` 是人可读的完整 shell 脚本，出问题直接看脚本、手动重跑

**检验标准** ：把一个模块目录单独拷给别人，对方能否在不安装 annomonitor 的情况下理解并运行它？

铁律 2：流程是模块的编排
~~~~~~~~~~~~~~~~~~~~~~~~~

流程只负责两件事：**模块的运行顺序** 和 **模块之间的参数传递** 。

- 流程不侵入模块内部逻辑
- 流程不改变模块的行为，只决定"谁先跑、谁后跑"
- ``pipeline.yml`` 的 ``dependencies`` 定义 DAG 拓扑，仅此而已
- 模块之间的数据流通过目录/文件路径连接，流程层负责把上游的输出路径传给下游的输入参数

**检验标准** ：删掉 ``pipeline.yml`` 的 ``dependencies`` 节，每个模块是否还能单独 conf + run？

铁律 3：配置驱动，conf/run 分离
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- ``conf`` 阶段是纯静态的：解析配置 -> 生成可审查的 shell 脚本，不执行任何东西
- ``run`` 阶段是纯动态的：按 DAG 顺序启动脚本，不关心脚本内容
- 生成的 ``.sh`` 和 ``.sh.run`` 文件是用户可以直接阅读、修改、手动执行的

这种分离带来的好处：

1. ``conf`` 生成的脚本可以提交 review，确认无误后再 ``run``
2. 出问题时可以直接修改 ``.sh`` 文件手动重跑，不需要重新走框架
3. ``run`` 只关心 ``.sh.run`` 和 ``.sign``，调度逻辑极其简单

三类角色与三类配置文件
-----------------------

annomonitor 的配置体系围绕三类角色设计，每类角色只需要关心自己的配置文件：

.. list-table::
   :header-rows: 1
   :widths: 20 30 20

   * - 角色
     - 职责
     - 写什么文件
   * - **模块开发者**
     - 开发单个分析步骤
     - ``task.yml``
   * - **流程开发者**
     - 编排多个模块为完整流程
     - ``pipeline.yml``
   * - **项目运行者** （客户）
     - 提供业务数据运行流程
     - ``project.yml``

配置文件职责边界
~~~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 15 40 40

   * - 文件
     - 负责
     - 不负责
   * - ``task.yml``
     - command 模板、资源需求、deps 默认值、interface 声明
     - 运行顺序、样本数据、环境覆盖
   * - ``pipeline.yml``
     - 模块编排、dependencies、imports、deps 环境覆盖、group_by 声明
     - 样本数据、全局参数
   * - ``project.yml``
     - sample 列表（扁平表格）、cmp 比较组、Para 全局参数
     - deps 路径、流程编排

**原则** ：每类配置文件只包含对应角色需要关心的内容，不越界。

统一 deps 概念
--------------

最初设计将软件路径（software）和参考数据库路径（database）分为两个概念。但从传递角度看，
两者本质都是"一个名字对应一个路径"，区分它们增加了心智负担。

**决策：合并为统一的 ``deps`` （dependencies 的缩写），一个概念搞定一切。**

三层优先级
~~~~~~~~~~

.. code-block:: text

   task.yml deps.default  ->  pipeline.yml deps 覆盖  ->  无则 error

**task.yml** -- 模块开发者声明"我需要什么" + 开发环境默认值：

.. code-block:: yaml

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

**pipeline.yml** -- 流程开发者按服务器环境覆盖（只写需要覆盖的）：

.. code-block:: yaml

   deps:
     cellranger: /opt/cellranger-8.0.0/bin/cellranger
     cellranger_ref: /our_server/ref/GRCh38_custom

**project.yml** -- 不参与 deps，只管业务数据。项目运行者不需要知道 deps 的存在。

三类角色的体验
~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 20 40 40

   * - 角色
     - 要做什么
     - 不需要做什么
   * - 模块开发者
     - task.yml 里声明 deps 列表 + 默认值，command 里用 ``${deps.xxx}``
     - 不需要知道流程环境
   * - 流程开发者
     - pipeline.yml 里写 deps 字典覆盖需要改的路径
     - 不需要改模块
   * - 项目运行者
     - 无
     - 不需要知道 deps 的存在

三层参数展开
------------

不同场景需要不同的展开粒度。annomonitor 采用三层递进设计，每一层只在上一层不够用时才启用。

层次 0：``${sample.xxx}`` -- 每个样本一行命令
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

最基础的展开模式，覆盖大多数场景（alignment, QC, 单细胞分析等）。

.. code-block:: yaml

   # task.yml command
   command: |
     cellranger count --id=${sample.sample_id} --name=${sample.sample_name}

两个样本时生成：

.. code-block:: bash

   cellranger count --id=ED001 --name=S1
   cellranger count --id=ED002 --name=S2

**可选字段语法** ：``${sample.xxx? 内容}`` -- 字段存在则展开，不存在则整段删除。
适用于 VDJ 等场景中 TCR/BCR 可选的情况。

层次 1：``${sample[field=value].xxx}`` -- 同组内引用另一个样本
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

一行命令仍对应一个样本，但需要引用同组内另一个样本的字段。pipeline.yml 中用
``group_by`` 声明分组键。

**覆盖场景** ：ChIP-seq call peak（treatment 引用同细胞系的 input）。

.. code-block:: yaml

   # pipeline.yml
   tasks:
     call_peak:
       group_by: origin
       params:
         treatment_bam: ./process/align/${sample.sample_name}.bam
         input_bam: ./process/align/${sample[type=input].sample_name}.bam
       command: |
         macs2 callpeak -t ${treatment_bam} -c ${input_bam}

层次 2：``${cmp.xxx}`` -- 每个比较组一行命令
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

当一条命令涉及 N 个 case 样本 + M 个 control 样本时，超出单样本范畴，使用 cmp 概念。

**覆盖场景** ：RNA-seq DEG、任何 N vs M 的分组比较。

.. code-block:: yaml

   # project.yml
   cmp:
     - name: treat_vs_ctrl
       case: treat
       control: ctrl
       by: condition

   # pipeline.yml task
   command: |
     DESeq2 --case ${cmp.case_samples.counts} --control ${cmp.control_samples.counts} --name ${cmp.name}

三层对比总结
~~~~~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 15 25 30 30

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
   * - project.yml 要求
     - 扁平 sample 表
     - 扁平 sample 表（加 type/origin 列）
     - sample 表 + cmp 表
   * - Excel 友好
     - 一张表
     - 一张表
     - 两张表
   * - 适用场景
     - alignment, QC, C4, VDJ
     - ChIP-seq call peak
     - RNA-seq DEG

**设计原则** ：大多数模块停留在层次 0，小部分需要层次 1，极少数需要层次 2。每一层只在上一层不够用时才启用，不强制使用更高层次。

文件系统即状态
--------------

annomonitor 的运行状态完全体现在文件系统中，用户 ``ls`` 一下就知道发生了什么：

.. code-block:: text

   shell/
   ├── 1-0-cellranger.sh           # 多行命令脚本
   ├── 1-0-cellranger.sh.run       # annotask 包装脚本
   ├── 1-0-cellranger.sh.sign      # 存在 = 已完成
   ├── 1-0-cellranger.sh.log       # annotask 执行日志
   ├── 2-0-qc.sh
   ├── 2-0-qc.sh.run
   └── pipeline.log                # annomonitor 状态日志

- 文件名 ``1-0-cellranger.sh`` 从名字就能看出层级（1）、序号（0）、任务名（cellranger）
- ``.sh.sign`` 文件存在就是完成了，不存在就是没完成
- ``.sh`` 是人可读的完整 shell 脚本，可以直接手动执行
- ``pipeline.log`` 记录任务名、状态、PID、起止时间

不需要数据库，不需要查日志，不需要运行命令 -- ``ls`` 就够了。

校验内置于 conf
----------------

annomonitor 不提供独立的 ``validate`` 命令。校验嵌入 ``conf`` 阶段，自动执行。

理由：

- 多一个命令 = 多一个要记的东西，违反"易"
- 用户会忘记跑 validate 就直接 conf -> run
- conf 已经在解析所有配置，校验是解析的自然延伸

校验规则
~~~~~~~~

.. list-table::
   :header-rows: 1
   :widths: 50 15 35

   * - 校验项
     - 级别
     - 阶段
   * - task.yml 格式合法（有 name、有 command）
     - **error**
     - 解析 task 时
   * - ``${deps.xxx}`` 引用了未声明的 deps
     - **error**
     - 参数解析时
   * - ``${config.*}`` / ``${sample.*}`` 引用了不存在的字段
     - **error**
     - 参数解析时
   * - dependencies 引用了不存在的 task 名
     - **error**
     - DAG 构建时
   * - DAG 有环
     - **error**
     - DAG 构建时
   * - 声明的 deps 路径不存在
     - **warning**
     - 脚本生成后
   * - interface 输入文件在上游未声明
     - **warning**
     - DAG 构建后

**原则** ：error 阻断生成，warning 不阻断只提示。用户不需要多跑一步，也不需要多记一个命令。

.. code-block:: bash

   $ annomonitor conf -p pipeline.yml -c project.yml

   [CHECK] task 'cellranger' ... OK
   [CHECK] task 'qc' ... OK
   [WARN]  deps 'samtools': path '/opt/samtools/bin/samtools' does not exist
           (may exist on target machine)
   [CHECK] DAG ... OK (2 tasks, 2 levels)

   Generated 2 task scripts in ./shell/
