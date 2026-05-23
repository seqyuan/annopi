# Cell Ranger Example Module

This example demonstrates a simple Cell Ranger task module.

## Directory Structure

```
cellranger_example/
├── task.yml                      # Module configuration
└── report.rst.j2                 # Report template (optional)
```

## task.yml

定义 Cell Ranger 分析任务：

```yaml
name: cellranger
version: 7.0.0
description: Single-cell RNA-seq analysis with Cell Ranger

command: |
  cellranger count \
    --id=${sample.id} \
    --transcriptome=${deps.transcriptome} \
    --fastqs=${sample.fastq_dir} \
    --sample=${sample.id}

deps:
  - name: transcriptome
    default: /ref/hg38

resources:
  executor: qsubsge
  cpu: 8
  mem: 32G
  queue: all.q

annotask:
  lines: 1
  threads: 10
  project: cellranger_analysis
```

## report.rst.j2 (可选)

报告模板示例：

```rst
Cell Ranger Report
==================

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

## Usage in Pipeline

```yaml
# pipeline.yml
tasks:
  cellranger:
    command: cellranger count --id=${sample.id} ...
    params:
      sample_id: ${sample.id}
      fastq_dir: ${sample.fastq_dir}

  cellranger_report:
    command: |
      annopi report \
        ~/.annopi/tasks/cellranger/v7.0.0/report.rst.j2 \
        report/source/cellranger.rst \
        --data upload/cellranger
    depends: [cellranger]
```

报告任务是普通任务，通过 `depends` 声明依赖关系。
