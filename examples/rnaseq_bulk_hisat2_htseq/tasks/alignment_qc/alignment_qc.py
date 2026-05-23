from pathlib import Path

import click


@click.command()
@click.option("--sample", required=True)
@click.option("--stderr", "stderr_path", required=True, type=click.Path(exists=True))
@click.option("--flagstat", required=True, type=click.Path(exists=True))
@click.option("--counts", required=True, type=click.Path(exists=True))
@click.option("--outdir", required=True, type=click.Path())
def main(sample: str, stderr_path: str, flagstat: str, counts: str, outdir: str) -> None:
    metrics: dict[str, str] = {}

    for line in Path(stderr_path).read_text().splitlines():
        if "overall alignment rate" in line:
            metrics["hisat2_overall_alignment_rate"] = line.strip().split()[0]
            break

    for line in Path(flagstat).read_text().splitlines():
        if " in total " in line:
            metrics["flagstat_total_reads"] = line.split()[0]
        elif " mapped (" in line and "primary mapped" not in line:
            metrics["flagstat_mapped_reads"] = line.split()[0]

    special_rows = {
        "__no_feature": "htseq_no_feature",
        "__ambiguous": "htseq_ambiguous",
        "__too_low_aQual": "htseq_too_low_aQual",
        "__not_aligned": "htseq_not_aligned",
        "__alignment_not_unique": "htseq_alignment_not_unique",
    }
    for line in Path(counts).read_text().splitlines():
        if not line.strip():
            continue
        key, value = line.split("\t", 1)
        if key in special_rows:
            metrics[special_rows[key]] = value

    ordered = [
        "hisat2_overall_alignment_rate",
        "flagstat_total_reads",
        "flagstat_mapped_reads",
        "htseq_no_feature",
        "htseq_ambiguous",
        "htseq_too_low_aQual",
        "htseq_not_aligned",
        "htseq_alignment_not_unique",
    ]

    out_path = Path(outdir) / f"{sample}.alignment_qc.tsv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as fh:
        fh.write("metric\tvalue\n")
        for key in ordered:
            fh.write(f"{key}\t{metrics.get(key, 'NA')}\n")


if __name__ == "__main__":
    main()
