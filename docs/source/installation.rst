安装
====

前置依赖
--------

annotask
~~~~~~~~

annomonitor 依赖 `annotask <https://github.com/seqyuan/annotask>`_ 作为底层任务调度器。
annotask 是 Go 编写的并行任务执行工具，负责将多行脚本拆分为并行子任务，
支持本地并行和 SGE 集群两种执行模式。

请先安装 annotask 并确保其在系统 PATH 中可用：

.. code-block:: bash

   # 安装 annotask（Go 二进制文件）
   # 详见 https://github.com/seqyuan/annotask/blob/main/INSTALL.md

   # 验证安装
   annotask --help

.. note::

   annotask 提供两种执行子命令：

   - ``annotask local`` -- 本地并行执行
   - ``annotask qsubsge`` -- 提交到 SGE 集群执行

   annomonitor 会根据任务 ``resources.executor`` 配置自动选择对应的子命令。

PyPI 安装
---------

.. code-block:: bash

   pip install annomonitor

Poetry 安装
-----------

.. code-block:: bash

   pip install poetry
   poetry add annomonitor

开发安装
--------

.. code-block:: bash

   git clone https://github.com/seqyuan/annomonitor.git
   cd annomonitor
   poetry install

安装完成后验证：

.. code-block:: bash

   # 验证 annomonitor
   annomonitor --help

   # 验证 annotask
   annotask --help

依赖
----

annomonitor 需要以下依赖：

* Python >= 3.10
* click >= 8.0
* pyyaml >= 6.0
* annotask（外部 Go 二进制，需单独安装）

这些 Python 依赖在通过 pip 或 poetry 安装时会自动安装。

安装任务模块
------------

annomonitor 支持从 Git 仓库或本地路径安装可复用的任务模块：

.. code-block:: bash

   # 从 Git 仓库安装（指定版本）
   annomonitor install github.com/user/scrna-tasks/cellranger@v1.2.3

   # 安装最新版本
   annomonitor install github.com/user/scrna-tasks/cellranger@latest

   # 从本地路径安装
   annomonitor install /path/to/namespace/modulename

安装的模块存储在 ``~/.annomonitor/tasks/`` 下，可通过 ``pipeline.yml`` 的 ``imports`` 导入使用。
详见 :doc:`usage/modules`。
