更新日志
========

v0.2.0 (2026-03-11)
--------------------

新特性
~~~~~~

* **统一 deps 概念** -- 将原先分离的 software 和 database 合并为统一的 ``deps``。
  一个概念取代两个，减少心智负担。支持三层优先级覆盖：
  task.yml ``deps.default`` -> pipeline.yml ``deps`` 覆盖 -> 无则 error 阻断。
  command 中使用 ``${deps.xxx}`` 引用。

* **三层参数展开** -- 按需递进的样本关联设计：

  - 层次 0：``${sample.xxx}`` -- 每个样本一行命令（覆盖 alignment, QC, C4, VDJ 等）
  - 层次 1：``${sample[field=value].xxx}`` + ``group_by`` -- 同组内引用关联样本（覆盖 ChIP-seq）
  - 层次 2：``${cmp.xxx}`` + ``by`` 字段 -- 每个比较组一行命令（覆盖 RNA-seq DEG）
  - 可选字段语法 ``${sample.xxx? 内容}`` -- 字段存在则展开，不存在则整段删除

* **内置校验框架** -- 校验嵌入 ``conf`` 阶段，无需单独的 validate 命令：

  - ``${deps.xxx}`` 引用未声明的 deps -> error 阻断
  - ``${config.*}`` / ``${sample.*}`` 引用不存在的字段 -> error 阻断
  - 声明的 deps 路径不存在 -> warning 提示（目标机器上可能存在）
  - interface 交叉校验 -> warning 提示

* **TaskLoader 优先级 2** -- 补全本地路径引用的任务加载。
  三级优先级完整实现：流程内联定义 > 本地路径引用 > imports 导入。

修正
~~~~

* ``wrapper_generator.py`` -- local 模式改为 ``annotask local`` 子命令，
  移除 local 模式下的 ``--cpu/--mem/--queue`` 等 qsubsge 专属参数
* ``wrapper_generator.py`` -- qsubsge 模式新增 ``--hostname`` 支持
* wrapper 脚本增加 ``chmod 755``
* 修复 ``${config.*}`` 引用在 annotask options 中的解析问题

v0.1.0 (2026-02-27)
--------------------

初始发布。

* ``annomonitor conf`` -- 从流程配置和项目配置生成执行脚本
* ``annomonitor run`` -- 按 DAG 依赖关系动态调度执行
* ``annomonitor install`` -- 从 Git 仓库或本地路径安装任务模块
* YAML 驱动的流程和项目配置
* DAG 拓扑排序和层级编号（``1-0-``, ``2-0-``, ``2-1-`` 格式）
* 智能参数解析（自动检测多样本/比较组模式）
* annotask 集成（支持 local 和 qsubsge 模式）
* 断点续跑（基于 ``.sign`` 文件）
* 模块化任务管理（命名空间 + 版本管理）
