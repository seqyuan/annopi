annomonitor Documentation
==========================

Welcome to annomonitor's documentation!

annomonitor 是一个生物信息学分析流程组织框架，类似于 Snakemake。它使用 YAML 配置文件定义流程和任务，
通过 DAG（有向无环图）管理任务依赖关系，底层使用 `annotask <https://github.com/seqyuan/annotask>`_ 调度并行任务执行，
支持本地和 SGE 集群两种执行模式。

核心特性
--------

* **YAML 驱动** — 流程配置和项目配置均使用 YAML 格式，简洁直观
* **DAG 依赖管理** — 自动解析任务依赖关系，按拓扑顺序调度执行
* **智能参数解析** — 自动检测多样本/比较组模式，为每个样本或比较组生成独立命令
* **断点续跑** — 基于 ``.sign`` 文件检测已完成任务，支持中断后继续执行
* **模块化任务** — 任务可独立开发，通过 ``import`` 组合使用，支持从 Git 仓库安装
* **双模式执行** — 同时支持本地并行和 SGE 集群两种执行环境

.. toctree::
   :maxdepth: 2
   :caption: Contents:

   installation
   quickstart
   usage
   configuration
   api
   changelog

Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
