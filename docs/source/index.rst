annopi -- 生信分析流程编排框架
======================================

annopi 是一个生物信息学分析流程编排框架。它使用 YAML 配置文件定义流程和任务，
通过 DAG（有向无环图）管理任务依赖关系，底层按执行模式选择运行器：
本地执行使用 ``ata``，SGE 集群执行仍使用 `annotask <https://github.com/seqyuan/annotask>`_ 的 ``qsubsge`` 模式。

设计哲学
--------

annopi 的所有设计围绕三条铁律展开：

**易** -- 所有设计以减少开发者和使用者的心智负担为前提。能少写一行配置就少写一行，能少记一个概念就少一个概念。

**模块独立** -- 模块能独立开发、独立配置、独立运行、独立排查。生成的 ``.sh`` 是人可读的完整脚本，不依赖框架也能手动执行。

**流程 = 编排** -- 流程只负责模块的运行顺序和参数传递，不侵入模块内部逻辑。``pipeline.yml`` 的 ``dependencies`` 定义 DAG 拓扑，仅此而已。

核心特性
--------

* **YAML 驱动** -- 三类配置文件（``task.yml``, ``pipeline.yml``, ``project.yml``）各司其职，角色清晰
* **统一 deps 概念** -- 软件路径和数据库路径统一为 ``deps``，三层优先级覆盖：task.yml default -> pipeline.yml 覆盖 -> 无则报错
* **三层参数展开** -- 按需启用：``${sample.xxx}`` 单样本 -> ``${sample[f=v].xxx}`` 组内关联 -> ``${cmp.xxx}`` 比较组
* **conf/run 分离** -- ``conf`` 纯静态生成可审查脚本，``run`` 纯动态调度执行
* **DAG 依赖管理** -- 自动解析任务依赖关系，按拓扑顺序调度，同层任务并行执行
* **内置校验** -- 校验嵌入 ``conf`` 阶段，error 阻断生成，warning 提示潜在问题
* **断点续跑** -- 基于 ``.sign`` 文件检测已完成任务，中断后再次运行自动跳过
* **模块化任务** -- 任务可独立开发，通过 ``import`` 组合使用，支持从 Git 仓库安装
* **双模式执行** -- 本地并行使用 ``ata``，SGE 集群提交使用 ``annotask qsubsge``

快速体验
--------

.. code-block:: bash

   # 1. 生成执行脚本（纯静态，可审查）
   annopi conf -p pipeline.yml -c project.yml -o ./my_project

   # 2. 查看生成的脚本
   cat ./my_project/shell/1-0-alignment.sh

   # 3. 按 DAG 顺序动态调度执行
   annopi run -p pipeline.yml -c project.yml -o ./my_project

   # 4. 中断后断点续跑（自动跳过已完成任务）
   annopi run -p pipeline.yml -c project.yml -o ./my_project

详细示例请参阅 :doc:`quickstart`。

.. toctree::
   :maxdepth: 2
   :caption: 目录

   installation
   quickstart
   design
   usage
   scenarios
   configuration
   api
   changelog


Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
