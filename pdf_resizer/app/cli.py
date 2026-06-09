import json
import click
from pathlib import Path

from .services.conversion import convert_to_pdf_bytes
from .services.merge import merge_pdf_bytes
from .services.resizer import resize_pdf_bytes, resolve_size_preset

SIZE_CHOICES = ["A3", "A4", "A5", "A6", "LETTER", "LEGAL", "TABLOID", "6X9", "5X8", "4X6"]


@click.command()
@click.argument("input_paths", nargs=-1, type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.argument("output_path", type=click.Path(dir_okay=False, path_type=Path))
@click.option("--merge", is_flag=True, default=False, help="Merge multiple PDF inputs into a single document.")
@click.option("--width-mm", type=float, help="Target page width in millimeters.")
@click.option("--height-mm", type=float, help="Target page height in millimeters.")
@click.option("--size", type=click.Choice(SIZE_CHOICES, case_sensitive=False), default="A4", help="Page size preset.")
@click.option("--orientation", type=click.Choice(["portrait", "landscape"], case_sensitive=False), default="portrait", help="Page orientation for preset sizes.")
@click.option("--mode", type=click.Choice(["fit", "fill", "stretch"], case_sensitive=False), default="fit", help="Scaling mode.")
@click.option("--margin-mm", type=float, default=0.0, help="Page margin in millimeters.")
@click.option("--dpi", type=int, default=300, help="DPI used for internal content scaling.")
@click.option("--compress/--no-compress", default=False, help="Apply PDF stream compression to output.")
@click.option("--overrides-json", type=str, default=None, help="JSON string defining per-page overrides.")
def main(input_paths: tuple[Path, ...], output_path: Path, merge: bool, width_mm: float, height_mm: float, size: str, orientation: str, mode: str, margin_mm: float, dpi: int, compress: bool, overrides_json: str):
    """Resize or merge PDF files to a target output format."""
    if not input_paths:
        raise click.BadParameter("At least one input file path is required.")
    if len(input_paths) > 1 and not merge:
        raise click.BadParameter("Use --merge when supplying multiple input files.")

    documents = []
    for input_path in input_paths:
        with input_path.open("rb") as infile:
            file_bytes = infile.read()
        documents.append(convert_to_pdf_bytes(file_bytes, input_path.name))

    if merge:
        output_bytes = merge_pdf_bytes(documents)
    else:
        pdf_bytes = documents[0]
        if width_mm is None or height_mm is None:
            width_mm, height_mm = resolve_size_preset(size)
            if orientation.lower() == "landscape":
                width_mm, height_mm = height_mm, width_mm

        overrides = None
        if overrides_json:
            try:
                overrides = json.loads(overrides_json)
            except json.JSONDecodeError as exc:
                raise click.BadParameter(f"Invalid overrides JSON: {exc}")

        output_bytes = resize_pdf_bytes(
            pdf_bytes,
            width_mm=width_mm,
            height_mm=height_mm,
            mode=mode.lower(),
            margin_mm=margin_mm,
            dpi=dpi,
            compress=compress,
            per_page_overrides=overrides,
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("wb") as outfile:
        outfile.write(output_bytes)

    click.echo(f"Written output PDF to {output_path}")
