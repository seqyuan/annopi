Architecture
============

annomonitor 采用分层模块化架构，每层专注于特定功能。

整体架构
--------

.. code-block:: text

   annomonitor/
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

   annomonitor conf -p pipeline.yml -c project.yml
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

   annomonitor run -p pipeline.yml -c project.yml
       ↓
   dag_builder 构建 DAG
       ↓
   调度循环（每 interval 秒轮询）:
     1. .sign 存在                         → done
     2. log 中有 pid 且进程活着             → running
     3. log 中有 pid 但进程已死 + 无 .sign  → failed
     4. pending + 依赖全部 done             → 启动任务
     5. 依赖中有 failed                     → blocked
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
   │   ├── 1-0-cellranger.sh.log     # annotask 日志
   │   ├── 1-0-cellranger.sh.db      # annotask 数据库
   │   └── pipeline.log              # annomonitor 状态日志
   ├── process/                  # 各任务输出
   │   ├── cellranger/
   │   └── qc/
   ├── upload/                   # 整理后的最终输出
   │   └── modulename/
   ├── pipeline.yml
   └── project.yml

与 annotask 的关系
------------------

annomonitor 是流程编排层，负责：

* 解析 YAML 配置
* 构建 DAG 依赖关系
* 生成多样本脚本
* 按拓扑顺序调度任务

`annotask <https://github.com/seqyuan/annotask>`_ 是任务执行层，负责：

* 将多行脚本拆分为并行子任务
* 控制并发数和资源分配
* 自动重试和内存自适应
* 提交到本地或 SGE 集群执行
* 记录子任务状态到 SQLite 数据库
