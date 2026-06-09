import io

import pikepdf


def merge_pdf_bytes(pdf_bytes_list: list[bytes]) -> bytes:
    if not pdf_bytes_list:
        raise ValueError("At least one PDF is required for merge.")

    output_pdf = pikepdf.Pdf.new()
    for pdf_bytes in pdf_bytes_list:
        with pikepdf.open(io.BytesIO(pdf_bytes)) as source_pdf:
            output_pdf.pages.extend(source_pdf.pages)

    out = io.BytesIO()
    output_pdf.save(out)
    return out.getvalue()
