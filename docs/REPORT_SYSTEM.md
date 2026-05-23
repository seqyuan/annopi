# annopi 报告系统设计

本文档描述 annopi 的报告生成机制。

---

## 设计原则

**报告生成就是普通的 task**，通过 `depends` 字段声明依赖关系。

---

## 核心机制

### 1. 报告作为普通任务

在 `pipeline.yml` 中，报告任务和其他任务没有区别：

```yaml
tasks:
  cellranger:
    command: cellranger count --id=${sample.id} ...

  cellranger_report:
    command: |
      annopi report \
        ~/.annopi/tasks/cellranger/v1.0.0/report.rst.j2 \
        report/source/cellranger.rst \
        --data upload/cellranger \
        --var project_name=${config.Para.project_name} \
        --var description="${config.Para.description}"
    depends: [cellranger]

  qc:
    command: fastqc ...

  qc_report:
    command: |
      annopi report \
        ~/.annopi/tasks/qc/v1.0.0/report.rst.j2 \
        report/source/qc.rst \
        --data upload/qc \
        --var project_name=${config.Para.project_name}
    depends: [qc]

  final_report:
    command: |
      annopi report \
        templates/index.rst.j2 \
        report/source/index.rst \
        --scan "report/source/*.rst" \
        --var project_name=${config.Para.project_name}
      sphinx-build report/source report/build/html
    depends: [cellranger_report, qc_report]
```

### 2. 模块提供报告模板

任务模块在自己的目录中提供 RST 模板：

```
~/.annopi/tasks/cellranger/v1.0.0/
├── task.yml
└── report.rst.j2          # 报告模板
```

**report.rst.j2 示例**：
```rst
Cellranger Report
=================

Summary
-------

.. csv-table::
   :file: {{ data.tables[0] }}

Results
-------

{% for img in data.images %}
.. image:: ../../upload/cellranger/{{ img }}
   :width: 600px

{% endfor %}
```

### 3. annopi report 命令

```bash
annopi report <template.rst.j2> <output.rst> [--data <path>] [--scan <pattern>] [--var key=value]
```

**功能**：
- 扫描 `--data` 目录，提取文件列表
- 渲染 Jinja2 模板到 RST 文件
- 支持 `--scan` 扫描已有报告（用于总报告）
- 支持 `--var` 传递外部变量（如 project_name、description 等）

**数据结构**：

`--data` 扫描后提供的变量：
```python
data = {
    'tables': ['summary.csv', 'metrics.tsv'],  # .csv/.tsv/.txt 文件
    'images': ['plot1.png', 'plot2.jpg'],      # 图片文件
    'files': ['summary.csv', 'plot1.png', ...]  # 所有文件
}
```

**外部变量**：

通过 `--var` 传递的变量可在模板中直接使用：
```bash
annopi report template.rst.j2 output.rst \
  --data upload/cellranger \
  --var project_name=${config.Para.project_name} \
  --var description="My analysis"
```

模板中使用：
```jinja2
Project: {{ project_name }}
Description: {{ description }}
```

---

## 目录结构

```
project/
├── shell/                    # 执行脚本
│   ├── 1-0-cellranger.sh
│   ├── 2-0-cellranger_report.sh
│   └── tasks.yml
├── process/                  # 任务原始输出
│   ├── cellranger/
│   └── qc/
├── upload/                   # 整理后的结果文件
│   ├── cellranger/
│   │   ├── summary.csv
│   │   └── plots/
│   └── qc/
└── report/                   # 报告目录
    ├── source/               # RST 源文件
    │   ├── conf.py
    │   ├── index.rst
    │   ├── cellranger.rst
    │   └── qc.rst
    └── build/                # Sphinx 构建输出
        └── html/
            └── index.html
```

---

## 优势

1. **统一模型** - 报告不再特殊，就是普通 task
2. **依赖清晰** - 通过 `depends` 自然表达依赖关系
3. **灵活组合** - 可以有多个报告任务，依赖不同的上游任务
4. **模板复用** - 模板随任务模块分发，可复用
5. **代码简化** - 删除 `report_cmd` 特殊字段和 `ReportGenerator`
