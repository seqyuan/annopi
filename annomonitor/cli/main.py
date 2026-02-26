import click


@click.group()
@click.version_option(package_name="annomonitor")
def cli():
    """annomonitor - Bioinformatics workflow orchestration framework."""
    pass


@cli.command()
@click.option("-p", "--pipeline", required=True, help="Pipeline config file path")
@click.option("-c", "--config", required=True, help="Project config file path")
@click.option("-o", "--outdir", default=".", help="Output directory")
def conf(pipeline, config, outdir):
    """Generate execution scripts from pipeline and project config."""
    click.echo(f"conf: pipeline={pipeline}, config={config}, outdir={outdir}")


@cli.command()
@click.option("-p", "--pipeline", required=True, help="Pipeline config file path")
@click.option("-c", "--config", required=True, help="Project config file path")
@click.option("-o", "--outdir", default=".", help="Output directory")
@click.option("--interval", default=30, help="Polling interval in seconds")
def run(pipeline, config, outdir, interval):
    """Execute pipeline with DAG-based task scheduling."""
    click.echo(f"run: pipeline={pipeline}, config={config}, interval={interval}")


@cli.command()
@click.argument("source")
@click.option("--update", is_flag=True, help="Update latest version")
def install(source, update):
    """Install task module from Git URL or local path."""
    click.echo(f"install: source={source}, update={update}")
