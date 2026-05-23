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
        path = Path(input_dir) / sample / f"{sample}.htseq.count.tsv"
        df = pd.read_table(path, header=None, index_col=0, names=[sample])
        frames.append(df)

    merged = pd.concat(frames, axis=1)
    drop_rows = {
        "__no_feature",
        "__ambiguous",
        "__too_low_aQual",
        "__not_aligned",
        "__alignment_not_unique",
    }
    merged = merged.loc[~merged.index.isin(drop_rows), :]

    out_path = Path(outdir) / "all_count.tsv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(out_path, sep="\t")


if __name__ == "__main__":
    main()
