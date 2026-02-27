Project Configuration
=====================

项目配置文件定义了具体项目的样本信息、比较组和分析参数。
参见 ``example/conf.yml`` 获取完整示例。

基本结构
--------

.. code-block:: yaml

   version: 1.0.0
   product: 10XGenomics

   sample:
     - sample_name: "0H"
       sample_id: ED261633778
       group: CTRL
       # ... 更多字段

   cmp:
     group:
       - case: Perfu24h
         control: CTRL

   Para:
     Para_ref: /path/to/reference
     Para_clean: /path/to/fastq
     Para_project_id: PM-001

   Combine:
     - CTRL
     - Perfu24h

sample 配置
-----------

样本列表，每个样本包含以下字段：

.. code-block:: yaml

   sample:
     - sample_name: "0H"
       sample_id: ED261633778
       scientific_name: other
       description: 猪肝脏正常样品
       report_name: CTRL
       group: CTRL
       tissue: 肝脏
       condition: control
       project_id: PM-001

所有字段均可在流程配置中通过 ``${sample.字段名}`` 引用。
当任务参数引用了 ``${sample.*}`` 时，annomonitor 会自动为每个样本生成一行命令。

cmp 配置
--------

比较组定义：

.. code-block:: yaml

   cmp:
     group:
       - case: Perfu24h
         control: CTRL
       - case: Perfu48h
         control: CTRL
       - case: Perfu48h
         control: Perfu24h

在流程配置中通过 ``${cmp.case}`` 和 ``${cmp.control}`` 引用。
当任务参数引用了 ``${cmp.*}`` 时，annomonitor 会自动为每个比较组生成一行命令。

Para 配置
---------

全局分析参数：

.. code-block:: yaml

   Para:
     Para_ref: /path/to/reference
     Para_clean: /path/to/fastq
     Para_project_id: PM-001
     Para_species: Sus_scrofa.Sscrofa11.1.90.chr
     Para_mt: 20
     Para_hb: 5
     Para_min_nFeature: 200
     Para_max_nFeature: 10000

在流程配置中通过 ``${config.Para.字段名}`` 引用，例如 ``${config.Para.Para_ref}``。

Combine 配置
------------

样本分组列表：

.. code-block:: yaml

   Combine:
     - CTRL
     - Perfu24h
     - Perfu48h

可在流程配置中通过 ``${config.Combine}`` 引用。
