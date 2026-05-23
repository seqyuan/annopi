Architecture
============

annopi 采用分层模块化架构，每层专注于特定功能。

整体架构
--------

.. code-block:: text

   annopi/
   ├── cli/           # CLI 层 — Click 命令入口
   ├── config/        # 配置解析层 — YAML 配置解析
   ├── generator/     # 任务生成层 — 脚本生成和参数渲染
   ├── executor/      # 执行调度层 — DAG 构建和任务调度
   ├── state/         # 状态管理层 — .sign 检查和日志管理
   └── modules/       # 模块管理层 — 模块安装和版本管理

工作流程
--------

conf 流程
~~~~~~~~~

.. code-block:: text

   annopi conf -p pipeline.yml -c project.yml
       ↓
   pipeline_parser 解析流程配置，处理 import
       ↓
   task_loader 加载任务模块
     优先级：流程自身定义 > 路径引用 > import 导入
       ↓
   project_parser 解析项目配置
       ↓
   param_resolver 解析参数映射，智能检测多样本/比较组
       ↓
   dag_builder 构建 DAG，计算拓扑层级编号
       ↓
   script_generator 生成 {层级}-{序号}-{任务名}.sh
       ↓
   wrapper_generator 生成 {层级}-{序号}-{任务名}.sh.run

run 流程
~~~~~~~~

.. code-block:: text

   annopi run -p pipeline.yml -c project.yml
       ↓
   dag_builder 构建 DAG
       ↓
   调度循环（每 interval 秒轮询）:
     1. .sign 存在                         → done
     2. pending + 依赖全部 done             → 启动任务
       ↓
   退出条件:
     - 所有任务 done → 成功退出(0)
     - 有 failed 且无 running → 失败退出(1)

目录约定
--------

.. code-block:: text

   project_root/
   ├── shell/                    # 生成的执行脚本和状态文件
   │   ├── 1-0-cellranger.sh
   │   ├── 1-0-cellranger.sh.run
   │   ├── 1-0-cellranger.sh.sign    # 成功标记
   │   ├── 1-0-cellranger.sh.log     # 执行器日志
   │   ├── 1-0-cellranger.sh.db      # qsubsge/annotask 数据库（local/ata 无此文件）
   │   └── tasks.yml                 # annopi 状态和时间记录
   ├── process/                  # 各任务输出
   │   ├── cellranger/
   │   └── qc/
   ├── upload/                   # 整理后的最终输出
   │   └── modulename/
   ├── pipeline.yml
   └── project.yml

与执行器的关系
--------------

annopi 是流程编排层，负责：

* 解析 YAML 配置
* 构建 DAG 依赖关系
* 生成多样本脚本
* 按拓扑顺序调度任务

本地任务执行层使用 ``ata``，负责：

* 将多行脚本拆分为并行子任务
* 按 ``annotask.lines`` 分组
* 按 ``annotask.threads`` 控制本地并发数

`annotask <https://github.com/seqyuan/annotask>`_ 仍用于 ``qsubsge`` 执行模式，负责：

* 提交到 SGE 集群执行
* 控制集群资源参数
* 记录子任务状态到 SQLite 数据库
