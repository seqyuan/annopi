from pathlib import Path

import click
import pandas as pd


@click.command()
@click.option("--samples", required=True, help="Comma-separated sample names.")
@click.option("--input-dir", required=True, type=click.Path(exists=True))
@click.option("--outdir", required=True, type=click.Path())
def main(samples: str, input_dir: str, outdir: str) -> None:
    sample_names = [name for name in samples.split(",") if name]
    frames = []
    for sample in sample_names:
        path = Path(input_dir) / sample / f"{sample}.alignment_qc.tsv"
        df = pd.read_table(path, index_col=0)
        df.columns = [sample]
        frames.append(df)

    merged = pd.concat(frames, axis=1)
    out_path = Path(outdir) / "all_alignment_qc.tsv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(out_path, sep="\t")


if __name__ == "__main__":
    main()
