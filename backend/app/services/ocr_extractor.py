"""OCR fallback for scanned PDFs.

PaddleOCR and pypdfium2 are imported lazily inside extract() so that the module
can be imported on environments where those packages are not installed (e.g.,
local Python 3.14 dev machines). The failure surfaces only when OCR is actually
invoked.
"""
from pathlib import Path


class OCRError(Exception):
    pass


_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        try:
            from paddleocr import PaddleOCR  # noqa: PLC0415
        except ImportError as exc:
            raise OCRError(
                "PaddleOCR no instalado — pip install paddleocr paddlepaddle"
            ) from exc
        _engine = PaddleOCR(use_angle_cls=True, lang="es", show_log=False)
    return _engine


class OCRExtractorService:

    @staticmethod
    def extract(path: str | Path) -> str:
        """Render each PDF page to a raster image and run PaddleOCR on it.

        Returns concatenated text from all pages.
        """
        try:
            import pypdfium2 as pdfium  # noqa: PLC0415
        except ImportError as exc:
            raise OCRError(
                "pypdfium2 no instalado — pip install pypdfium2"
            ) from exc

        import numpy as np  # noqa: PLC0415 — already in requirements

        engine = _get_engine()
        doc = pdfium.PdfDocument(str(Path(path)))
        pages_text: list[str] = []

        for i in range(len(doc)):
            page = doc[i]
            bitmap = page.render(scale=2.0)        # 2× scale → better OCR quality
            pil_image = bitmap.to_pil().convert("RGB")
            image_bgr = np.array(pil_image)[:, :, ::-1]  # RGB → BGR for PaddleOCR

            result = engine.ocr(image_bgr, cls=True)
            if result and result[0]:
                lines = [line[1][0] for line in result[0] if line]
                pages_text.append("\n".join(lines))

        return "\n".join(pages_text)
