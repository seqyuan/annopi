Installation
============

前置依赖
--------

annomonitor 依赖 `annotask <https://github.com/seqyuan/annotask>`_ 作为底层任务调度器。
请先安装 annotask 并确保其在系统 PATH 中可用：

.. code-block:: bash

   # 安装 annotask（Go 二进制文件）
   # 详见 https://github.com/seqyuan/annotask/blob/main/INSTALL.md

   # 验证安装
   annotask --help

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

依赖
----

annomonitor 需要以下依赖：

* Python >= 3.10
* click >= 8.0
* pyyaml >= 6.0
* annotask（外部二进制，需单独安装）

这些 Python 依赖在通过 pip 或 poetry 安装时会自动安装。
