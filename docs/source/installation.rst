安装
====

前置依赖
--------

执行器
~~~~~~

annopi 根据任务 ``resources.executor`` 配置选择底层执行器：

* ``local`` -- 使用 ``ata`` 在本地并行执行
* ``qsubsge`` -- 使用 `annotask <https://github.com/seqyuan/annotask>`_ 提交到 SGE 集群

请先安装需要的执行器并确保其在系统 PATH 中可用：

.. code-block:: bash

   # 验证 ata（local 执行器）
   ata --help

   # 安装 annotask（qsubsge 执行器，Go 二进制文件）
   # 详见 https://github.com/seqyuan/annotask/blob/main/INSTALL.md

   # 验证 annotask
   annotask --help

.. note::

   旧版本文档中的 ``annotask local`` 已不再是 annopi 的本地运行方式。
   现在 ``resources.executor: local`` 生成 ``ata`` 命令；``resources.executor: qsubsge``
   仍生成 ``annotask qsubsge`` 命令。

PyPI 安装
---------

.. code-block:: bash

   pip install annopi

Poetry 安装
-----------

.. code-block:: bash

   pip install poetry
   poetry add annopi

开发安装
--------

.. code-block:: bash

   git clone https://github.com/seqyuan/annopi.git
   cd annopi
   poetry install

安装完成后验证：

.. code-block:: bash

   # 验证 annopi
   annopi --help

   # 验证 ata
   ata --help

   # 验证 annotask
   annotask --help

依赖
----

annopi 需要以下依赖：

* Python >= 3.10
* click >= 8.0
* pyyaml >= 6.0
* ata（local 执行器，需单独安装）
* annotask（qsubsge 执行器，需单独安装）

这些 Python 依赖在通过 pip 或 poetry 安装时会自动安装。

安装任务模块
------------

annopi 支持从 Git 仓库或本地路径安装可复用的任务模块：

.. code-block:: bash

   # 从 Git 仓库安装（指定版本）
   annopi install github.com/user/scrna-tasks/cellranger@v1.2.3

   # 安装最新版本
   annopi install github.com/user/scrna-tasks/cellranger@latest

   # 从本地路径安装
   annopi install /path/to/namespace/modulename

安装的模块存储在 ``~/.annopi/tasks/`` 下，可通过 ``pipeline.yml`` 的 ``imports`` 导入使用。
详见 :doc:`usage/modules`。
