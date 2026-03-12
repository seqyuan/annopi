快速开始
========

本节通过一个完整的 2 步流程示例（alignment -> QC），帮助你快速上手 annomonitor。

准备配置文件
------------

annomonitor 使用三类配置文件，分别由不同角色编写：

1. ``task.yml`` -- 模块开发者定义单个分析步骤
2. ``pipeline.yml`` -- 流程开发者编排模块顺序和环境覆盖
3. ``project.yml`` -- 项目运行者提供样本等业务数据

步骤 1：编写 task.yml（模块开发者）
------------------------------------

每个分析模块有自己的 ``task.yml``，声明命令模板、依赖路径默认值和资源需求。

**alignment/task.yml** :

.. code-block:: yaml

   name: alignment
   version: 1.0.0
   description: BWA-MEM2 sequence alignment

   deps:
     - name: bwa_mem2
       default: /opt/bwa-mem2-2.2.1/bwa-mem2
     - name: samtools
       default: /opt/samtools-1.19/bin/samtools
     - name: genome_ref
       default: /nas/public/ref/GRCh38/genome.fa

   interface:
     inputs:
       - name: fastq_dir
         type: directory
         description: "FASTQ 文件所在目录"
     outputs:
       - name: bam_dir
         type: directory
         provides:
           - ${sample_name}.sorted.bam
           - ${sample_name}.sorted.bam.bai

   params:
     sample_name: ${sample.sample_name}
     fastq_dir: ${sample.fastq_dir}

   command: |
     ${deps.bwa_mem2} mem -t 8 ${deps.genome_ref} \
       ${fastq_dir}/${sample_name}_R1.fq.gz \
       ${fastq_dir}/${sample_name}_R2.fq.gz | \
     ${deps.samtools} sort -@ 4 -o ./process/alignment/${sample_name}.sorted.bam
     ${deps.samtools} index ./process/alignment/${sample_name}.sorted.bam

   resources:
     cpu: 8
     mem: 32
     queue: sci.q
     executor: qsubsge
     mode: pe_smp

   annotask:
     lines: 1
     threads: 3

**qc/task.yml** :

.. code-block:: yaml

   name: qc
   version: 1.0.0
   description: BAM quality control with samtools stats

   deps:
     - name: samtools
       default: /opt/samtools-1.19/bin/samtools

   params:
     sample_name: ${sample.sample_name}

   command: |
     ${deps.samtools} stats ./process/alignment/${sample_name}.sorted.bam \
       > ./process/qc/${sample_name}.stats.txt
     ${deps.samtools} flagstat ./process/alignment/${sample_name}.sorted.bam \
       > ./process/qc/${sample_name}.flagstat.txt

   resources:
     cpu: 2
     mem: 8
     executor: local

   annotask:
     lines: 2
     threads: 4

步骤 2：编写 pipeline.yml（流程开发者）
----------------------------------------

流程配置负责编排模块顺序、覆盖 deps 路径、定义依赖关系。

.. code-block:: yaml

   name: wgs_pipeline
   version: 1.0.0

   # 按服务器环境覆盖 deps 路径（只写需要覆盖的）
   deps:
     bwa_mem2: /usr/local/bin/bwa-mem2
     genome_ref: /data/ref/GRCh38/genome.fa
     # samtools 不覆盖，使用 task.yml 中的默认值

   # 导入已安装的任务模块
   imports:
     - github.com/mylab/wgs-tasks/alignment@v1.0.0
     - github.com/mylab/wgs-tasks/qc@v1.0.0

   # 任务间依赖关系
   dependencies:
     qc:
       - alignment

也可以直接在 ``tasks`` 中内联定义任务（不使用 imports），或者同时使用 imports + tasks 覆盖部分配置：

.. code-block:: yaml

   name: wgs_pipeline
   version: 1.0.0

   deps:
     bwa_mem2: /usr/local/bin/bwa-mem2
     genome_ref: /data/ref/GRCh38/genome.fa

   tasks:
     alignment:
       name: alignment
       deps:
         - name: bwa_mem2
           default: /opt/bwa-mem2-2.2.1/bwa-mem2
         - name: samtools
           default: /opt/samtools-1.19/bin/samtools
         - name: genome_ref
           default: /nas/public/ref/GRCh38/genome.fa
       params:
         sample_name: ${sample.sample_name}
         fastq_dir: ${sample.fastq_dir}
       command: |
         ${deps.bwa_mem2} mem -t 8 ${deps.genome_ref} \
           ${fastq_dir}/${sample_name}_R1.fq.gz \
           ${fastq_dir}/${sample_name}_R2.fq.gz | \
         ${deps.samtools} sort -@ 4 -o ./process/alignment/${sample_name}.sorted.bam
         ${deps.samtools} index ./process/alignment/${sample_name}.sorted.bam
       resources:
         cpu: 8
         mem: 32
         queue: sci.q
         executor: qsubsge
         mode: pe_smp
       annotask:
         lines: 1
         threads: 3

     qc:
       name: qc
       deps:
         - name: samtools
           default: /opt/samtools-1.19/bin/samtools
       params:
         sample_name: ${sample.sample_name}
       command: |
         ${deps.samtools} stats ./process/alignment/${sample_name}.sorted.bam \
           > ./process/qc/${sample_name}.stats.txt
         ${deps.samtools} flagstat ./process/alignment/${sample_name}.sorted.bam \
           > ./process/qc/${sample_name}.flagstat.txt
       resources:
         cpu: 2
         mem: 8
         executor: local
       annotask:
         lines: 2
         threads: 4

   dependencies:
     qc:
       - alignment

步骤 3：编写 project.yml（项目运行者）
----------------------------------------

项目配置只包含业务数据：样本信息和全局参数。项目运行者不需要关心 deps 或流程编排。

.. code-block:: yaml

   version: 1.0.0
   product: WGS

   sample:
     - sample_name: PatientA
       fastq_dir: /data/fastq/PatientA
       sex: male
       tissue: blood

     - sample_name: PatientB
       fastq_dir: /data/fastq/PatientB
       sex: female
       tissue: blood

     - sample_name: PatientC
       fastq_dir: /data/fastq/PatientC
       sex: male
       tissue: tumor

.. note::

   ``sample`` 列表是扁平的字典列表，一行 Excel = 一条 sample，一列 = 一个字段。
   这种设计保证项目运行者可以直接从 Excel 表格映射数据，不需要理解嵌套 YAML。

生成执行脚本
------------

运行 ``conf`` 命令，annomonitor 会解析配置、校验参数、生成可审查的 shell 脚本：

.. code-block:: bash

   annomonitor conf -p pipeline.yml -c project.yml -o ./my_project

终端输出：

.. code-block:: text

   [CHECK] task 'alignment' ... OK
   [CHECK] task 'qc' ... OK
   [CHECK] deps 'bwa_mem2' ... /usr/local/bin/bwa-mem2 (from pipeline.yml)
   [CHECK] deps 'samtools' ... /opt/samtools-1.19/bin/samtools (from task.yml default)
   [CHECK] deps 'genome_ref' ... /data/ref/GRCh38/genome.fa (from pipeline.yml)
   [CHECK] DAG ... OK (2 tasks, 2 levels)

   Generated 2 task scripts in ./my_project/shell/

生成的文件结构：

.. code-block:: text

   my_project/shell/
   ├── 1-0-alignment.sh           # 每个样本一行命令
   ├── 1-0-alignment.sh.run       # annotask 包装脚本
   ├── 2-0-qc.sh
   └── 2-0-qc.sh.run

查看生成的命令脚本
~~~~~~~~~~~~~~~~~~

**1-0-alignment.sh** -- 可以直接阅读、审查、甚至手动修改：

.. code-block:: bash

   /usr/local/bin/bwa-mem2 mem -t 8 /data/ref/GRCh38/genome.fa /data/fastq/PatientA/PatientA_R1.fq.gz /data/fastq/PatientA/PatientA_R2.fq.gz | /opt/samtools-1.19/bin/samtools sort -@ 4 -o ./process/alignment/PatientA.sorted.bam
   /usr/local/bin/bwa-mem2 mem -t 8 /data/ref/GRCh38/genome.fa /data/fastq/PatientB/PatientB_R1.fq.gz /data/fastq/PatientB/PatientB_R2.fq.gz | /opt/samtools-1.19/bin/samtools sort -@ 4 -o ./process/alignment/PatientB.sorted.bam
   /usr/local/bin/bwa-mem2 mem -t 8 /data/ref/GRCh38/genome.fa /data/fastq/PatientC/PatientC_R1.fq.gz /data/fastq/PatientC/PatientC_R2.fq.gz | /opt/samtools-1.19/bin/samtools sort -@ 4 -o ./process/alignment/PatientC.sorted.bam

注意：``${deps.bwa_mem2}`` 已被替换为 pipeline.yml 覆盖后的路径 ``/usr/local/bin/bwa-mem2``，
``${deps.samtools}`` 使用了 task.yml 的默认值 ``/opt/samtools-1.19/bin/samtools``。

**1-0-alignment.sh.run** -- annotask 包装脚本：

.. code-block:: bash

   #!/bin/bash
   set -e

   annotask qsubsge \
     -i ./shell/1-0-alignment.sh \
     -l 1 \
     -t 3 \
     --project my_project \
     --cpu 8 \
     --mem 32 \
     --queue sci.q \
     --mode pe_smp

   touch ./shell/1-0-alignment.sh.sign

执行流程
--------

.. code-block:: bash

   annomonitor run -p pipeline.yml -c project.yml -o ./my_project

annomonitor 按 DAG 依赖关系自动调度：

1. 启动 ``1-0-alignment`` （无依赖，DAG 第一层）
2. ``alignment`` 完成后（``.sign`` 文件出现），自动启动 ``2-0-qc``
3. 所有任务完成后退出

运行过程中的文件变化：

.. code-block:: text

   my_project/shell/
   ├── 1-0-alignment.sh
   ├── 1-0-alignment.sh.run
   ├── 1-0-alignment.sh.sign        # alignment 完成后出现
   ├── 1-0-alignment.sh.log         # annotask 执行日志
   ├── 2-0-qc.sh
   ├── 2-0-qc.sh.run
   ├── 2-0-qc.sh.sign              # qc 完成后出现
   ├── 2-0-qc.sh.log
   └── pipeline.log                 # annomonitor 状态日志

断点续跑
--------

如果流程中途失败（例如 qc 步骤失败），修复问题后再次运行相同命令：

.. code-block:: bash

   annomonitor run -p pipeline.yml -c project.yml -o ./my_project

annomonitor 会自动跳过已完成的任务：

- ``1-0-alignment.sh.sign`` 存在 -> alignment 标记为 ``done``，跳过
- ``2-0-qc.sh.sign`` 不存在 -> 重新执行 qc

.. tip::

   如果需要强制重跑某个已完成的任务，只需删除对应的 ``.sign`` 文件：

   .. code-block:: bash

      rm ./my_project/shell/1-0-alignment.sh.sign

   下次 ``run`` 时 alignment 会被重新执行。

下一步
------

- :doc:`design` -- 了解 annomonitor 的设计哲学和关键决策
- :doc:`usage` -- 详细的配置语法和命令参考
- :doc:`configuration` -- 架构和工作流程详解
