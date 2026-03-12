CLI Commands
============

annomonitor 提供三个主要命令：``conf``、``run`` 和 ``install``。

annomonitor conf
----------------

从流程配置和项目配置生成执行脚本。``conf`` 阶段是纯静态的：解析配置、校验、生成可审查的 shell 脚本，不执行任何东西。

.. code-block:: bash

   annomonitor conf -p <pipeline.yml> -c <project.yml> [-o <outdir>]

**参数：**

* ``-p, --pipeline`` -- 流程配置文件路径（必需）
* ``-c, --config`` -- 项目配置文件路径（必需）
* ``-o, --outdir`` -- 输出目录，默认为当前目录

内置校验
~~~~~~~~

``conf`` 阶段自动执行配置校验，不需要额外的 validate 命令。校验分为 **error**（阻断生成）和 **warning**（不阻断，只提示）两级。

**校验输出示例：**

.. code-block:: text

   $ annomonitor conf -p pipeline.yml -c project.yml

   [CHECK] task 'cellranger' ... OK
   [CHECK] task 'qc' ... OK
   [CHECK] deps 'cellranger' ... /opt/cellranger-8.0.0/bin/cellranger (from pipeline.yml)
   [CHECK] deps 'cellranger_ref' ... /our_server/ref/GRCh38 (from pipeline.yml)
   [CHECK] deps 'R' ... /opt/R-4.3/bin/R (from task.yml default)
   [WARN]  deps 'R': path '/opt/R-4.3/bin/R' does not exist (may exist on target machine)
   [WARN]  task 'qc': input 'cellranger_outs' expects 'metrics_summary.csv',
           but upstream 'cellranger' does not declare it in outputs.provides
   [CHECK] DAG ... OK (3 tasks, 3 levels)

   Generated 3 task scripts in ./shell/

**校验规则：**

.. list-table::
   :header-rows: 1
   :widths: 50 15 35

   * - 校验项
     - 级别
     - 触发阶段
   * - task.yml 格式合法（有 name、有 command）
     - error
     - 解析 task 时
   * - ``${deps.xxx}`` 引用了未声明的 deps 名
     - error
     - 参数解析时
   * - ``${config.*}`` / ``${sample.*}`` 引用了不存在的字段
     - error
     - 参数解析时
   * - dependencies 引用了不存在的 task 名
     - error
     - DAG 构建时
   * - DAG 有环
     - error
     - DAG 构建时
   * - 声明的 deps 路径不存在
     - warning
     - 脚本生成后
   * - interface.inputs.required_files 在上游未声明
     - warning
     - DAG 构建后

**error** 会阻断脚本生成，必须修复后才能继续。**warning** 只打印提示，不阻断生成 --
因为 conf 可能在与运行环境不同的机器上执行（如本地生成脚本、提交到集群执行），路径不存在是正常情况。

生成的文件
~~~~~~~~~~

``conf`` 命令会在 ``<outdir>/shell/`` 下生成以下文件：

.. code-block:: text

   shell/
   ├── 1-0-cellranger.sh          # 多行命令脚本（每个样本一行）
   ├── 1-0-cellranger.sh.run      # annotask 包装脚本
   ├── 2-0-qc.sh
   ├── 2-0-qc.sh.run
   ├── 2-1-statistics.sh
   ├── 2-1-statistics.sh.run
   ├── 3-0-merge.sh
   └── 3-0-merge.sh.run

文件名前缀格式为 ``{DAG层级}-{层内序号}-{任务名}``：

* 第一个数字表示 DAG 层级（1 = 无依赖的第一层）
* 第二个数字表示同一层内的序号（0 开始）
* 同一层级的任务可以并行执行

**.sh 文件** -- 包含实际的分析命令，每个样本一行：

.. code-block:: bash

   cellranger count --id=ED001 --transcriptome=/path/to/ref --sample=0H
   cellranger count --id=ED002 --transcriptome=/path/to/ref --sample=24H
   cellranger count --id=ED003 --transcriptome=/path/to/ref --sample=48H

**.sh.run 文件** -- annotask 包装脚本，用于提交和执行任务：

.. code-block:: bash

   #!/bin/bash
   set -e

   annotask qsubsge \
     -i ./shell/1-0-cellranger.sh \
     -l 1 \
     -t 3 \
     --project PM-001 \
     --cpu 8 \
     --mem 32 \
     --queue sci.q \
     --mode pe_smp

   touch ./shell/1-0-cellranger.sh.sign

annomonitor run
---------------

按 DAG 依赖关系动态调度执行流程。``run`` 阶段是纯动态的：按 DAG 顺序启动脚本，不关心脚本内容。

.. code-block:: bash

   annomonitor run -p <pipeline.yml> -c <project.yml> [-o <outdir>] [--interval <seconds>]

**参数：**

* ``-p, --pipeline`` -- 流程配置文件路径（必需）
* ``-c, --config`` -- 项目配置文件路径（必需）
* ``-o, --outdir`` -- 输出目录，默认为当前目录
* ``--interval`` -- 轮询间隔秒数，默认 30

执行逻辑
~~~~~~~~

``run`` 命令启动一个调度循环，每隔 ``--interval`` 秒检查一次任务状态：

1. 检查 ``.sign`` 文件 -- 如果存在，标记任务为 ``done``
2. 检查进程存活 -- 如果 ``pipeline.log`` 中记录的 PID 进程还在运行，保持 ``running`` 状态
3. 检查进程死亡 -- 如果 PID 进程已死且无 ``.sign`` 文件，标记为 ``failed``
4. 启动就绪任务 -- 所有依赖已 ``done`` 的任务自动启动
5. 标记阻塞任务 -- 依赖中有 ``failed`` 的任务标记为 ``blocked``

**退出条件：**

* 所有任务 ``done`` -- 成功退出（退出码 0）
* 有 ``failed`` 任务且无 ``running`` 任务 -- 失败退出（退出码 1）

任务状态
~~~~~~~~

.. code-block:: text

   pending  → 等待执行
   running  → 正在执行
   done     → 执行成功
   failed   → 执行失败
   blocked  → 依赖失败，无法执行

断点续跑
~~~~~~~~

再次执行 ``annomonitor run`` 时，已存在 ``.sign`` 文件的任务会被自动跳过。
这意味着：

* 如果某个任务失败，修复问题后重新执行 ``annomonitor run``，已完成的任务不会重跑
* 如果要强制重跑某个任务，删除对应的 ``.sh.sign`` 文件即可

pipeline.log 格式
~~~~~~~~~~~~~~~~~

.. code-block:: text

   task_name            status   pid    start_time           end_time
   1-0-cellranger       done     12345  2026-02-27 10:00:00  2026-02-27 12:30:00
   2-0-qc               running  12389  2026-02-27 12:31:00  -
   2-1-statistics        running  12390  2026-02-27 12:31:00  -
   3-0-merge            pending  -      -                    -

annomonitor install
-------------------

从 Git 仓库或本地路径安装任务模块。

.. code-block:: bash

   # 从 Git 仓库安装（指定版本）
   annomonitor install github.com/user/scrna-tasks/cellranger@v1.2.3

   # 安装最新版本
   annomonitor install github.com/user/scrna-tasks/cellranger@latest

   # 安装整个仓库的所有模块
   annomonitor install github.com/user/scrna-tasks@v1.0.0

   # 从本地路径安装
   annomonitor install /path/to/namespace/modulename

   # 更新已安装模块
   annomonitor install github.com/user/scrna-tasks/cellranger --update

**参数：**

* ``source`` -- 模块路径（位置参数），可以是 Git URL 或本地路径
* ``--update`` -- 更新已安装模块的 latest 版本

版本管理
~~~~~~~~

* ``@vx.x.x`` -- 安装精确版本（对应 Git tag）
* ``@latest`` -- 安装仓库中最新的 tag 版本
* 不指定版本 -- 等同于 ``@latest``

本地存储结构
~~~~~~~~~~~~

安装的模块存储在 ``~/.annomonitor/tasks/`` 下：

.. code-block:: text

   ~/.annomonitor/tasks/
   ├── github.com/
   │   └── user/
   │       └── scrna-tasks/
   │           ├── cellranger/
   │           │   ├── v1.2.3/
   │           │   │   ├── task.yml
   │           │   │   └── scripts/
   │           │   └── latest -> v1.2.3
   │           └── qc/
   │               └── v2.0.0/
   │                   └── task.yml
   └── local/
       └── namespace/
           └── custom_task/
               └── task.yml
