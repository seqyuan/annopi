Task Modules
============

annomonitor 支持模块化的任务开发，每个任务可以独立开发并发布到 Git 仓库，
供不同流程复用。

.. important::

   **模块独立性原则：** 模块能独立开发、独立配置、独立运行、独立排查。

   检验标准：把一个模块目录单独拷给别人，对方能否在不安装 annomonitor 的情况下理解并运行它？

模块结构
--------

一个任务模块包含一个 ``task.yml`` 文件和可选的辅助脚本：

.. code-block:: text

   cellranger/
   ├── task.yml                # 任务定义
   └── scripts/                # 可选：辅助脚本
       └── wrapper.sh

task.yml 格式
-------------

.. code-block:: yaml

   name: cellranger
   version: 1.2.3
   description: 10X Genomics Cell Ranger count

   deps:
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

   scripts:
     - scripts/wrapper.sh

**字段说明：**

* ``name`` -- 任务名称（必需）
* ``version`` -- 任务版本
* ``description`` -- 任务描述
* ``deps`` -- 依赖声明列表
* ``interface`` -- 输入输出接口声明（文档用途）
* ``params`` -- 参数映射
* ``command`` -- 命令模板（必需）
* ``resources`` -- 资源需求
* ``annotask`` -- 调度参数
* ``scripts`` -- 附带的辅助脚本

deps 声明
~~~~~~~~~

``deps`` 用于声明模块所需的软件和数据库，每项包含名称和默认路径：

.. code-block:: yaml

   deps:
     - name: cellranger
       default: /opt/cellranger-7.2.0/bin/cellranger
     - name: cellranger_ref
       default: /nas/public/ref/GRCh38
     - name: samtools
       default: /opt/samtools-1.17/bin/samtools

**三层优先级：**

.. list-table::
   :header-rows: 1

   * - 优先级
     - 来源
     - 说明
   * - 1（最低）
     - ``task.yml`` 的 ``deps[].default``
     - 模块开发者的开发环境默认值
   * - 2（覆盖）
     - ``pipeline.yml`` 的 ``deps``
     - 流程开发者按目标服务器覆盖
   * - 3（报错）
     - 无
     - 命令中引用了 ``${deps.xxx}`` 但未在任何地方声明则报错

**设计要点：**

* 模块开发者只需提供自己开发环境的默认路径
* 流程开发者在 ``pipeline.yml`` 中按目标服务器覆盖需要改的路径
* 项目运行者完全不需要关心 deps
* 多个模块声明同名 deps 表示同一个东西（如都声明 ``samtools``），``pipeline.yml`` 只需配一次
* 如果确实需要不同版本，起不同名字：

.. code-block:: yaml

   deps:
     - name: samtools_v117
       default: /opt/samtools-1.17/bin/samtools
     - name: samtools_v119
       default: /opt/samtools-1.19/bin/samtools

**在 command 中引用：**

.. code-block:: yaml

   command: |
     ${deps.cellranger} count --transcriptome=${deps.cellranger_ref}

interface 声明
~~~~~~~~~~~~~~

``interface`` 用于声明模块的输入输出接口，**仅作为文档**，帮助流程开发者理解模块需要什么输入、产出什么输出。

.. code-block:: yaml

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

**interface 的用途：**

.. list-table::
   :header-rows: 1

   * - 用途
     - 是否实现
   * - 给人看的文档（模块需要什么输入、产出什么输出）
     - **是**
   * - ``conf`` 阶段交叉校验（上游 provides 是否覆盖下游 required_files），以 warning 提示
     - **可选**
   * - 自动推导路径、自动传递参数
     - **不做**

**设计原则：** 输入传目录（简单），通过 interface 声明目录内应有的文件（给人看）。
上游输出结构变化时不需要修改下游 pipeline 配置。interface 不参与参数传递 --
参数传递靠 ``pipeline.yml`` 中的显式路径绑定。

安装模块
--------

从 Git 仓库安装
~~~~~~~~~~~~~~~~

.. code-block:: bash

   # 安装精确版本
   annomonitor install github.com/user/scrna-tasks/cellranger@v1.2.3

   # 安装最新版本
   annomonitor install github.com/user/scrna-tasks/cellranger@latest

   # 不指定版本，等同于 @latest
   annomonitor install github.com/user/scrna-tasks/cellranger

   # 更新已安装模块
   annomonitor install github.com/user/scrna-tasks/cellranger --update

从本地路径安装
~~~~~~~~~~~~~~

.. code-block:: bash

   annomonitor install /path/to/namespace/modulename

命名空间
--------

模块使用完整 URL 路径作为命名空间，避免不同仓库中同名模块的冲突：

.. code-block:: text

   github.com/user/scrna-tasks/cellranger   → 命名空间: user/scrna-tasks/cellranger
   github.com/lab/bulk-tasks/cellranger     → 命名空间: lab/bulk-tasks/cellranger

在流程配置中导入时使用完整路径：

.. code-block:: yaml

   imports:
     - github.com/user/scrna-tasks/cellranger@v1.2.3

使用模块
--------

在流程配置中通过 ``imports`` 导入已安装的模块：

.. code-block:: yaml

   imports:
     - github.com/user/scrna-tasks/cellranger@v1.2.3
     - github.com/user/scrna-tasks/qc@latest

   dependencies:
     qc:
       - cellranger

如果需要覆盖导入模块的某些配置，可以在 ``tasks`` 中重新定义同名任务：

.. code-block:: yaml

   imports:
     - github.com/user/scrna-tasks/cellranger@v1.2.3

   tasks:
     cellranger:
       # 覆盖导入模块的资源配置
       resources:
         cpu: 16
         mem: 64
         executor: local

开发模块
--------

1. 创建任务目录和 ``task.yml``
2. 声明 ``deps`` -- 列出模块所需的软件和数据库及其默认路径
3. 声明 ``interface`` -- 描述输入输出接口（给人看的文档）
4. 编写 ``command`` 模板，使用 ``${deps.xxx}`` 引用软件路径，``${sample.*}`` 等引用参数
5. 在本地测试：将任务定义直接写在 ``pipeline.yml`` 的 ``tasks`` 中
6. 发布到 Git 仓库并打 tag
7. 其他用户通过 ``annomonitor install`` 安装使用

完整 task.yml 示例
~~~~~~~~~~~~~~~~~~

以下是一个 QC 模块的完整 ``task.yml``：

.. code-block:: yaml

   name: qc
   version: 2.0.0
   description: Single-cell RNA-seq quality control

   deps:
     - name: R
       default: /opt/R-4.3/bin/R
     - name: qc_script
       default: /opt/scrna-tools/qc.R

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
