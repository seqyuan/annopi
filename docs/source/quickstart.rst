Quick Start
===========

本节展示一个完整的使用示例，帮助你快速上手 annomonitor。

准备项目配置
------------

创建项目配置文件 ``project.yml``，定义样本信息、比较组和分析参数：

.. code-block:: yaml

   version: 1.0.0
   product: 10XGenomics

   sample:
     - sample_name: "0H"
       sample_id: ED261633778
       scientific_name: other
       description: 猪肝脏正常样品
       report_name: CTRL
       group: CTRL
       tissue: 肝脏
       condition: control
       project_id: PM-001

     - sample_name: "24H"
       sample_id: ED261633779
       scientific_name: other
       description: 猪肝脏灌流样品
       report_name: Perfu24h
       group: Perfu24h
       tissue: 肝脏
       condition: 灌流24h
       project_id: PM-001

   cmp:
     group:
       - case: Perfu24h
         control: CTRL

   Para:
     Para_ref: /path/to/reference
     Para_clean: /path/to/fastq
     Para_project_id: PM-001

准备流程配置
------------

创建流程配置文件 ``pipeline.yml``，定义任务和依赖关系：

.. code-block:: yaml

   name: scRNA_pipeline
   version: 1.0.0

   tasks:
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
       command: |
         cellranger count \
           --id=${sample_id} \
           --transcriptome=${ref} \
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

     qc:
       name: qc
       params:
         sample_name: ${sample.sample_name}
       command: |
         qc_script.py --input ./process/cellranger/${sample_name}/outs
       resources:
         cpu: 4
         mem: 16
         executor: local
       annotask:
         lines: 2
         threads: 5

   dependencies:
     qc:
       - cellranger

生成执行脚本
------------

.. code-block:: bash

   annomonitor conf -p pipeline.yml -c project.yml -o ./my_project

这将在 ``./my_project/shell/`` 下生成以下文件：

.. code-block:: text

   my_project/shell/
   ├── 1-0-cellranger.sh          # 每个样本一行命令
   ├── 1-0-cellranger.sh.run      # annotask 包装脚本
   ├── 2-0-qc.sh
   ├── 2-0-qc.sh.run
   └── pipeline.log               # 运行时状态日志

其中 ``1-0-cellranger.sh`` 的内容为：

.. code-block:: bash

   cellranger count --id=ED261633778 --transcriptome=/path/to/reference --sample=0H
   cellranger count --id=ED261633779 --transcriptome=/path/to/reference --sample=24H

执行流程
--------

.. code-block:: bash

   annomonitor run -p pipeline.yml -c project.yml -o ./my_project

annomonitor 会按照 DAG 依赖关系自动调度任务：

1. 先启动 ``1-0-cellranger`` （无依赖）
2. ``cellranger`` 完成后自动启动 ``2-0-qc``
3. 所有任务完成后退出

断点续跑
~~~~~~~~

如果流程中途失败，修复问题后再次运行相同命令：

.. code-block:: bash

   annomonitor run -p pipeline.yml -c project.yml -o ./my_project

annomonitor 会自动跳过已完成的任务（通过检查 ``.sign`` 文件），只执行未完成的任务。
