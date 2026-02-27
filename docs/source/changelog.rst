Changelog
=========

v0.1.0 (2026-02-27)
--------------------

Initial release.

* ``annomonitor conf`` — 从流程配置和项目配置生成执行脚本
* ``annomonitor run`` — 按 DAG 依赖关系动态调度执行
* ``annomonitor install`` — 从 Git 仓库或本地路径安装任务模块
* YAML 驱动的流程和项目配置
* DAG 拓扑排序和层级编号（``1-0-``, ``2-0-``, ``2-1-`` 格式）
* 智能参数解析（自动检测多样本/比较组模式）
* annotask 集成（支持 local 和 qsubsge 模式）
* 断点续跑（基于 ``.sign`` 文件）
* 模块化任务管理（命名空间 + 版本管理）
