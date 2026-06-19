"""
Genera un PDF escaneado sintético a partir del PDF digital de Formato C.

Uso:
    python scripts/make_scanned_sample.py

Requiere: Pillow, pypdfium2, reportlab
    pip install pypdfium2 reportlab

Salida: data/samples/scanned_test.pdf
El archivo resultante simula un PDF escaneado (imagen-only, sin texto digital),
lo que activa el pipeline OCR en PDFExtractorService.
"""
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
SOURCE_CANDIDATES = [
    REPO_ROOT / "data/samples/AC201910879593_1.pdf",
    Path("C:/Users/Local PC/Desktop/AC201910879593_1.pdf"),
]
OUTPUT = REPO_ROOT / "data/samples/scanned_test.pdf"


def main() -> None:
    source = next((p for p in SOURCE_CANDIDATES if p.exists()), None)
    if source is None:
        print("ERROR: No se encontró el PDF fuente.")
        print("  Coloca AC201910879593_1.pdf en data/samples/ y vuelve a ejecutar.")
        sys.exit(1)

    try:
        import pypdfium2 as pdfium
    except ImportError:
        print("ERROR: pip install pypdfium2")
        sys.exit(1)

    try:
        from PIL import Image
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
    except ImportError:
        print("ERROR: pip install Pillow reportlab")
        sys.exit(1)

    import io

    doc = pdfium.PdfDocument(str(source))
    page_images: list[Image.Image] = []

    for i in range(len(doc)):
        bitmap = doc[i].render(scale=2.0)
        page_images.append(bitmap.to_pil().convert("RGB"))

    # Build image-only PDF via reportlab
    c = canvas.Canvas(str(OUTPUT), pagesize=A4)
    a4_w, a4_h = A4

    for img in page_images:
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85)
        buf.seek(0)
        c.drawImage(
            buf, 0, 0, width=a4_w, height=a4_h,
            preserveAspectRatio=True, anchor="c",
        )
        c.showPage()

    c.save()
    print(f"✅ PDF escaneado sintético generado: {OUTPUT}")
    print(f"   Páginas: {len(page_images)}")
    print("   Ahora puedes ejecutar: pytest tests/test_ocr_extractor.py -v")


if __name__ == "__main__":
    main()
