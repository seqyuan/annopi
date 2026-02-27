Parameter Syntax
================

annomonitor 使用 ``${...}`` 语法在任务定义中引用项目配置的参数。

参数引用类型
------------

全局参数引用
~~~~~~~~~~~~

引用项目配置中的全局参数，使用 ``${config.节名.字段名}`` 格式：

.. code-block:: yaml

   params:
     ref: ${config.Para.Para_ref}
     species: ${config.Para.Para_species}

该引用会被替换为项目配置中对应的值。

样本参数引用
~~~~~~~~~~~~

引用样本级参数，使用 ``${sample.字段名}`` 格式：

.. code-block:: yaml

   params:
     sample_name: ${sample.sample_name}
     sample_id: ${sample.sample_id}

当检测到 ``${sample.*}`` 引用时，annomonitor 会自动为项目配置中的 **每个样本** 生成一行命令。

比较组参数引用
~~~~~~~~~~~~~~

引用比较组参数，使用 ``${cmp.字段名}`` 格式：

.. code-block:: yaml

   params:
     case: ${cmp.case}
     control: ${cmp.control}

当检测到 ``${cmp.*}`` 引用时，annomonitor 会自动为项目配置中的 **每个比较组** 生成一行命令。

智能检测规则
------------

annomonitor 根据任务参数中的引用类型自动检测执行模式：

* 包含 ``${sample.*}`` → **多样本模式**，为每个样本生成一行命令
* 包含 ``${cmp.*}`` → **多比较组模式**，为每个比较组生成一行命令
* 都不包含 → **单命令模式**，生成一行命令
* 同时包含 ``${sample.*}`` 和 ``${cmp.*}`` → **报错**，不允许混用

命令渲染
--------

``params`` 中定义的参数映射会先被解析，然后在 ``command`` 中替换：

.. code-block:: yaml

   params:
     sample_name: ${sample.sample_name}
     ref: ${config.Para.Para_ref}
   command: |
     cellranger count --id=${sample_name} --ref=${ref}

对于 3 个样本（0H, 24H, 48H），生成的脚本为：

.. code-block:: bash

   cellranger count --id=0H --ref=/path/to/ref
   cellranger count --id=24H --ref=/path/to/ref
   cellranger count --id=48H --ref=/path/to/ref

路径解析规则
------------

* **绝对路径** — 直接使用，不做任何处理
* **相对路径** — 相对于任务模块所在目录解析

在 ``command`` 中的路径引用可以混合使用绝对路径和参数引用：

.. code-block:: yaml

   command: |
     script.py \
       --input ${config.Para.Para_clean}/${sample_name} \
       --output ./process/cellranger/${sample_name}/outs
