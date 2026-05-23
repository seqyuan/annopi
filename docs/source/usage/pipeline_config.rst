Pipeline Configuration
======================

流程配置文件（``pipeline.yml``）定义了分析流程中的任务编排、依赖路径覆盖和任务间的依赖关系。
它由 **流程开发者** 编写，负责模块的运行顺序和参数传递，不涉及样本数据或全局参数。

基本结构
--------

.. code-block:: yaml

   name: scRNA_pipeline
   version: 1.0.0

   deps:
     cellranger: /opt/cellranger-8.0.0/bin/cellranger
     cellranger_ref: /our_server/ref/GRCh38

   imports:
     - github.com/user/scrna-tasks/cellranger@v1.2.3
     - github.com/user/scrna-tasks/qc@latest

   tasks:
     cellranger:
       # 任务定义 ...
     qc:
       # 任务定义 ...

   dependencies:
     qc:
       - cellranger
     merge:
       - qc
       - statistics

**顶层字段说明：**

* ``name`` -- 流程名称
* ``version`` -- 流程版本
* ``deps`` -- 依赖路径覆盖（软件和数据库的统一声明）
* ``imports`` -- 导入的外部任务模块列表
* ``tasks`` -- 任务定义（可与 imports 的模块配合使用）
* ``dependencies`` -- 任务间依赖关系

deps 配置
---------

``deps`` 用于统一管理软件路径和数据库路径，取代传统的 software/database 分离设计。
一个名字对应一个路径，简单直接。

.. code-block:: yaml

   deps:
     cellranger: /opt/cellranger-8.0.0/bin/cellranger
     cellranger_ref: /our_server/ref/GRCh38_custom
     samtools: /opt/samtools-1.19/bin/samtools
     R: /opt/R-4.3/bin/R

**三层优先级：**

.. list-table::
   :header-rows: 1

   * - 优先级
     - 来源
     - 说明
   * - 1（最低）
     - ``task.yml`` 的 ``deps.default``
     - 模块开发者提供的开发环境默认值
   * - 2（覆盖）
     - ``pipeline.yml`` 的 ``deps``
     - 流程开发者按服务器环境覆盖
   * - 3（报错）
     - 无
     - 命令中引用了 ``${deps.xxx}`` 但未在任何地方声明则报错

**覆盖规则：**

* ``pipeline.yml`` 的 ``deps`` 只需要写 **需要覆盖的项**，不需要重复声明 ``task.yml`` 中已有默认值的项
* 多个模块声明同名 deps 表示同一个东西，``pipeline.yml`` 配一次就够
* 如果确实需要不同版本的同一软件，起不同名字（如 ``samtools_v117``、``samtools_v119``）

**在命令中引用：**

.. code-block:: yaml

   command: |
     ${deps.cellranger} count \
       --transcriptome=${deps.cellranger_ref} \
       --id=${sample_id}

详见 :doc:`param_syntax` 的 ``${deps.xxx}`` 部分。

任务定义
--------

每个任务可以包含以下字段：

.. code-block:: yaml

   cellranger:
     params:
       sample_id: ${sample.sample_id}
       sample_name: ${sample.sample_name}
       ref: ${deps.cellranger_ref}
       fastq_dir: ${config.Para.Para_clean}/${sample.sample_name}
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

**字段说明：**

* ``params`` -- 参数映射，从项目配置中获取值，支持 ``${sample.*}``、``${config.*}``、``${deps.*}``、``${cmp.*}`` 引用
* ``command`` -- 要执行的命令行（支持多行，使用 ``|``），引用 ``params`` 中定义的变量
* ``resources`` -- 资源配置（CPU、内存、队列等）
* ``annotask`` -- annotask 调度参数
* ``group_by`` -- 分组键，用于交叉引用场景（详见下文）

group_by 声明
~~~~~~~~~~~~~

当任务使用了 ``${sample[field=value].xxx}`` 交叉引用语法时，必须在任务定义中声明 ``group_by``，
告诉框架按哪个字段对样本分组：

.. code-block:: yaml

   call_peak:
     group_by: origin
     params:
       treatment_bam: ./process/align/${sample.sample_name}.bam
       input_bam: ./process/align/${sample[type=input].sample_name}.bam
       name: ${sample.sample_name}
     command: |
       macs2 callpeak -t ${treatment_bam} -c ${input_bam} -n ${name}

``group_by: origin`` 表示按样本的 ``origin`` 字段分组，交叉引用时只在同组内查找。
详见 :doc:`param_syntax` 的层次 1 部分。

resources 配置
~~~~~~~~~~~~~~

.. code-block:: yaml

   resources:
     cpu: 8              # CPU 核数
     mem: 32             # 内存（GB）
     h_vmem: 64          # 硬内存限制（GB），可选
     queue: sci.q        # SGE 队列名，可选
     executor: qsubsge   # 执行模式：qsubsge 或 local
     mode: pe_smp        # SGE 并行环境模式

**executor 选项：**

* ``qsubsge`` -- 通过 annotask 提交到 SGE 集群执行
* ``local`` -- 通过 ata 在本地并行执行

**mode 选项（仅 qsubsge）：**

* ``pe_smp``（默认） -- 使用 ``-pe smp X`` 指定 CPU，内存为单 CPU 内存
* ``num_proc`` -- 使用 ``-l p=X`` 指定 CPU，内存为总内存

annotask 配置
~~~~~~~~~~~~~

``annotask`` 配置节用于声明命令分组和并发参数。当前 ``local`` 执行器会将
``lines``/``threads`` 映射到 ``ata -l``/``ata -t``；``qsubsge`` 执行器仍会映射到
``annotask qsubsge``，并传递 ``project`` 及 SGE 资源参数。

.. code-block:: yaml

   annotask:
     lines: 1            # 每几行命令作为一个任务单元（-l 参数）
     threads: 3           # 最大并发任务数（-t 参数）
     project: PM-001      # 项目名称，支持参数引用

dependencies 配置
-----------------

使用独立的 ``dependencies`` 节定义任务间的依赖关系：

.. code-block:: yaml

   dependencies:
     qc:
       - cellranger        # qc 依赖 cellranger
     statistics:
       - cellranger        # statistics 依赖 cellranger
     merge:
       - qc                # merge 依赖 qc 和 statistics
       - statistics

**规则：**

* 没有列在 ``dependencies`` 中的任务视为无依赖，属于 DAG 第一层
* 依赖关系必须构成有向无环图（DAG），如果存在循环依赖会报错
* 同一层级的任务可以并行执行

任务导入
--------

通过 ``imports`` 导入已安装的外部任务模块：

.. code-block:: yaml

   imports:
     - github.com/user/scrna-tasks/cellranger@v1.2.3
     - github.com/user/scrna-tasks/qc@latest

导入的任务需要先通过 ``annopi install`` 安装。

任务加载优先级
~~~~~~~~~~~~~~

.. list-table::
   :header-rows: 1

   * - 优先级
     - 来源
     - 说明
   * - 1（最高）
     - ``tasks:`` 中直接定义
     - 流程配置中内联的任务定义
   * - 2
     - 本地路径引用
     - ``tasks:`` 中通过 ``path`` 字段引用的本地 task.yml
   * - 3（最低）
     - ``imports:`` 声明
     - 先查项目 ``./tasks/`` 目录，再查全局 ``~/.annopi/tasks/``

同名任务按优先级覆盖，不报错。这允许你在流程配置中覆盖导入模块的默认配置。

**本地路径引用示例：**

.. code-block:: yaml

   tasks:
     cellranger:
       path: ./my_tasks/cellranger    # 从本地路径加载 task.yml
       resources:                      # 可以覆盖 task.yml 中的部分字段
         cpu: 16

完整示例
--------

以下是一个 scRNA-seq 分析流程的完整 ``pipeline.yml``：

.. code-block:: yaml

   name: scRNA_pipeline
   version: 1.0.0

   deps:
     cellranger: /opt/cellranger-8.0.0/bin/cellranger
     cellranger_ref: /our_server/ref/GRCh38
     R: /opt/R-4.3/bin/R

   imports:
     - github.com/user/scrna-tasks/qc@v2.0.0

   tasks:
     cellranger:
       params:
         sample_id: ${sample.sample_id}
         sample_name: ${sample.sample_name}
         ref: ${deps.cellranger_ref}
         fastq_dir: ${config.Para.Para_clean}/${sample.sample_name}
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

     merge:
       params:
         project_id: ${config.Para.Para_project_id}
       command: |
         ${deps.R} merge_samples.R --project ${project_id}
       resources:
         cpu: 4
         mem: 16
         executor: local
       annotask:
         lines: 1
         threads: 1
         project: ${config.Para.Para_project_id}

   dependencies:
     qc:
       - cellranger
     merge:
       - qc
