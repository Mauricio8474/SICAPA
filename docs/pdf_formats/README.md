# Formatos de PDF del ICFES — Catálogo

## Resumen de formatos conocidos

| | Formato A | Formato B | Formato C |
|---|---|---|---|
| **Descripción** | Web screenshot | PDF oficial nuevo | PDF oficial antiguo |
| **Período** | Cualquiera | 2020 en adelante | Antes de 2020 |
| **Nombre típico** | `ResultadosSaber11.Nombre.pdf` | `PDF_RESULTADOS_AC{SNP}.pdf` | `AC{SNP}_1.pdf` |
| **Páginas clave** | 1-2 | 5 (datos en p.2, puntajes en p.2-5) | 3 (todo en p.1) |
| **Datos personales** | ❌ Solo primer nombre | ✅ Completos | ✅ Parciales (sin municipio/colegio) |
| **Label nombre** | — | `"Nombre Completo:"` | `"Apellidos y nombres:"` |
| **Orden nombre** | — | Nombres primero | **Apellidos primero** |
| **Municipio/Colegio** | ❌ | ✅ | ❌ |
| **Formato fecha** | — | `DD/MM/YYYY` | `DD DE MES DE YYYY` |
| **Formato global** | `257/500` | `237 /500` | `su puntaje global es ‣ 284` |
| **Percentiles** | Número solo | Número solo (por página) | Símbolo `⮝48` junto al puntaje |
| **Aceptado en SICAPA** | ❌ **RECHAZAR** | ✅ Procesar | ✅ Procesar |
| **Documentación** | Este README | `format_B_2025.md` | `format_C_pre2020.md` |

---

## Árbol de detección (FieldParserService.detect_format)

```
texto_completo = concatenar todas las páginas del PDF

si "REPORTE DE RESULTADOS" en texto y "INDIVIDUAL" en texto:
    → FORMAT_C  (pre-2020)

sino si "Datos del evaluado" en texto y "Número de registro:" en texto:
    → FORMAT_B  (2020+)

sino si "Reporte general" en texto y "Imprimir PDF" en texto:
    → FORMAT_A  (web screenshot — RECHAZAR)

sino:
    → UNKNOWN   (PENDING_REVIEW)
```

---

## Campos disponibles por formato

| Campo | Formato B | Formato C |
|---|---|---|
| `full_name` | ✅ Nombres primero | ✅ Apellidos primero |
| `document_type` | ✅ | ✅ |
| `document_number` | ✅ | ✅ |
| `snp` | ✅ | ✅ |
| `exam_date` | ✅ DD/MM/YYYY | ✅ DD DE MES DE YYYY |
| `municipality` | ✅ | ❌ NULL |
| `department` | ✅ | ❌ NULL |
| `school` | ✅ | ❌ NULL |
| `dane_code` | ✅ | ❌ NULL |
| `global_score` | ✅ | ✅ |
| `global_percentile` | ✅ | ✅ |
| Puntajes 5 áreas | ✅ (pp. 2-5) | ✅ (tabla p.1) |
| Percentiles por área | ✅ | ✅ |
| Niveles de desempeño | ✅ (numérico + MCER) | ✅ (numérico + MCER) |

---

## Qué pasa con formatos desconocidos (en producción)

El sistema **nunca se bloquea** ante un formato nuevo:

1. `detect_format()` retorna `UNKNOWN`
2. `ParserGeneric` intenta extracción con patrones universales:
   - SNP: `AC\d{12,15}` — funciona en todos los formatos conocidos
   - Documento: `(CC|TI|CE|...)\s+\d+`
   - Puntajes: números 0–100 cerca de nombres de áreas
3. Si extrae todo y pasa la verificación de consistencia → `PROCESSED` (con `pdf_format = "UNKNOWN"`)
4. Si faltan campos → `PENDING_REVIEW` para corrección manual en el dashboard

## Cómo agregar soporte para un nuevo formato frecuente

Cuando varios PDFs del mismo formato nuevo llegan a PENDING_REVIEW:

1. Copiar un PDF de muestra (anonimizado) a `data/samples/`
2. Ejecutar `python -c "import pdfplumber; ..."` para ver el texto extraído real
3. Crear `docs/pdf_formats/format_D_YYYY.md` con:
   - Estructura de páginas
   - Texto extraído literal de las secciones clave
   - Patrones regex probados y verificados
   - JSON de muestra con todos los campos
4. Agregar clase `ParserFormatD` en `backend/app/services/field_parser.py`
5. Agregar condición en `detect_format()` **antes** del bloque UNKNOWN
6. Agregar tests en `backend/tests/test_extractor.py` usando el PDF de muestra
7. Re-procesar los PDFs que quedaron en PENDING_REVIEW con el nuevo parser

---

## Instrucciones para coordinadores

### Formatos aceptados (B y C)
- Solicitar a estudiantes el PDF descargado desde **icfes.gov.co → Resultados → Individuales**
- El archivo correcto tiene nombre `PDF_RESULTADOS_AC*.pdf` (nuevo) o `AC*_1.pdf` (antiguo)

### Formato rechazado (A)
Si un estudiante sube un PDF de captura web (nombre `ResultadosSaber11.*.pdf`):
- El sistema lo rechazará automáticamente
- Mensaje al coordinador: *"PDF incompleto. Pida al estudiante descargar desde icfes.gov.co → Resultados → Individuales → 2020 en adelante"*
