# Formato B — PDF Oficial ICFES (2025)

Analizado sobre: `PDF_RESULTADOS_AC202536138812.pdf`
Fecha análisis: 2026-06-17

## Estructura del documento

| Página | Contenido | Datos útiles |
|---|---|---|
| 1 | "¿Cómo entender mis resultados?" | ❌ Solo explicación |
| 2 | "Reporte de resultados" — Datos + global + LC | ✅ Principal |
| 3 | Detalle Matemáticas | ✅ Puntaje + nivel + percentil |
| 4 | Detalle Sociales y Ciencias Naturales | ✅ Puntajes + niveles |
| 5 | Detalle Inglés | ✅ Puntaje + nivel MCER |

La estrategia del extractor es concatenar el texto de **todas las páginas** y aplicar los patrones.

---

## Texto extraído (página 2 — fuente primaria)

```
Reporte de resultados
1. Datos del evaluado
Nombre Completo:
Yernando Jose Prieto Añez
Identificación:
P.P.T. 5357535
Número de registro:
AC202536138812
Aplicación del examen:
10/08/2025
Publicación de resultados:
10/10/2025
Municipio - Departamento:
Santa Marta - Magdalena
Código DANE:
147001007204
Establecimiento educativo:
Institucion Educativa Distrital Juan Maiguel De Osuna
2. Reporte General
Puntaje global
237 /500
...
37
3. Resultados por prueba
Lectura Crítica
Puntaje
¿En qué percentiles estás?
45/100
...
20 Estudiantes a nivel nacional
Nivel de desempeño
...
```

---

## Patrones Regex (Python — re module)

Aplicar sobre texto completo concatenado de todas las páginas con `re.DOTALL | re.IGNORECASE`.

### Detección de formato
```python
IS_FORMAT_B = r"Datos del evaluado"
IS_FORMAT_A = r"Reporte general\s+Imprimir PDF"
```

### Datos personales (página 2)

```python
# Nombre completo — línea después del label
FULL_NAME = r"Nombre Completo:\s*\n([^\n]+)"

# Tipo y número de documento — "P.P.T. 5357535", "CC 1234567", "TI 1001234567"
DOCUMENT = r"Identificación:\s*\n([A-Z][A-Z.\s]+?)\s+(\d+)"
# grupo 1 → tipo (limpiar espacios/puntos): "P.P.T." → "PPT", "C.C." → "CC"
# grupo 2 → número

# Número de registro (SNP)
SNP = r"Número de registro:\s*\n(AC\d+)"

# Fecha aplicación del examen
EXAM_DATE = r"Aplicación del examen:\s*\n(\d{2}/\d{2}/\d{4})"

# Municipio y Departamento
MUNICIPALITY_DEPT = r"Municipio\s*-\s*Departamento:\s*\n([^-\n]+?)\s*-\s*([^\n]+)"
# grupo 1 → municipio (strip), grupo 2 → departamento (strip)

# Código DANE
DANE_CODE = r"Código DANE:\s*\n(\d+)"

# Establecimiento educativo
SCHOOL = r"Establecimiento educativo:\s*\n([^\n]+)"
```

### Puntaje global

```python
# "237 /500" o "237/500"
GLOBAL_SCORE = r"Puntaje\s+global\s*[\n\s]*(\d{2,3})\s*/500"

# Percentil global — número solo después de la barra de percentil
GLOBAL_PERCENTILE = r"Tu puntaje superó al\s+(\d+)\s+%"
```

### Puntajes por prueba

```python
# Lectura Crítica — "45/100"
LECTURA = r"Lectura\s+Cr[ií]tica\s*\nPuntaje\s*\n.*?(\d{1,3})/100"

# Matemáticas
MATEMATICAS = r"Matem[aá]ticas\s*\nPuntaje\s*\n.*?(\d{1,3})/100"

# Sociales y Ciudadanas
SOCIALES = r"Sociales\s+y\s+Ciudadanas\s*\nPuntaje\s*\n.*?(\d{1,3})/100"

# Ciencias Naturales
CIENCIAS = r"Ciencias\s+Naturales\s*\nPuntaje\s*\n.*?(\d{1,3})/100"

# Inglés
INGLES = r"Ingl[eé]s\s*\nPuntaje\s*\n.*?(\d{1,3})/100"
```

### Percentiles por prueba

```python
# Patrón genérico — número después de "Estudiantes a nivel nacional"
# Aplicar con findall o en ventana de texto de cada prueba
PERCENTILE_SUBJECT = r"Estudiantes a nivel nacional\s+(\d+)"
# Aplicar en orden de aparición: [0]=LC, [1]=Mat, [2]=Soc, [3]=Cien, [4]=Ing
```

### Niveles de desempeño

```python
# Para LC, Matemáticas, Sociales, Ciencias: nivel numérico 1-4
# La flecha (▼) indica el nivel actual en la imagen, en el texto aparece como
# posición en la secuencia "1 2 3 4"
# NOTA: Este dato puede ser difícil de extraer del texto puro.
# Estrategia: extraer el nivel del texto descriptivo de habilidades
# o marcar como NULL si no se puede extraer confiablemente.

# Para Inglés: nivel MCER — "A-", "A1", "A2", "B1", "B+"
ENGLISH_LEVEL = r"Nivel de desempeño\s*\n.*?(A-|A1|A2|B1|B\+)"
```

---

## Tipos de documento conocidos

| Código en PDF | Normalizar a | Descripción |
|---|---|---|
| `C.C.` / `CC` | `CC` | Cédula de Ciudadanía |
| `T.I.` / `TI` | `TI` | Tarjeta de Identidad |
| `C.E.` / `CE` | `CE` | Cédula de Extranjería |
| `P.A.` / `PA` | `PA` | Pasaporte |
| `P.P.T.` / `PPT` | `PPT` | Permiso Por Protección Temporal |
| `P.E.P.` / `PEP` | `PEP` | Permiso Especial de Permanencia |

Normalización: eliminar puntos, strip, upper → buscar en tabla anterior.

---

## Validaciones post-extracción

```
global_score: int, 0 ≤ x ≤ 500
mathematics:  float, 0 ≤ x ≤ 100
reading:      float, 0 ≤ x ≤ 100
social:       float, 0 ≤ x ≤ 100
science:      float, 0 ≤ x ≤ 100
english:      float, 0 ≤ x ≤ 100
snp:          string, starts with "AC", len 14-16
exam_date:    date DD/MM/YYYY
```

Verificación de consistencia:
```
global_calculado = round(((lc*3 + mat*3 + soc*3 + cien*3 + ing*1) / 13) * 5)
|global_extraido - global_calculado| <= 2  → OK
|global_extraido - global_calculado| > 2   → PENDING_REVIEW (posible error OCR)
```

Esta verificación es posible porque conocemos la fórmula del ICFES (página 1 del PDF la explica).

---

## Muestra de datos del PDF analizado

```json
{
  "full_name": "Yernando Jose Prieto Añez",
  "document_type": "PPT",
  "document_number": "5357535",
  "snp": "AC202536138812",
  "exam_date": "2025-08-10",
  "municipality": "Santa Marta",
  "department": "Magdalena",
  "dane_code": "147001007204",
  "school": "Institucion Educativa Distrital Juan Maiguel De Osuna",
  "global_score": 237,
  "global_percentile": 37,
  "reading_critical": 45,
  "reading_percentile": 20,
  "mathematics": 53,
  "mathematics_percentile": 49,
  "social_citizens": 40,
  "social_percentile": 29,
  "natural_sciences": 51,
  "science_percentile": 50,
  "english": 48,
  "english_percentile": 38,
  "english_level": "A1",
  "extraction_method": "DIGITAL",
  "extraction_status": "PROCESSED"
}
```
