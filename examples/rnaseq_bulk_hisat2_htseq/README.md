# RNA-seq Example: HISAT2 to Matrix

This example shows a compact bulk RNA-seq workflow in annopi from alignment to
expression matrices. It is based on the local Oryza sativa analysis shell
scripts in `/Volumes/data/co_project/RNA/240529_Os/analysis` and the HISAT2 +
HTSeq pattern in `/Volumes/data/github/bodagenomic/hisat2-action/Makefile`.

Scope:

- per-sample HISAT2 alignment
- BAM sorting and indexing with samtools
- per-sample HTSeq gene counting
- per-sample alignment QC
- merged raw count matrix
- FPKM / TPM normalization

It intentionally stops before differential expression.

## Layout

```text
examples/rnaseq_bulk_hisat2_htseq/
├── pipeline.yml
├── project.yml
└── tasks/
    ├── extract_splice_sites/
    ├── align_and_count/
    ├── alignment_qc/
    ├── merge_qc/
    ├── merge_counts/
    └── normalize_matrix/
```

## Usage

1. Update `pipeline.yml` `deps:` paths for your server.
2. Update `project.yml` sample table and `Para` fields. Set
   `Para_workflow_dir` to the absolute path of this example directory.
3. Generate scripts:

```bash
annopi conf \
  -p examples/rnaseq_bulk_hisat2_htseq/pipeline.yml \
  -c examples/rnaseq_bulk_hisat2_htseq/project.yml \
  -o ./demo-rnaseq
```

4. Run:

```bash
annopi run -o ./demo-rnaseq
```

## Notes

- `merge_counts` and `merge_qc` use one synthetic `cmp` entry named
  `all_samples` to aggregate all samples into one matrix. This is a pragmatic
  use of annopi's current Layer 2 expansion, not a biological comparison.
- The Python environment pointed to by `deps.python` must have `pandas` and
  `rnanorm` installed.
- Relative output paths such as `./process/...` are written under the `-o`
  output directory when using the current `annopi run` implementation.
