from pathlib import Path

import click
import pandas as pd
from rnanorm import FPKM, TPM


@click.command()
@click.option("--gtf", required=True, type=click.Path(exists=True))
@click.option("--counts", required=True, type=click.Path(exists=True))
@click.option("--outdir", required=True, type=click.Path())
def main(gtf: str, counts: str, outdir: str) -> None:
    exp = pd.read_table(counts, index_col=0).T

    fpkm = FPKM(gtf=gtf).set_output(transform="pandas")
    exp_fpkm = pd.DataFrame(fpkm.fit_transform(exp)).T
    exp_tpm = pd.DataFrame(TPM(gtf=gtf).fit_transform(exp)).T

    exp_fpkm.index = exp.T.index
    exp_fpkm.columns = exp.T.columns
    exp_tpm.index = exp.T.index
    exp_tpm.columns = exp.T.columns

    out_path = Path(outdir)
    out_path.mkdir(parents=True, exist_ok=True)
    exp_fpkm.to_csv(out_path / "all_fpkm.tsv", sep="\t")
    exp_tpm.to_csv(out_path / "all_tpm.tsv", sep="\t")


if __name__ == "__main__":
    main()
