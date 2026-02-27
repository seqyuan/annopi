Pipeline Configuration
======================

流程配置文件定义了分析流程中的任务、资源需求和任务间的依赖关系。

基本结构
--------

.. code-block:: yaml

   name: scRNA_pipeline
   version: 1.0.0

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

字段说明
--------

* ``name`` — 流程名称
* ``version`` — 流程版本
* ``imports`` — 导入的外部任务模块列表
* ``tasks`` — 任务定义（可选，与 import 的模块配合使用）
* ``dependencies`` — 任务间依赖关系

任务定义
--------

每个任务可以包含以下字段：

.. code-block:: yaml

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

**字段说明：**

* ``name`` — 任务名称
* ``inputs`` — 输入文件/目录列表
* ``outputs`` — 输出文件/目录列表
* ``params`` — 参数映射，从项目配置中获取值
* ``command`` — 要执行的命令行（支持多行，使用 ``|``）
* ``resources`` — 资源配置
* ``annotask`` — annotask 调度参数

resources 配置
~~~~~~~~~~~~~~

.. code-block:: yaml

   resources:
     cpu: 8              # CPU 核数
     mem: 32             # 内存（GB）
     h_vmem: 64          # 硬内存限制（GB），可选
     queue: sci.q        # SGE 队列名，可选
     executor: qsubsge   # 执行模式：qsubsge 或 local
     mode: pe_smp        # SGE 并行环境模式：pe_smp 或 num_proc

**executor 选项：**

* ``qsubsge`` — 通过 annotask 提交到 SGE 集群执行
* ``local`` — 通过 annotask 在本地并行执行

**mode 选项（仅 qsubsge）：**

* ``pe_smp``（默认） — 使用 ``-pe smp X`` 指定 CPU，内存为单 CPU 内存
* ``num_proc`` — 使用 ``-l p=X`` 指定 CPU，内存为总内存

annotask 配置
~~~~~~~~~~~~~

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
     merge:
       - qc                # merge 依赖 qc 和 statistics
       - statistics

* 没有列在 ``dependencies`` 中的任务视为无依赖，属于 DAG 第一层
* 依赖关系必须构成有向无环图（DAG），如果存在循环依赖会报错
* 同一层级的任务可以并行执行

任务导入
--------

通过 ``imports`` 导入外部任务模块：

.. code-block:: yaml

   imports:
     - github.com/user/scrna-tasks/cellranger@v1.2.3
     - github.com/user/scrna-tasks/qc@latest

导入的任务需要先通过 ``annomonitor install`` 安装。

**任务加载优先级：**

1. 流程配置 ``tasks:`` 中直接定义的任务（最高优先级）
2. 本地路径引用的任务模块
3. ``imports:`` 声明的模块（先查项目 ``./tasks/``，再查全局 ``~/.annomonitor/tasks/``）

同名任务按优先级覆盖，不报错。这允许你在流程配置中覆盖导入模块的默认配置。
