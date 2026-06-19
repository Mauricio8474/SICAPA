"""
Format B (2020+): PDF_RESULTADOS_AC*.pdf  — official ICFES digital PDF.
Regex patterns are validated against data/samples/PDF_RESULTADOS_AC202536138812.pdf.

Layout quirk: pdfplumber flattens multi-column pages so labels land on one line
and all values land on the next line, e.g.:
  "Nombre Completo: Identificación: Número de registro: ..."
  "Yernando Jose Prieto Añez P.P.T. 5357535 AC202536138812 ..."
All patterns below account for this layout.
"""
import re
from dataclasses import dataclass
from datetime import date

PDF_FORMAT_B = "FORMAT_B"
PDF_FORMAT_A = "FORMAT_A"
PDF_FORMAT_C = "FORMAT_C"
PDF_FORMAT_UNKNOWN = "UNKNOWN"

_DOC_TYPE_NORM: dict[str, str] = {
    "CC": "CC", "C.C.": "CC",
    "TI": "TI", "T.I.": "TI",
    "CE": "CE", "C.E.": "CE",
    "PA": "PA", "P.A.": "PA",
    "PPT": "PPT", "P.P.T.": "PPT",
    "PEP": "PEP", "P.E.P.": "PEP",
}

_DOC_PATTERN = r"(?:C\.C\.|T\.I\.|C\.E\.|P\.A\.|P\.P\.T\.|P\.E\.P\.)"


@dataclass
class ParsedResult:
    full_name: str
    document_type: str
    document_number: str
    snp: str
    exam_date: date | None
    municipality: str | None
    department: str | None
    dane_code: str | None
    school: str | None
    global_score: int
    global_percentile: int | None
    reading_critical: float
    reading_percentile: int | None
    mathematics: float
    mathematics_percentile: int | None
    social_citizens: float
    social_percentile: int | None
    natural_sciences: float
    science_percentile: int | None
    english: float
    english_percentile: int | None
    english_level: str | None
    pdf_format: str


def detect_format(text: str) -> str:
    if re.search(r"Reporte general\s+Imprimir PDF", text, re.IGNORECASE):
        return PDF_FORMAT_A
    if re.search(r"Datos del evaluado", text, re.IGNORECASE):
        return PDF_FORMAT_B
    if re.search(r"REPORTE DE RESULTADOS\s+INDIVIDUAL", text, re.IGNORECASE):
        return PDF_FORMAT_C
    return PDF_FORMAT_UNKNOWN


class ParserFormatB:

    def parse(self, text: str) -> ParsedResult:
        subjects = self._subject_scores(text)
        return ParsedResult(
            full_name=self._name(text),
            document_type=self._doc_type(text),
            document_number=self._doc_number(text),
            snp=self._snp(text),
            exam_date=self._exam_date(text),
            municipality=self._municipality(text),
            department=self._department(text),
            dane_code=self._dane(text),
            school=self._school(text),
            global_score=self._global_score(text),
            global_percentile=self._global_percentile(text),
            pdf_format=PDF_FORMAT_B,
            **subjects,
        )

    def _name(self, text: str) -> str:
        m = re.search(
            rf"Nombre Completo:.*\n(.+?)\s+{_DOC_PATTERN}\s+\d",
            text,
        )
        if not m:
            raise ValueError("No se pudo extraer el nombre del evaluado")
        return m.group(1).strip()

    def _doc_type(self, text: str) -> str:
        m = re.search(rf"\b({_DOC_PATTERN})\s+\d", text)
        if not m:
            raise ValueError("No se pudo extraer el tipo de documento")
        raw = m.group(1).upper().replace(" ", "")
        return _DOC_TYPE_NORM.get(raw, raw)

    def _doc_number(self, text: str) -> str:
        m = re.search(rf"{_DOC_PATTERN}\s+(\d{{5,12}})\b", text)
        if not m:
            raise ValueError("No se pudo extraer el número de documento")
        return m.group(1)

    def _snp(self, text: str) -> str:
        m = re.search(r"\b(AC\d{12,14})\b", text)
        if not m:
            raise ValueError("No se pudo extraer el número de registro (SNP)")
        return m.group(1)

    def _exam_date(self, text: str) -> date | None:
        dates = re.findall(r"\b(\d{2}/\d{2}/\d{4})\b", text)
        if not dates:
            return None
        try:
            day, month, year = dates[0].split("/")
            return date(int(year), int(month), int(day))
        except ValueError:
            return None

    def _municipality(self, text: str) -> str | None:
        m = re.search(r"([^-\n\d\t]+?)\s*-\s*([^\n\d]+?)\s+\d{10,14}", text)
        return m.group(1).strip() if m else None

    def _department(self, text: str) -> str | None:
        m = re.search(r"([^-\n\d\t]+?)\s*-\s*([^\n\d]+?)\s+\d{10,14}", text)
        return m.group(2).strip() if m else None

    def _dane(self, text: str) -> str | None:
        m = re.search(r"C[oó]digo DANE:.*\n[^\n]+?(\d{10,14})\s+[^\n]+", text)
        return m.group(1) if m else None

    def _school(self, text: str) -> str | None:
        m = re.search(r"C[oó]digo DANE:.*\n[^\n]+?\d{10,14}\s+([^\n]+)", text)
        return m.group(1).strip() if m else None

    def _global_score(self, text: str) -> int:
        m = re.search(r"(\d{2,3})\n/500", text)
        if not m:
            raise ValueError("No se pudo extraer el puntaje global")
        score = int(m.group(1))
        if not (0 <= score <= 500):
            raise ValueError(f"Puntaje global fuera de rango: {score}")
        return score

    def _global_percentile(self, text: str) -> int | None:
        m = re.search(r"Tu puntaje superó al\s+(\d+)\s+%", text, re.IGNORECASE)
        return int(m.group(1)) if m else None

    def _subject_scores(self, text: str) -> dict:
        # Scores appear immediately before "Puntaje /100" (same line or line above)
        # Order in document: LC (p.2), Mat (p.3), Soc (p.4), Cien (p.4), Ing (p.5)
        scores = re.findall(r"(\d{1,3})(?:[^\n]*)?\nPuntaje\s+/100", text)

        # Percentiles: global appears first ("Estudiantes a nivel nacional\n37 Tu puntaje...")
        # then LC, Mat, Soc, Cien, Ing appear inline ("Estudiantes a nivel nacional 20")
        percentiles = re.findall(r"Estudiantes a nivel nacional\s+(\d+)", text)

        m = re.search(r"Puntaje\s+/100\s+(A-|A1|A2|B1|B\+)", text)
        english_level = m.group(1) if m else None

        if len(scores) < 5:
            raise ValueError(
                f"Se esperaban 5 puntajes por área, se extrajeron {len(scores)}"
            )

        lc, mat, soc, cien, eng = [float(s) for s in scores[:5]]

        # percentiles[0] = global (already extracted separately), [1..5] = subjects
        def _pct(idx: int) -> int | None:
            return int(percentiles[idx]) if len(percentiles) > idx else None

        return {
            "reading_critical": lc,
            "reading_percentile": _pct(1),
            "mathematics": mat,
            "mathematics_percentile": _pct(2),
            "social_citizens": soc,
            "social_percentile": _pct(3),
            "natural_sciences": cien,
            "science_percentile": _pct(4),
            "english": eng,
            "english_percentile": _pct(5),
            "english_level": english_level,
        }


class ParserFormatC:
    """
    Format C (pre-2020): AC*_1.pdf — "REPORTE DE RESULTADOS INDIVIDUAL".
    All data on page 1; no municipality, school, or DANE code available.
    Name stored as-is (APELLIDOS first per ICFES convention of that era).
    Regex patterns validated against data from docs/pdf_formats/format_C_pre2020.md.
    Arrow glyphs (‣ U+2023, ⮝ U+2B9D) are made optional — pdfplumber may strip them.
    """

    _MESES: dict[str, int] = {
        "ENERO": 1, "FEBRERO": 2, "MARZO": 3, "ABRIL": 4,
        "MAYO": 5, "JUNIO": 6, "JULIO": 7, "AGOSTO": 8,
        "SEPTIEMBRE": 9, "OCTUBRE": 10, "NOVIEMBRE": 11, "DICIEMBRE": 12,
    }

    def parse(self, text: str) -> ParsedResult:
        subjects = self._subject_scores(text)
        return ParsedResult(
            full_name=self._name(text),
            document_type=self._doc_type(text),
            document_number=self._doc_number(text),
            snp=self._snp(text),
            exam_date=self._exam_date(text),
            municipality=None,
            department=None,
            dane_code=None,
            school=None,
            global_score=self._global_score(text),
            global_percentile=self._global_percentile(text),
            pdf_format=PDF_FORMAT_C,
            **subjects,
        )

    def _name(self, text: str) -> str:
        m = re.search(
            r"Apellidos y nombres:\s+(.+?)(?=\n|Identificaci)",
            text,
            re.IGNORECASE,
        )
        if not m:
            raise ValueError("No se pudo extraer el nombre del evaluado")
        return m.group(1).strip()

    def _doc_type(self, text: str) -> str:
        m = re.search(r"Identificaci[oó]n:\s+([A-Z][A-Z.\s]{0,10}?)\s+(\d+)", text, re.IGNORECASE)
        if not m:
            raise ValueError("No se pudo extraer el tipo de documento")
        raw = m.group(1).upper().strip().replace(" ", "")
        return _DOC_TYPE_NORM.get(raw, raw)

    def _doc_number(self, text: str) -> str:
        m = re.search(r"Identificaci[oó]n:\s+[A-Z][A-Z.\s]{0,10}?\s+(\d{5,12})", text, re.IGNORECASE)
        if not m:
            raise ValueError("No se pudo extraer el número de documento")
        return m.group(1)

    def _snp(self, text: str) -> str:
        m = re.search(r"N[uú]mero de registro:\s+(AC\d{12,15})", text, re.IGNORECASE)
        if not m:
            m = re.search(r"\b(AC\d{12,14})\b", text)
        if not m:
            raise ValueError("No se pudo extraer el número de registro (SNP)")
        return m.group(1)

    def _exam_date(self, text: str) -> date | None:
        m = re.search(
            r"Fecha de aplicaci[oó]n del examen:\s+(\d{1,2})\s+DE\s+([A-Z]+)\s+DE\s+(\d{4})",
            text,
            re.IGNORECASE,
        )
        if not m:
            return None
        day, month_str, year = int(m.group(1)), m.group(2).upper(), int(m.group(3))
        month = self._MESES.get(month_str)
        if not month:
            return None
        try:
            return date(year, month, day)
        except ValueError:
            return None

    def _global_score(self, text: str) -> int:
        # Layout varies by pdfplumber column-flattening:
        # - fixture/doc: "puntaje global es ‣ 284" (score after label)
        # - real PDF:    "su ‣ 284\npuntaje global es" (score before label)
        # Pattern 2 intentionally includes "es" to avoid matching the "PUNTAJE GLOBAL"
        # column header that appears earlier in the page without "es".
        patterns = [
            r"puntaje global es\D{0,15}?(\d{2,3})",
            r"(\d{2,3})\D{0,5}?puntaje global es",
            r"ponibles,?\s+su\D{0,15}?(\d{2,3})",
        ]
        for pat in patterns:
            m = re.search(pat, text, re.IGNORECASE | re.DOTALL)
            if m:
                score = int(m.group(1))
                if 0 <= score <= 500:
                    return score
        raise ValueError("No se pudo extraer el puntaje global")

    def _global_percentile(self, text: str) -> int | None:
        # In the real PDF pdfplumber flattens multi-column layout so "usted está"
        # and "aquí" may land on different lines with unrelated text between them.
        # Instead, anchor to "¿EN QUÉ PERCENTIL ME ENCUENTRO?" and find the FIRST
        # arrow glyph (⮝) followed directly by a number in that section.
        m = re.search(
            r"PERCENTIL ME ENCUENTRO\?.*?[⮝▲]\s*(\d+)",
            text,
            re.IGNORECASE | re.DOTALL,
        )
        return int(m.group(1)) if m else None

    def _subject_scores(self, text: str) -> dict:
        def _score_and_pct(pattern: str) -> tuple[float, int | None]:
            m = re.search(pattern, text, re.IGNORECASE)
            if not m:
                return None, None
            return float(m.group(1)), int(m.group(2)) if m.lastindex >= 2 else None

        # Table rows: "Subject  SCORE  [⮝]PERCENTILE" — arrow optional
        lc, lc_p = _score_and_pct(r"Lectura\s+cr[ií]tica\s+(\d{1,3})\D{0,5}?(\d+)")
        mat, mat_p = _score_and_pct(r"Matem[aá]ticas\s+(\d{1,3})\D{0,5}?(\d+)")
        cien, cien_p = _score_and_pct(r"Ciencias\s+naturales\s+(\d{1,3})\D{0,5}?(\d+)")
        eng, eng_p = _score_and_pct(r"Ingl[eé]s\s+(\d{1,3})\D{0,5}?(\d+)")

        # "Sociales y ciudadanas" may split across lines in real PDFs:
        # fixture: "Sociales y ciudadanas  57  ⮝54"
        # real PDF: "Sociales y\n57\nciudadanas ⮝\n54"
        soc, soc_p = _score_and_pct(r"Sociales\s+y\s+ciudadanas\s+(\d{1,3})\D{0,10}?(\d+)")
        if soc is None:
            soc, soc_p = _score_and_pct(r"Sociales\s+y\s+(\d{1,3})\s*\nciudadanas\D{0,15}?(\d+)")

        missing = [
            name for name, val in [
                ("Lectura crítica", lc), ("Matemáticas", mat),
                ("Sociales y ciudadanas", soc), ("Ciencias naturales", cien),
                ("Inglés", eng),
            ]
            if val is None
        ]
        if missing:
            raise ValueError(f"Puntajes faltantes para: {', '.join(missing)}")

        # English level from page 2: "Inglés  A1" (A-|A1|A2|B1|B+)
        m_lvl = re.search(r"Ingl[eé]s\s+(A-|A1|A2|B1|B\+)", text, re.IGNORECASE)
        english_level = m_lvl.group(1).upper() if m_lvl else None

        return {
            "reading_critical": lc,
            "reading_percentile": lc_p,
            "mathematics": mat,
            "mathematics_percentile": mat_p,
            "social_citizens": soc,
            "social_percentile": soc_p,
            "natural_sciences": cien,
            "science_percentile": cien_p,
            "english": eng,
            "english_percentile": eng_p,
            "english_level": english_level,
        }


def check_score_consistency(r: "ParsedResult") -> bool:
    """Return True when the extracted global_score matches the ICFES formula ±2 points."""
    calculated = round(
        ((r.reading_critical * 3 + r.mathematics * 3 +
          r.social_citizens * 3 + r.natural_sciences * 3 +
          r.english * 1) / 13) * 5
    )
    return abs(r.global_score - calculated) <= 2


class FieldParserService:

    _parsers: dict[str, ParserFormatB | ParserFormatC] = {
        PDF_FORMAT_B: ParserFormatB(),
        PDF_FORMAT_C: ParserFormatC(),
    }

    @classmethod
    def parse(cls, text: str, fmt: str) -> ParsedResult:
        parser = cls._parsers.get(fmt)
        if parser is None:
            raise ValueError(f"Sin parser disponible para formato '{fmt}'")
        return parser.parse(text)
