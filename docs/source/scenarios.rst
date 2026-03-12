Scenarios
=========

本页面提供完整的端到端场景示例，覆盖从配置文件编写到脚本生成的全流程。
每个场景均包含所有配置文件和生成结果，可直接复制使用。

.. contents:: 场景目录
   :local:
   :depth: 1

.. _scenario1:

场景 1：scRNA-seq 标准流程（Layer 0）
--------------------------------------

**场景说明**

最常见的单细胞 RNA-seq 分析流程，包含三个步骤：

1. **cellranger** — Cell Ranger 比对和定量
2. **qc** — 质量控制和过滤
3. **bindiff** — 差异分析（使用全部样本，单命令模式）

三个任务形成线性 DAG：``cellranger → qc → bindiff``。
每个任务使用 ``${sample.*}`` 引用样本参数，框架自动为每个样本生成一行命令。

**task.yml（cellranger 模块）**

模块开发者编写，声明依赖默认值和命令模板：

.. code-block:: yaml

   # tasks/cellranger/task.yml
   name: cellranger
   version: 1.0.0

   deps:
     - name: cellranger
       default: /opt/cellranger-7.2.0/bin/cellranger
     - name: cellranger_ref
       default: /nas/public/ref/GRCh38

   interface:
     inputs:
       - name: fastq_dir
         type: directory
         description: "FASTQ 文件目录"
     outputs:
       - name: cellranger_outs
         type: directory
         description: "cellranger count 输出目录"
         provides:
           - filtered_feature_bc_matrix.h5
           - barcodes.tsv.gz
           - metrics_summary.csv

   command: |
     cd ./process/cellranger && \
     ${deps.cellranger} count \
       --id=${sample_name} \
       --transcriptome=${deps.cellranger_ref} \
       --fastqs=${fastq_dir} \
       --sample=${sample_name} \
       --localcores=8 \
       --localmem=64

**pipeline.yml**

流程开发者编写，编排三个任务，覆盖生产环境的 deps 路径：

.. code-block:: yaml

   # pipeline.yml
   name: scRNA_standard
   version: 1.0.0

   deps:
     cellranger: /opt/cellranger-8.0.0/bin/cellranger
     cellranger_ref: /srv/reference/refdata-gex-GRCh38-2024-A
     bindiff_tool: /opt/bindiff/bindiff_v2.1

   tasks:
     cellranger:
       name: cellranger
       params:
         sample_name: ${sample.sample_name}
         fastq_dir: ${config.Para.Para_clean}/${sample.sample_name}
       command: |
         cd ./process/cellranger && \
         ${deps.cellranger} count \
           --id=${sample_name} \
           --transcriptome=${deps.cellranger_ref} \
           --fastqs=${fastq_dir} \
           --sample=${sample_name} \
           --localcores=8 \
           --localmem=64
       resources:
         cpu: 8
         mem: 64
         queue: sci.q
         executor: qsubsge
         mode: pe_smp
       annotask:
         lines: 1
         threads: 3
         project: ${config.Para.Para_project_id}

     qc:
       name: qc
       params:
         sample_name: ${sample.sample_name}
         cellranger_dir: ./process/cellranger/${sample.sample_name}/outs
       command: |
         mkdir -p ./process/qc/${sample_name} && \
         Rscript /opt/scripts/scrna_qc.R \
           --input ${cellranger_dir} \
           --output ./process/qc/${sample_name} \
           --mt-percent 20 \
           --min-features 200 \
           --max-features 10000
       resources:
         cpu: 4
         mem: 16
         executor: local
       annotask:
         lines: 1
         threads: 5
         project: ${config.Para.Para_project_id}

     bindiff:
       name: bindiff
       params:
         project_id: ${config.Para.Para_project_id}
       command: |
         ${deps.bindiff_tool} \
           --input-dir ./process/qc \
           --output-dir ./process/bindiff \
           --project ${project_id}
       resources:
         cpu: 8
         mem: 32
         executor: local
       annotask:
         lines: 1
         threads: 1
         project: ${config.Para.Para_project_id}

   dependencies:
     qc:
       - cellranger
     bindiff:
       - qc

**project.yml**

项目运行者编写，只填业务数据：

.. code-block:: yaml

   # project.yml
   version: 1.0.0
   product: 10XGenomics

   sample:
     - sample_name: Heart_CTRL
       sample_id: ED202500001
       tissue: heart
       condition: control
     - sample_name: Heart_Drug
       sample_id: ED202500002
       tissue: heart
       condition: drug_treatment
     - sample_name: Liver_CTRL
       sample_id: ED202500003
       tissue: liver
       condition: control

   Para:
     Para_ref: /srv/reference/refdata-gex-GRCh38-2024-A
     Para_clean: /data/rawdata/PM001
     Para_project_id: PM-001

**生成执行脚本**

.. code-block:: bash

   annomonitor conf -p pipeline.yml -c project.yml

   # 输出:
   # [CHECK] deps 'cellranger' ... /opt/cellranger-8.0.0/bin/cellranger (from pipeline.yml)
   # [CHECK] deps 'cellranger_ref' ... /srv/reference/refdata-gex-GRCh38-2024-A (from pipeline.yml)
   # [CHECK] deps 'bindiff_tool' ... /opt/bindiff/bindiff_v2.1 (from pipeline.yml)
   # [CHECK] DAG ... OK (3 tasks, 3 levels)
   #
   # Generated 3 task scripts in ./shell/

生成的目录结构：

.. code-block:: text

   shell/
   ├── 1-0-cellranger.sh
   ├── 1-0-cellranger.sh.run
   ├── 2-0-qc.sh
   ├── 2-0-qc.sh.run
   ├── 3-0-bindiff.sh
   ├── 3-0-bindiff.sh.run
   └── pipeline.log

``1-0-cellranger.sh`` 内容（每个样本一行命令）：

.. code-block:: bash

   cd ./process/cellranger && /opt/cellranger-8.0.0/bin/cellranger count --id=Heart_CTRL --transcriptome=/srv/reference/refdata-gex-GRCh38-2024-A --fastqs=/data/rawdata/PM001/Heart_CTRL --sample=Heart_CTRL --localcores=8 --localmem=64
   cd ./process/cellranger && /opt/cellranger-8.0.0/bin/cellranger count --id=Heart_Drug --transcriptome=/srv/reference/refdata-gex-GRCh38-2024-A --fastqs=/data/rawdata/PM001/Heart_Drug --sample=Heart_Drug --localcores=8 --localmem=64
   cd ./process/cellranger && /opt/cellranger-8.0.0/bin/cellranger count --id=Liver_CTRL --transcriptome=/srv/reference/refdata-gex-GRCh38-2024-A --fastqs=/data/rawdata/PM001/Liver_CTRL --sample=Liver_CTRL --localcores=8 --localmem=64

``2-0-qc.sh`` 内容：

.. code-block:: bash

   mkdir -p ./process/qc/Heart_CTRL && Rscript /opt/scripts/scrna_qc.R --input ./process/cellranger/Heart_CTRL/outs --output ./process/qc/Heart_CTRL --mt-percent 20 --min-features 200 --max-features 10000
   mkdir -p ./process/qc/Heart_Drug && Rscript /opt/scripts/scrna_qc.R --input ./process/cellranger/Heart_Drug/outs --output ./process/qc/Heart_Drug --mt-percent 20 --min-features 200 --max-features 10000
   mkdir -p ./process/qc/Liver_CTRL && Rscript /opt/scripts/scrna_qc.R --input ./process/cellranger/Liver_CTRL/outs --output ./process/qc/Liver_CTRL --mt-percent 20 --min-features 200 --max-features 10000

``3-0-bindiff.sh`` 内容（单命令模式，无 ``${sample.*}`` 引用）：

.. code-block:: bash

   /opt/bindiff/bindiff_v2.1 --input-dir ./process/qc --output-dir ./process/bindiff --project PM-001

**执行流程**

.. code-block:: bash

   annomonitor run -p pipeline.yml -c project.yml

执行顺序：

1. 启动 ``1-0-cellranger``（无依赖，3 个样本最多并发 3 个 SGE 任务）
2. cellranger 完成后启动 ``2-0-qc``（最多并发 5 个本地任务）
3. qc 完成后启动 ``3-0-bindiff``（单任务）
4. 全部完成，退出码 0

**断点续跑**

假设 qc 阶段因内存不足失败：

.. code-block:: bash

   # 修复后再次运行同一命令
   annomonitor run -p pipeline.yml -c project.yml

   # annomonitor 检查 .sign 文件：
   # 1-0-cellranger.sh.sign 存在 → 跳过 cellranger
   # 2-0-qc.sh.sign 不存在     → 重新执行 qc
   # 3-0-bindiff.sh.sign 不存在 → 等待 qc 完成后执行

**关键要点**

- ``${sample.*}`` 引用自动触发多样本展开，每个样本生成一行命令
- ``deps`` 在 pipeline.yml 中覆盖 task.yml 的默认路径，项目运行者无需关心
- ``.sign`` 文件是断点续跑的唯一判据 -- 文件存在即完成，删除即可强制重跑


.. _scenario2:

场景 2：C4 单细胞（Layer 0 -- 多文库配对）
--------------------------------------------

**场景说明**

C4 单细胞技术中，每个样本有两个文库：oligo 文库和 cDNA 文库。
分析时需要同时提供两个文库的路径。这个场景不需要任何新概念 --
只是 sample 表中多了几个字段而已。

**project.yml**

.. code-block:: yaml

   # project.yml
   version: 1.0.0
   product: C4_SingleCell

   sample:
     - sample_name: S1
       sample_id: ED202500010
       oligo_fastq: /data/rawdata/PM002/S1_oligo
       cdna_fastq: /data/rawdata/PM002/S1_cDNA
     - sample_name: S2
       sample_id: ED202500011
       oligo_fastq: /data/rawdata/PM002/S2_oligo
       cdna_fastq: /data/rawdata/PM002/S2_cDNA
     - sample_name: S3
       sample_id: ED202500012
       oligo_fastq: /data/rawdata/PM002/S3_oligo
       cdna_fastq: /data/rawdata/PM002/S3_cDNA

   Para:
     Para_ref: /srv/reference/c4_ref_v2
     Para_project_id: PM-002

**pipeline.yml**

.. code-block:: yaml

   # pipeline.yml
   name: c4_singlecell
   version: 1.0.0

   deps:
     c4_pipeline: /opt/c4tools/bin/c4_analysis
     c4_ref: /srv/reference/c4_ref_v2

   tasks:
     c4_analysis:
       name: c4_analysis
       params:
         sample_name: ${sample.sample_name}
         oligo: ${sample.oligo_fastq}
         cdna: ${sample.cdna_fastq}
       command: |
         mkdir -p ./process/c4_analysis/${sample_name} && \
         ${deps.c4_pipeline} \
           --oligo ${oligo} \
           --cdna ${cdna} \
           --ref ${deps.c4_ref} \
           --name ${sample_name} \
           --output ./process/c4_analysis/${sample_name}
       resources:
         cpu: 8
         mem: 32
         queue: sci.q
         executor: qsubsge
         mode: pe_smp
       annotask:
         lines: 1
         threads: 3
         project: ${config.Para.Para_project_id}

**生成结果**

``1-0-c4_analysis.sh``：

.. code-block:: bash

   mkdir -p ./process/c4_analysis/S1 && /opt/c4tools/bin/c4_analysis --oligo /data/rawdata/PM002/S1_oligo --cdna /data/rawdata/PM002/S1_cDNA --ref /srv/reference/c4_ref_v2 --name S1 --output ./process/c4_analysis/S1
   mkdir -p ./process/c4_analysis/S2 && /opt/c4tools/bin/c4_analysis --oligo /data/rawdata/PM002/S2_oligo --cdna /data/rawdata/PM002/S2_cDNA --ref /srv/reference/c4_ref_v2 --name S2 --output ./process/c4_analysis/S2
   mkdir -p ./process/c4_analysis/S3 && /opt/c4tools/bin/c4_analysis --oligo /data/rawdata/PM002/S3_oligo --cdna /data/rawdata/PM002/S3_cDNA --ref /srv/reference/c4_ref_v2 --name S3 --output ./process/c4_analysis/S3

**关键要点**

- C4 多文库配对不需要任何新机制，只是 sample 表多了 ``oligo_fastq`` 和 ``cdna_fastq`` 字段
- ``${sample.*}`` 可以引用 sample 表中的任意字段，字段名由用户自由定义
- 一行 Excel = 一条 sample，oligo 和 cDNA 路径各占一列，直接映射


.. _scenario3:

场景 3：单细胞 VDJ（Layer 0 -- 可选字段）
--------------------------------------------

**场景说明**

VDJ 免疫组库分析中，每个样本必定有 GEX（基因表达）文库，但 TCR 和 BCR 文库是可选的：

- 有些样本只有 TCR
- 有些样本只有 BCR
- 有些样本 TCR 和 BCR 都有

使用可选字段语法 ``${sample.xxx? 内容}``：当字段存在时展开内容，字段不存在时整段删除。

**project.yml**

.. code-block:: yaml

   # project.yml
   version: 1.0.0
   product: 10XGenomics_VDJ

   sample:
     - sample_name: Patient01
       sample_id: ED202500020
       gex_fastq: /data/rawdata/PM003/P01_GEX
       tcr_fastq: /data/rawdata/PM003/P01_TCR
     - sample_name: Patient02
       sample_id: ED202500021
       gex_fastq: /data/rawdata/PM003/P02_GEX
       bcr_fastq: /data/rawdata/PM003/P02_BCR
     - sample_name: Patient03
       sample_id: ED202500022
       gex_fastq: /data/rawdata/PM003/P03_GEX
       tcr_fastq: /data/rawdata/PM003/P03_TCR
       bcr_fastq: /data/rawdata/PM003/P03_BCR

   Para:
     Para_ref: /srv/reference/refdata-gex-GRCh38-2024-A
     Para_vdj_ref: /srv/reference/refdata-cellranger-vdj-GRCh38-alts-ensembl-7.1.0
     Para_project_id: PM-003

**pipeline.yml**

.. code-block:: yaml

   # pipeline.yml
   name: vdj_pipeline
   version: 1.0.0

   deps:
     cellranger: /opt/cellranger-8.0.0/bin/cellranger
     gex_ref: /srv/reference/refdata-gex-GRCh38-2024-A
     vdj_ref: /srv/reference/refdata-cellranger-vdj-GRCh38-alts-ensembl-7.1.0

   tasks:
     cellranger_multi:
       name: cellranger_multi
       params:
         sample_name: ${sample.sample_name}
         gex_dir: ${sample.gex_fastq}
         tcr_dir: ${sample.tcr_fastq}
         bcr_dir: ${sample.bcr_fastq}
       command: |
         mkdir -p ./process/cellranger_multi/${sample_name} && \
         ${deps.cellranger} multi \
           --id=${sample_name} \
           --csv=<(echo "[gene-expression]"; \
                   echo "reference,${deps.gex_ref}"; \
                   echo "fastqs,${gex_dir}"; \
                   echo "sample,${sample_name}"; \
                   ${sample.tcr_fastq? echo "[vdj]"; echo "reference,${deps.vdj_ref}"; echo "fastqs,${tcr_dir}"; echo "sample,${sample_name}_TCR";} \
                   ${sample.bcr_fastq? echo "[vdj]"; echo "reference,${deps.vdj_ref}"; echo "fastqs,${bcr_dir}"; echo "sample,${sample_name}_BCR";} \
                  )
       resources:
         cpu: 8
         mem: 64
         queue: sci.q
         executor: qsubsge
         mode: pe_smp
       annotask:
         lines: 1
         threads: 3
         project: ${config.Para.Para_project_id}

下面用一个更简洁的 vdj_analysis 任务来演示可选字段的效果：

.. code-block:: yaml

   tasks:
     vdj_analysis:
       name: vdj_analysis
       params:
         sample_name: ${sample.sample_name}
         gex_dir: ${sample.gex_fastq}
       command: |
         vdj_analysis \
           --gex ${gex_dir} \
           ${sample.tcr_fastq? --tcr ${sample.tcr_fastq}} \
           ${sample.bcr_fastq? --bcr ${sample.bcr_fastq}} \
           --name ${sample_name} \
           --output ./process/vdj/${sample_name}

**生成结果**

``1-0-vdj_analysis.sh``：

.. code-block:: bash

   vdj_analysis --gex /data/rawdata/PM003/P01_GEX --tcr /data/rawdata/PM003/P01_TCR --name Patient01 --output ./process/vdj/Patient01
   vdj_analysis --gex /data/rawdata/PM003/P02_GEX --bcr /data/rawdata/PM003/P02_BCR --name Patient02 --output ./process/vdj/Patient02
   vdj_analysis --gex /data/rawdata/PM003/P03_GEX --tcr /data/rawdata/PM003/P03_TCR --bcr /data/rawdata/PM003/P03_BCR --name Patient03 --output ./process/vdj/Patient03

注意每行命令的差异：

- Patient01：只有 ``--tcr``（没有 BCR 文库）
- Patient02：只有 ``--bcr``（没有 TCR 文库）
- Patient03：``--tcr`` 和 ``--bcr`` 都有

**可选字段语法说明**

.. code-block:: text

   ${sample.field? 当字段存在时展开的内容}

   示例:
   ${sample.tcr_fastq? --tcr ${sample.tcr_fastq}}
   │                   │                        │
   │                   └── 字段存在时展开这段内容 ┘
   └── 检查 sample 中是否有 tcr_fastq 字段

   - 字段存在且非空 → 展开 "?" 后面的内容
   - 字段不存在或为空 → 整个 ${...} 块被删除（包括空格）

**关键要点**

- 可选字段语法 ``${sample.xxx? ...}`` 让同一个任务定义适配不同样本的字段差异
- sample 表中不需要为每个样本补齐所有字段，缺少的字段自动跳过
- 生成的 ``.sh`` 每行命令可能不同，但都是可读、可审查的完整 shell 命令


.. _scenario4:

场景 4：ChIP-seq（Layer 1 -- group_by 交叉引用）
---------------------------------------------------

**场景说明**

ChIP-seq 实验中，每个细胞系有一个 input 对照和多个 IP 样本。
call peak 步骤需要同时指定 treatment（IP 样本）和 control（同细胞系的 input 样本）。

本场景使用 Layer 1 的两个机制：

- ``group_by``：在 pipeline.yml 中声明按哪个字段分组
- ``${sample[field=value].xxx}``：交叉引用同组内匹配条件的样本

**project.yml**

扁平表格，可从 Excel 直接转换。每行是一个样本，``type`` 和 ``origin`` 列标识角色和归属：

.. code-block:: yaml

   # project.yml
   version: 1.0.0
   product: ChIP-seq

   sample:
     - sample_name: MCF7_input
       type: input
       origin: MCF7
       fastq: /data/rawdata/PM004/MCF7_input
     - sample_name: MCF7_H3K4me3
       type: IP
       origin: MCF7
       fastq: /data/rawdata/PM004/MCF7_H3K4me3
     - sample_name: MCF7_H3K27ac
       type: IP
       origin: MCF7
       fastq: /data/rawdata/PM004/MCF7_H3K27ac
     - sample_name: HeLa_input
       type: input
       origin: HeLa
       fastq: /data/rawdata/PM004/HeLa_input
     - sample_name: HeLa_CTCF
       type: IP
       origin: HeLa
       fastq: /data/rawdata/PM004/HeLa_CTCF

对应的 Excel 表格：

.. list-table::
   :header-rows: 1
   :widths: 25 10 10 55

   * - sample_name
     - type
     - origin
     - fastq
   * - MCF7_input
     - input
     - MCF7
     - /data/rawdata/PM004/MCF7_input
   * - MCF7_H3K4me3
     - IP
     - MCF7
     - /data/rawdata/PM004/MCF7_H3K4me3
   * - MCF7_H3K27ac
     - IP
     - MCF7
     - /data/rawdata/PM004/MCF7_H3K27ac
   * - HeLa_input
     - input
     - HeLa
     - /data/rawdata/PM004/HeLa_input
   * - HeLa_CTCF
     - IP
     - HeLa
     - /data/rawdata/PM004/HeLa_CTCF

**pipeline.yml**

.. code-block:: yaml

   # pipeline.yml
   name: chipseq_pipeline
   version: 1.0.0

   deps:
     bowtie2: /opt/bowtie2-2.5.3/bowtie2
     samtools: /opt/samtools-1.19/bin/samtools
     macs2: /opt/macs2/bin/macs2
     bowtie2_index: /srv/reference/bowtie2/GRCh38

   tasks:
     alignment:
       name: alignment
       params:
         sample_name: ${sample.sample_name}
         fastq_dir: ${sample.fastq}
       command: |
         mkdir -p ./process/align && \
         ${deps.bowtie2} -x ${deps.bowtie2_index} \
           -1 ${fastq_dir}/*_R1.fastq.gz \
           -2 ${fastq_dir}/*_R2.fastq.gz \
           --threads 8 | \
         ${deps.samtools} sort -@ 4 -o ./process/align/${sample_name}.bam && \
         ${deps.samtools} index ./process/align/${sample_name}.bam
       resources:
         cpu: 8
         mem: 32
         queue: sci.q
         executor: qsubsge
         mode: pe_smp
       annotask:
         lines: 1
         threads: 5
         project: chipseq

     call_peak:
       name: call_peak
       group_by: origin
       params:
         sample_name: ${sample.sample_name}
         treatment_bam: ./process/align/${sample.sample_name}.bam
         input_bam: ./process/align/${sample[type=input].sample_name}.bam
       command: |
         mkdir -p ./process/peaks/${sample_name} && \
         ${deps.macs2} callpeak \
           -t ${treatment_bam} \
           -c ${input_bam} \
           -f BAMPE \
           -g hs \
           --outdir ./process/peaks/${sample_name} \
           -n ${sample_name}
       resources:
         cpu: 4
         mem: 16
         executor: local
       annotask:
         lines: 1
         threads: 3
         project: chipseq

   dependencies:
     call_peak:
       - alignment

**生成结果**

``1-0-alignment.sh``（所有 5 个样本，包含 input）：

.. code-block:: bash

   mkdir -p ./process/align && /opt/bowtie2-2.5.3/bowtie2 -x /srv/reference/bowtie2/GRCh38 -1 /data/rawdata/PM004/MCF7_input/*_R1.fastq.gz -2 /data/rawdata/PM004/MCF7_input/*_R2.fastq.gz --threads 8 | /opt/samtools-1.19/bin/samtools sort -@ 4 -o ./process/align/MCF7_input.bam && /opt/samtools-1.19/bin/samtools index ./process/align/MCF7_input.bam
   mkdir -p ./process/align && /opt/bowtie2-2.5.3/bowtie2 -x /srv/reference/bowtie2/GRCh38 -1 /data/rawdata/PM004/MCF7_H3K4me3/*_R1.fastq.gz -2 /data/rawdata/PM004/MCF7_H3K4me3/*_R2.fastq.gz --threads 8 | /opt/samtools-1.19/bin/samtools sort -@ 4 -o ./process/align/MCF7_H3K4me3.bam && /opt/samtools-1.19/bin/samtools index ./process/align/MCF7_H3K4me3.bam
   mkdir -p ./process/align && /opt/bowtie2-2.5.3/bowtie2 -x /srv/reference/bowtie2/GRCh38 -1 /data/rawdata/PM004/MCF7_H3K27ac/*_R1.fastq.gz -2 /data/rawdata/PM004/MCF7_H3K27ac/*_R2.fastq.gz --threads 8 | /opt/samtools-1.19/bin/samtools sort -@ 4 -o ./process/align/MCF7_H3K27ac.bam && /opt/samtools-1.19/bin/samtools index ./process/align/MCF7_H3K27ac.bam
   mkdir -p ./process/align && /opt/bowtie2-2.5.3/bowtie2 -x /srv/reference/bowtie2/GRCh38 -1 /data/rawdata/PM004/HeLa_input/*_R1.fastq.gz -2 /data/rawdata/PM004/HeLa_input/*_R2.fastq.gz --threads 8 | /opt/samtools-1.19/bin/samtools sort -@ 4 -o ./process/align/HeLa_input.bam && /opt/samtools-1.19/bin/samtools index ./process/align/HeLa_input.bam
   mkdir -p ./process/align && /opt/bowtie2-2.5.3/bowtie2 -x /srv/reference/bowtie2/GRCh38 -1 /data/rawdata/PM004/HeLa_CTCF/*_R1.fastq.gz -2 /data/rawdata/PM004/HeLa_CTCF/*_R2.fastq.gz --threads 8 | /opt/samtools-1.19/bin/samtools sort -@ 4 -o ./process/align/HeLa_CTCF.bam && /opt/samtools-1.19/bin/samtools index ./process/align/HeLa_CTCF.bam

``2-0-call_peak.sh``（只有 3 个 IP 样本，input 样本被自动跳过）：

.. code-block:: bash

   mkdir -p ./process/peaks/MCF7_H3K4me3 && /opt/macs2/bin/macs2 callpeak -t ./process/align/MCF7_H3K4me3.bam -c ./process/align/MCF7_input.bam -f BAMPE -g hs --outdir ./process/peaks/MCF7_H3K4me3 -n MCF7_H3K4me3
   mkdir -p ./process/peaks/MCF7_H3K27ac && /opt/macs2/bin/macs2 callpeak -t ./process/align/MCF7_H3K27ac.bam -c ./process/align/MCF7_input.bam -f BAMPE -g hs --outdir ./process/peaks/MCF7_H3K27ac -n MCF7_H3K27ac
   mkdir -p ./process/peaks/HeLa_CTCF && /opt/macs2/bin/macs2 callpeak -t ./process/align/HeLa_CTCF.bam -c ./process/align/HeLa_input.bam -f BAMPE -g hs --outdir ./process/peaks/HeLa_CTCF -n HeLa_CTCF

注意：

- alignment 任务没有 ``group_by``，使用普通的 ``${sample.*}``，所有 5 个样本都生成命令
- call_peak 任务使用 ``group_by: origin``，按 origin 字段（MCF7 / HeLa）分组
- ``${sample[type=input].sample_name}`` 在同组内查找 ``type=input`` 的样本
- input 样本（MCF7_input、HeLa_input）自身无法满足交叉引用条件，被自动跳过
- 每个 IP 样本的 ``-c`` 参数正确指向了同细胞系的 input

**展开逻辑详解**

以 MCF7 组为例：

.. code-block:: text

   MCF7 组（origin=MCF7）包含 3 个样本:
     MCF7_input   (type=input)
     MCF7_H3K4me3 (type=IP)
     MCF7_H3K27ac (type=IP)

   遍历每个样本:
     MCF7_input:
       → ${sample[type=input].sample_name} 找到自己
       → 但当前样本自身就是 input，作为 treatment 没有意义
       → 跳过
     MCF7_H3K4me3:
       → ${sample[type=input].sample_name} → "MCF7_input" (同组内匹配)
       → 生成命令: -t MCF7_H3K4me3.bam -c MCF7_input.bam
     MCF7_H3K27ac:
       → ${sample[type=input].sample_name} → "MCF7_input" (同组内匹配)
       → 生成命令: -t MCF7_H3K27ac.bam -c MCF7_input.bam

**关键要点**

- ``group_by`` 声明分组键，``${sample[field=value].xxx}`` 在同组内交叉引用
- input 样本不是手动排除的 -- 因为自身满足过滤条件而被自动跳过
- sample 表仍然是扁平结构，一行 Excel = 一个样本，没有嵌套


.. _scenario5:

场景 5：RNA-seq 差异分析（Layer 2 -- cmp 组别比较）
-----------------------------------------------------

**场景说明**

RNA-seq 差异表达分析中，需要将一组 case 样本与一组 control 样本进行比较。
一条 DEG 命令涉及 N 个 case + M 个 control，超出了单样本范畴。

本场景使用 Layer 2 的 ``cmp`` 机制：

- ``cmp`` 表定义比较组
- ``by`` 字段指定按 sample 表的哪个字段匹配
- ``${cmp.case_samples.xxx}`` 和 ``${cmp.control_samples.xxx}`` 引用匹配到的样本字段（逗号分隔）

**project.yml**

两张表：sample 表（4 个样本）和 cmp 表（2 个比较组）：

.. code-block:: yaml

   # project.yml
   version: 1.0.0
   product: RNA-seq

   sample:
     - sample_name: S1
       sample_id: ED202500030
       fastq: /data/rawdata/PM005/S1
       condition: treat
       sex: male
     - sample_name: S2
       sample_id: ED202500031
       fastq: /data/rawdata/PM005/S2
       condition: treat
       sex: female
     - sample_name: S3
       sample_id: ED202500032
       fastq: /data/rawdata/PM005/S3
       condition: ctrl
       sex: male
     - sample_name: S4
       sample_id: ED202500033
       fastq: /data/rawdata/PM005/S4
       condition: ctrl
       sex: female

   cmp:
     - name: treat_vs_ctrl
       case: treat
       control: ctrl
       by: condition
     - name: male_vs_female
       case: male
       control: female
       by: sex

   Para:
     Para_ref: /srv/reference/STAR/GRCh38
     Para_gtf: /srv/reference/gencode/gencode.v44.annotation.gtf
     Para_project_id: PM-005

对应的 Excel 表格 -- sample 表：

.. list-table::
   :header-rows: 1
   :widths: 15 15 35 15 10

   * - sample_name
     - sample_id
     - fastq
     - condition
     - sex
   * - S1
     - ED202500030
     - /data/rawdata/PM005/S1
     - treat
     - male
   * - S2
     - ED202500031
     - /data/rawdata/PM005/S2
     - treat
     - female
   * - S3
     - ED202500032
     - /data/rawdata/PM005/S3
     - ctrl
     - male
   * - S4
     - ED202500033
     - /data/rawdata/PM005/S4
     - ctrl
     - female

cmp 表：

.. list-table::
   :header-rows: 1
   :widths: 25 15 15 15

   * - name
     - case
     - control
     - by
   * - treat_vs_ctrl
     - treat
     - ctrl
     - condition
   * - male_vs_female
     - male
     - female
     - sex

**pipeline.yml**

.. code-block:: yaml

   # pipeline.yml
   name: rnaseq_deg
   version: 1.0.0

   deps:
     star: /opt/STAR-2.7.11b/bin/STAR
     star_ref: /srv/reference/STAR/GRCh38
     featurecounts: /opt/subread-2.0.6/bin/featureCounts
     gtf: /srv/reference/gencode/gencode.v44.annotation.gtf

   tasks:
     alignment:
       name: alignment
       params:
         sample_name: ${sample.sample_name}
         fastq_dir: ${sample.fastq}
       command: |
         mkdir -p ./process/align/${sample_name} && \
         ${deps.star} \
           --genomeDir ${deps.star_ref} \
           --readFilesIn ${fastq_dir}/*_R1.fastq.gz ${fastq_dir}/*_R2.fastq.gz \
           --readFilesCommand zcat \
           --outSAMtype BAM SortedByCoordinate \
           --outFileNamePrefix ./process/align/${sample_name}/ \
           --runThreadN 8
       resources:
         cpu: 8
         mem: 32
         queue: sci.q
         executor: qsubsge
         mode: pe_smp
       annotask:
         lines: 1
         threads: 4
         project: ${config.Para.Para_project_id}

     counts:
       name: counts
       params:
         sample_name: ${sample.sample_name}
       command: |
         ${deps.featurecounts} \
           -a ${deps.gtf} \
           -o ./process/counts/${sample_name}.counts \
           -T 4 -p --countReadPairs \
           ./process/align/${sample_name}/Aligned.sortedByCoord.out.bam
       resources:
         cpu: 4
         mem: 16
         executor: local
       annotask:
         lines: 1
         threads: 4
         project: ${config.Para.Para_project_id}

     deg_analysis:
       name: deg_analysis
       params:
         cmp_name: ${cmp.name}
         case_counts: ${cmp.case_samples.sample_name}
         control_counts: ${cmp.control_samples.sample_name}
       command: |
         mkdir -p ./process/deg/${cmp_name} && \
         Rscript /opt/scripts/run_deseq2.R \
           --case ${case_counts} \
           --control ${control_counts} \
           --counts-dir ./process/counts \
           --output ./process/deg/${cmp_name} \
           --name ${cmp_name}
       resources:
         cpu: 4
         mem: 16
         executor: local
       annotask:
         lines: 1
         threads: 2
         project: ${config.Para.Para_project_id}

   dependencies:
     counts:
       - alignment
     deg_analysis:
       - counts

**生成结果**

``1-0-alignment.sh``（所有 4 个样本）：

.. code-block:: bash

   mkdir -p ./process/align/S1 && /opt/STAR-2.7.11b/bin/STAR --genomeDir /srv/reference/STAR/GRCh38 --readFilesIn /data/rawdata/PM005/S1/*_R1.fastq.gz /data/rawdata/PM005/S1/*_R2.fastq.gz --readFilesCommand zcat --outSAMtype BAM SortedByCoordinate --outFileNamePrefix ./process/align/S1/ --runThreadN 8
   mkdir -p ./process/align/S2 && /opt/STAR-2.7.11b/bin/STAR --genomeDir /srv/reference/STAR/GRCh38 --readFilesIn /data/rawdata/PM005/S2/*_R1.fastq.gz /data/rawdata/PM005/S2/*_R2.fastq.gz --readFilesCommand zcat --outSAMtype BAM SortedByCoordinate --outFileNamePrefix ./process/align/S2/ --runThreadN 8
   mkdir -p ./process/align/S3 && /opt/STAR-2.7.11b/bin/STAR --genomeDir /srv/reference/STAR/GRCh38 --readFilesIn /data/rawdata/PM005/S3/*_R1.fastq.gz /data/rawdata/PM005/S3/*_R2.fastq.gz --readFilesCommand zcat --outSAMtype BAM SortedByCoordinate --outFileNamePrefix ./process/align/S3/ --runThreadN 8
   mkdir -p ./process/align/S4 && /opt/STAR-2.7.11b/bin/STAR --genomeDir /srv/reference/STAR/GRCh38 --readFilesIn /data/rawdata/PM005/S4/*_R1.fastq.gz /data/rawdata/PM005/S4/*_R2.fastq.gz --readFilesCommand zcat --outSAMtype BAM SortedByCoordinate --outFileNamePrefix ./process/align/S4/ --runThreadN 8

``2-0-counts.sh``（所有 4 个样本）：

.. code-block:: bash

   /opt/subread-2.0.6/bin/featureCounts -a /srv/reference/gencode/gencode.v44.annotation.gtf -o ./process/counts/S1.counts -T 4 -p --countReadPairs ./process/align/S1/Aligned.sortedByCoord.out.bam
   /opt/subread-2.0.6/bin/featureCounts -a /srv/reference/gencode/gencode.v44.annotation.gtf -o ./process/counts/S2.counts -T 4 -p --countReadPairs ./process/align/S2/Aligned.sortedByCoord.out.bam
   /opt/subread-2.0.6/bin/featureCounts -a /srv/reference/gencode/gencode.v44.annotation.gtf -o ./process/counts/S3.counts -T 4 -p --countReadPairs ./process/align/S3/Aligned.sortedByCoord.out.bam
   /opt/subread-2.0.6/bin/featureCounts -a /srv/reference/gencode/gencode.v44.annotation.gtf -o ./process/counts/S4.counts -T 4 -p --countReadPairs ./process/align/S4/Aligned.sortedByCoord.out.bam

``3-0-deg_analysis.sh``（2 个比较组，每组一行命令）：

.. code-block:: bash

   mkdir -p ./process/deg/treat_vs_ctrl && Rscript /opt/scripts/run_deseq2.R --case S1,S2 --control S3,S4 --counts-dir ./process/counts --output ./process/deg/treat_vs_ctrl --name treat_vs_ctrl
   mkdir -p ./process/deg/male_vs_female && Rscript /opt/scripts/run_deseq2.R --case S1,S3 --control S2,S4 --counts-dir ./process/counts --output ./process/deg/male_vs_female --name male_vs_female

**cmp 展开逻辑详解**

以 ``treat_vs_ctrl`` 比较组为例：

.. code-block:: text

   cmp: treat_vs_ctrl
     by: condition
     case: treat    → 在 sample 表中 condition=treat 的样本 → S1, S2
     control: ctrl  → 在 sample 表中 condition=ctrl 的样本  → S3, S4

   ${cmp.case_samples.sample_name}    → "S1,S2"    (逗号分隔)
   ${cmp.control_samples.sample_name} → "S3,S4"    (逗号分隔)
   ${cmp.name}                        → "treat_vs_ctrl"

以 ``male_vs_female`` 比较组为例：

.. code-block:: text

   cmp: male_vs_female
     by: sex
     case: male    → 在 sample 表中 sex=male 的样本   → S1, S3
     control: female → 在 sample 表中 sex=female 的样本 → S2, S4

   ${cmp.case_samples.sample_name}    → "S1,S3"
   ${cmp.control_samples.sample_name} → "S2,S4"

**关键要点**

- alignment 和 counts 使用 ``${sample.*}``，按样本展开；deg_analysis 使用 ``${cmp.*}``，按比较组展开
- ``by`` 字段显式声明按哪个 sample 字段匹配 case/control 值，不做隐式推断
- ``${cmp.case_samples.xxx}`` 生成逗号分隔的值列表，适合传给接受多输入的工具


.. _scenario6:

场景 6：deps 三层覆盖示例
----------------------------

**场景说明**

deps 是 annomonitor 中管理软件路径和参考数据路径的统一机制。
它采用三层优先级覆盖：

.. code-block:: text

   task.yml deps.default  →  pipeline.yml deps 覆盖  →  无则 error

本场景完整展示这个覆盖链的工作过程。

**task.yml（模块开发者环境）**

模块开发者在自己的开发机上编写 task.yml，``default`` 值是开发机的路径：

.. code-block:: yaml

   # tasks/bindiff/task.yml
   name: bindiff
   version: 1.0.0

   deps:
     - name: R
       default: /usr/local/bin/R
     - name: bindiff_script
       default: /home/dev/scripts/bindiff.R
     - name: bindiff_ref
       default: /home/dev/ref/hg38_markers.rds

   command: |
     ${deps.R} --no-save --no-restore -e \
       'source("${deps.bindiff_script}"); \
        run_bindiff(input_dir="./process/qc", \
                    ref="${deps.bindiff_ref}", \
                    output_dir="./process/bindiff")'

.. code-block:: yaml

   # tasks/qc/task.yml
   name: qc
   version: 1.0.0

   deps:
     - name: R
       default: /usr/local/bin/R
     - name: qc_script
       default: /home/dev/scripts/qc.R

   command: |
     ${deps.R} --no-save --no-restore -e \
       'source("${deps.qc_script}"); \
        run_qc(input_dir="./process/cellranger/${sample_name}/outs", \
               output_dir="./process/qc/${sample_name}")'

注意：两个模块都声明了 ``R``，同名意味着同一个东西。pipeline.yml 配一次即可。

**pipeline.yml（生产服务器环境）**

流程开发者部署到生产服务器时，只覆盖需要改的路径：

.. code-block:: yaml

   # pipeline.yml
   name: scrna_with_deps_demo
   version: 1.0.0

   deps:
     # 覆盖 R 路径（生产服务器用 R 4.3）
     R: /opt/R-4.3.2/bin/R
     # 覆盖 bindiff 参考数据
     bindiff_ref: /srv/reference/markers/hg38_markers_v3.rds
     # qc_script 和 bindiff_script 不覆盖，使用 task.yml 的 default

   tasks:
     qc:
       name: qc
       params:
         sample_name: ${sample.sample_name}
       command: |
         ${deps.R} --no-save --no-restore -e \
           'source("${deps.qc_script}"); \
            run_qc(input_dir="./process/cellranger/${sample_name}/outs", \
                   output_dir="./process/qc/${sample_name}")'
       resources:
         cpu: 4
         mem: 16
         executor: local
       annotask:
         lines: 1
         threads: 5
         project: demo

     bindiff:
       name: bindiff
       command: |
         ${deps.R} --no-save --no-restore -e \
           'source("${deps.bindiff_script}"); \
            run_bindiff(input_dir="./process/qc", \
                        ref="${deps.bindiff_ref}", \
                        output_dir="./process/bindiff")'
       resources:
         cpu: 8
         mem: 32
         executor: local
       annotask:
         lines: 1
         threads: 1
         project: demo

   dependencies:
     bindiff:
       - qc

**conf 阶段校验输出**

.. code-block:: text

   $ annomonitor conf -p pipeline.yml -c project.yml

   [CHECK] deps 'R' ... /opt/R-4.3.2/bin/R (from pipeline.yml)
   [CHECK] deps 'qc_script' ... /home/dev/scripts/qc.R (from task.yml default)
   [WARN]  deps 'qc_script': path '/home/dev/scripts/qc.R' does not exist
           (may exist on target machine)
   [CHECK] deps 'bindiff_script' ... /home/dev/scripts/bindiff.R (from task.yml default)
   [WARN]  deps 'bindiff_script': path '/home/dev/scripts/bindiff.R' does not exist
           (may exist on target machine)
   [CHECK] deps 'bindiff_ref' ... /srv/reference/markers/hg38_markers_v3.rds (from pipeline.yml)
   [CHECK] DAG ... OK (2 tasks, 2 levels)

   Generated 2 task scripts in ./shell/

各 deps 的来源追踪：

.. list-table::
   :header-rows: 1
   :widths: 20 40 20

   * - deps 名称
     - 最终路径
     - 来源
   * - R
     - /opt/R-4.3.2/bin/R
     - pipeline.yml 覆盖
   * - qc_script
     - /home/dev/scripts/qc.R
     - task.yml default
   * - bindiff_script
     - /home/dev/scripts/bindiff.R
     - task.yml default
   * - bindiff_ref
     - /srv/reference/markers/hg38_markers_v3.rds
     - pipeline.yml 覆盖

**生成的脚本**

``2-0-bindiff.sh``（所有 deps 已替换为最终路径）：

.. code-block:: bash

   /opt/R-4.3.2/bin/R --no-save --no-restore -e 'source("/home/dev/scripts/bindiff.R"); run_bindiff(input_dir="./process/qc", ref="/srv/reference/markers/hg38_markers_v3.rds", output_dir="./process/bindiff")'

**未声明 deps 的错误示例**

如果 command 中引用了未在任何地方声明的 deps：

.. code-block:: yaml

   # task.yml 的 command 中使用了 ${deps.bindiff_tool}
   # 但 deps 中没有声明 bindiff_tool
   command: |
     ${deps.bindiff_tool} --input ./process/qc --output ./process/bindiff

conf 阶段会立即报错并阻断：

.. code-block:: text

   $ annomonitor conf -p pipeline.yml -c project.yml

   [CHECK] deps 'R' ... /opt/R-4.3.2/bin/R (from pipeline.yml)
   [ERROR] task 'bindiff': ${deps.bindiff_tool} is not declared in any deps

   Error: conf failed. Please declare 'bindiff_tool' in task.yml deps
   or pipeline.yml deps.

**关键要点**

- deps 三层覆盖：task.yml default（开发环境） → pipeline.yml（生产环境） → 未声明则 error
- 同名 deps 跨模块共享，pipeline.yml 配一次全局生效（如 ``R``）
- conf 阶段输出每个 deps 的来源和路径，路径不存在时给出 warning 但不阻断
- 项目运行者（填 project.yml 的人）完全不需要知道 deps 的存在
