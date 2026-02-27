Task Modules
============

annomonitor 支持模块化的任务开发，每个任务可以独立开发并发布到 Git 仓库，
供不同流程复用。

模块结构
--------

一个任务模块包含一个 ``task.yml`` 文件和可选的辅助脚本：

.. code-block:: text

   cellranger/
   ├── task.yml                # 任务定义
   └── scripts/                # 可选：辅助脚本
       └── wrapper.sh

task.yml 格式
~~~~~~~~~~~~~

.. code-block:: yaml

   name: cellranger
   version: 1.2.3
   description: 10X Genomics Cell Ranger count

   inputs:
     - fastq_dir
   outputs:
     - outs/filtered_feature_bc_matrix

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

   scripts:
     - scripts/wrapper.sh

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

导入的模块可以直接在 ``dependencies`` 中引用。如果需要覆盖导入模块的某些配置，
可以在 ``tasks`` 中重新定义同名任务：

.. code-block:: yaml

   imports:
     - github.com/user/scrna-tasks/cellranger@v1.2.3

   tasks:
     cellranger:
       # 覆盖导入模块的资源配置
       resources:
         cpu: 16          # 使用更多 CPU
         mem: 64
         executor: local  # 改为本地执行

开发模块
--------

1. 创建任务目录和 ``task.yml``
2. 编写命令行模板，使用 ``${...}`` 引用参数
3. 在本地测试：将任务定义直接写在 ``pipeline.yml`` 的 ``tasks`` 中
4. 发布到 Git 仓库并打 tag
5. 其他用户通过 ``annomonitor install`` 安装使用
