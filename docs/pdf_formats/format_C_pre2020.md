# Formato C — PDF Oficial ICFES (Pre-2020)

Analizado sobre: `AC201910879593_1.pdf`
Fecha análisis: 2026-06-17

## Estructura del documento

| Página | Contenido | Datos útiles |
|---|---|---|
| 1 | "REPORTE DE RESULTADOS INDIVIDUAL" — todos los datos + tabla de puntajes | ✅ Principal |
| 2 | Tabla de niveles de desempeño por prueba | ✅ Niveles |
| 3 | "¿CÓMO ENTENDER MIS RESULTADOS?" | ❌ Solo explicación |

**Diferencia clave vs Formato B:** todos los puntajes y datos personales están en la **página 1** en una sola tabla. No hay páginas separadas por asignatura.

---

## Texto extraído (página 1 — fuente primaria)

```
REPORTE DE RESULTADOS INDIVIDUAL •SABER 11•

Fecha de aplicación del examen: 10 DE MARZO DE 2019
Fecha de publicación de resultados: 11 DE MAYO DE 2019
Número de registro: AC201910879593
Apellidos y nombres: GONZÁLEZ GONZÁLEZ FABIO ANDRES
Identificación: TI 1004461783
Número y fecha acta de grado*: 04 - 06/12/2018

PUNTAJE GLOBAL
De 500 puntos posibles, su puntaje global es ‣ 284

¿EN QUÉ PERCENTIL ME ENCUENTRO?
⮝Con respecto a los estudiantes del país, usted está aquí.
⮝50

Prueba | De 100 puntos posibles, su puntaje es | ¿EN QUÉ PERCENTIL ME ENCUENTRO?
Lectura crítica    58  ⮝48
Matemáticas        69  ⮝76
Sociales y ciudadanas  57  ⮝54
Ciencias naturales  46  ⮝30
Inglés              48  ⮝30
```

## Texto extraído (página 2 — niveles)

```
Lectura crítica    3
Matemáticas        3
Sociales y ciudadanas  3
Ciencias naturales  2
Inglés             A1
```

---

## Patrones Regex (Python)

Aplicar con `re.DOTALL | re.IGNORECASE` sobre texto concatenado de todas las páginas.

### Detección de formato C
```python
IS_FORMAT_C = r"REPORTE DE RESULTADOS\s+INDIVIDUAL"
```

### Datos personales

```python
# Nombre — "Apellidos y nombres: GONZÁLEZ GONZÁLEZ FABIO ANDRES"
# ATENCIÓN: el orden es APELLIDOS primero, luego nombres
FULL_NAME_C = r"Apellidos y nombres:\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ\s]+?)(?=\n|Identificación)"

# Documento — "TI 1004461783" (misma estructura que Formato B)
DOCUMENT_C = r"Identificación:\s+([A-Z][A-Z.\s]+?)\s+(\d+)"

# SNP
SNP_C = r"Número de registro:\s+(AC\d+)"

# Fecha — "10 DE MARZO DE 2019" (formato texto largo)
EXAM_DATE_C = r"Fecha de aplicación del examen:\s+(\d{1,2}\s+DE\s+[A-Z]+\s+DE\s+\d{4})"
# Parsear con: datetime.strptime(val, "%d DE %B DE %Y") con locale es_CO
# O mapear manualmente: ENERO=1, FEBRERO=2, ... DICIEMBRE=12
```

> **Nota:** El Formato C NO contiene municipio, departamento, colegio ni código DANE.
> Estos campos quedan `NULL` en la BD para registros de este formato.

### Puntaje global

```python
# "su puntaje global es ‣ 284"
GLOBAL_SCORE_C = r"puntaje global es\s*[‣►▶]\s*(\d{2,3})"

# Percentil global — "⮝50" (después de "usted está aquí")
GLOBAL_PERCENTILE_C = r"usted está\s+aqu[ií]\.\s*\n.*?[⮝▲]\s*(\d+)"
# Alternativa más simple: primer número después de "⮝" o "▲" en el bloque global
```

### Puntajes y percentiles por prueba (tabla página 1)

```python
# Cada línea tiene: Nombre_prueba + puntaje + ⮝ + percentil
# El símbolo ⮝ es U+2B9D

LECTURA_C    = r"Lectura\s+cr[ií]tica\s+(\d{1,3})\s+[⮝▲](\d+)"
MATEMATICAS_C = r"Matem[aá]ticas\s+(\d{1,3})\s+[⮝▲](\d+)"
SOCIALES_C   = r"Sociales\s+y\s+ciudadanas\s+(\d{1,3})\s+[⮝▲](\d+)"
CIENCIAS_C   = r"Ciencias\s+naturales\s+(\d{1,3})\s+[⮝▲](\d+)"
INGLES_C     = r"Ingl[eé]s\s+(\d{1,3})\s+[⮝▲](\d+)"
# grupo 1 → puntaje, grupo 2 → percentil
```

### Niveles de desempeño (página 2)

```python
# Aparecen como: "Nombre_prueba  NIVEL" en tabla
NIVEL_LECTURA_C    = r"Lectura\s+cr[ií]tica\s+(\d)"
NIVEL_MAT_C        = r"Matem[aá]ticas\s+(\d)"
NIVEL_SOC_C        = r"Sociales\s+y\s+ciudadanas\s+(\d)"
NIVEL_CIEN_C       = r"Ciencias\s+naturales\s+(\d)"
NIVEL_INGLES_C     = r"Ingl[eé]s\s+(A-|A1|A2|B1|B\+)"
```

---

## Mapeo de meses (para parsear fecha en español sin locale)

```python
MESES = {
    "ENERO": 1, "FEBRERO": 2, "MARZO": 3, "ABRIL": 4,
    "MAYO": 5, "JUNIO": 6, "JULIO": 7, "AGOSTO": 8,
    "SEPTIEMBRE": 9, "OCTUBRE": 10, "NOVIEMBRE": 11, "DICIEMBRE": 12
}
# "10 DE MARZO DE 2019" → date(2019, 3, 10)
```

---

## Muestra de datos del PDF analizado

```json
{
  "full_name": "GONZÁLEZ GONZÁLEZ FABIO ANDRES",
  "name_order": "apellidos_primero",
  "document_type": "TI",
  "document_number": "1004461783",
  "snp": "AC201910879593",
  "exam_date": "2019-03-10",
  "municipality": null,
  "department": null,
  "dane_code": null,
  "school": null,
  "global_score": 284,
  "global_percentile": 50,
  "reading_critical": 58,
  "reading_percentile": 48,
  "reading_level": 3,
  "mathematics": 69,
  "mathematics_percentile": 76,
  "mathematics_level": 3,
  "social_citizens": 57,
  "social_percentile": 54,
  "social_level": 3,
  "natural_sciences": 46,
  "science_percentile": 30,
  "science_level": 2,
  "english": 48,
  "english_percentile": 30,
  "english_level": "A1",
  "pdf_format": "FORMAT_C",
  "extraction_method": "DIGITAL",
  "extraction_status": "PROCESSED"
}
```
