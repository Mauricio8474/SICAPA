# PROJECT_BRIEF.md

# Sistema Inteligente de Caracterización y Analítica Predictiva de Admitidos (SICAPA)

## Contexto

La Institución Universitaria de Santa Marta requiere una plataforma para capturar, analizar y explotar los resultados de las Pruebas Saber 11 de los estudiantes admitidos en los programas:

* Ingeniería de Datos e Inteligencia Artificial
* Ingeniería Topográfica y Geomática
* Ingeniería Eléctrica

Actualmente los resultados son entregados mediante archivos PDF individuales y no existe un proceso automatizado para consolidar la información ni generar análisis institucionales.

El propósito principal es identificar tempranamente brechas académicas para diseñar cursos nivelatorios antes del inicio de clases y construir modelos predictivos de desempeño académico y permanencia estudiantil.

---

# Problema

Actualmente:

* Los resultados Saber 11 se encuentran dispersos en archivos PDF.
* No existe una base de datos consolidada.
* El análisis es manual.
* No existen indicadores automáticos de riesgo académico.
* No hay mecanismos de recomendación para cursos nivelatorios.
* No existe integración entre resultados Saber 11 y desempeño universitario.

---

# Objetivos del MVP

## Objetivo General

Construir una plataforma local que permita:

1. Extraer automáticamente resultados Saber 11.
2. Almacenar la información en una base de datos.
3. Caracterizar cohortes de estudiantes.
4. Generar recomendaciones de nivelación.
5. Preparar la infraestructura para modelos predictivos futuros.

---

# Restricciones Técnicas

## Restricción Principal

NO utilizar servicios pagos de IA ni APIs comerciales.

No utilizar:

* OpenAI API
* Claude API
* Gemini API
* Azure Document Intelligence

La solución debe funcionar completamente en infraestructura propia.

---

# Stack Tecnológico

## Backend

Python 3.12

Framework:

FastAPI

---

## Base de Datos

PostgreSQL

---

## Frontend

Streamlit

---

## ORM

SQLAlchemy

---

## Migraciones

Alembic

---

## Análisis de Datos

Pandas

NumPy

Scikit-Learn

---

## OCR

### Método Primario

pdfplumber

Objetivo:

Extraer texto directamente desde PDFs digitales.

---

### Método Secundario

PaddleOCR

Objetivo:

Procesar PDFs escaneados.

---

## Visualización

Plotly

---

# Estrategia de Extracción

## Fase 1

Intentar extracción directa.

Flujo:

PDF

↓

pdfplumber

↓

Texto

↓

Regex

↓

Datos estructurados

---

## Fase 2

Si no existe texto digital:

PDF

↓

Conversión a imagen

↓

PaddleOCR

↓

Regex

↓

Datos estructurados

---

# Información a Extraer

## Identificación

* Nombre completo
* Tipo documento
* Número documento
* SNP
* Fecha presentación

---

## Resultados Saber 11

* Puntaje global
* Lectura Crítica
* Matemáticas
* Sociales y Ciudadanas
* Ciencias Naturales
* Inglés

---

## Datos Complementarios

Cuando existan:

* Género
* Municipio
* Departamento
* Colegio
* Calendario
* Naturaleza de la institución

---

# Entidades del Sistema

## Student

```python
Student
    id
    document_number
    full_name
    municipality
    school
    admission_period
```

## ICFESResult

```python
ICFESResult
    id
    student_id
    snp
    global_score
    mathematics
    reading
    social
    science
    english
```

## Program

```python
Program
    id
    name
```

## Admission

```python
Admission
    id
    student_id
    program_id
    cohort
```

## Recommendation

```python
Recommendation
    id
    student_id
    recommendation_type
    priority
    reason
```

---

# Reglas de Negocio

## Regla 1

Todo estudiante admitido debe tener asociado un resultado Saber 11.

---

## Regla 2

Si el PDF no puede procesarse automáticamente:

Estado = PENDIENTE_REVISION

---

## Regla 3

Generar recomendación automática.

### Matemáticas

Si Matemáticas < 50

Generar:

"NIVELACION_MATEMATICAS"

---

### Lectura Crítica

Si Lectura Crítica < 50

Generar:

"NIVELACION_LECTURA"

---

### Inglés

Si Inglés < 50

Generar:

"NIVELACION_INGLES"

---

## Regla 4

Asignar nivel de riesgo.

### Bajo

Global >= 300

### Medio

Global 250-299

### Alto

Global < 250

---

# Casos de Uso

## CU-01

Carga individual de PDF.

Actor:

Coordinador.

Resultado:

Registro almacenado.

---

## CU-02

Carga masiva.

Actor:

Coordinador.

Entrada:

Carpeta con PDFs.

Resultado:

Procesamiento masivo.

---

## CU-03

Dashboard de caracterización.

Actor:

Coordinador.

Visualizar:

* Promedios
* Distribuciones
* Comparativos

---

## CU-04

Reporte de riesgo.

Actor:

Coordinador.

Visualizar:

Estudiantes que requieren nivelación.

---

# Dashboard Requerido

## Vista General

Indicadores:

* Admitidos procesados
* Promedio global
* Promedio matemáticas
* Promedio lectura crítica
* Promedio ciencias
* Promedio sociales
* Promedio inglés

---

## Vista por Programa

Filtros:

* Programa
* Cohorte
* Periodo

---

## Vista Territorial

Mapa:

* Municipios
* Departamentos

---

## Vista de Nivelación

Mostrar:

* Estudiantes en riesgo
* Tipo de nivelación requerida

---

# Roadmap

## Sprint 1

Estructura proyecto

Base de datos

CRUD

---

## Sprint 2

Extractor PDF

pdfplumber

Regex

---

## Sprint 3

PaddleOCR

Procesamiento de escaneos

---

## Sprint 4

Dashboard Streamlit

---

## Sprint 5

Motor de recomendaciones

---

## Sprint 6

Modelos predictivos

---

# Fase Predictiva (No MVP)

Objetivo:

Predecir:

* Riesgo de pérdida académica
* Riesgo de deserción
* Probabilidad de aprobar Cálculo I
* Probabilidad de aprobar Física I
* Probabilidad de aprobar Programación I

Modelos sugeridos:

* Decision Tree
* Random Forest
* XGBoost

---

# Preguntas Analíticas que el Sistema Debe Responder

1. ¿Cuál es el perfil Saber 11 de cada programa?

2. ¿Qué competencias presentan mayor debilidad?

3. ¿Qué porcentaje requiere nivelación?

4. ¿Qué municipios aportan estudiantes con mejores resultados?

5. ¿Qué colegios aportan estudiantes con mejores resultados?

6. ¿Qué variables predicen mejor el rendimiento universitario?

7. ¿Qué variables predicen mejor la deserción?

8. ¿Cuál es el perfil de riesgo de cada cohorte?

9. ¿Qué impacto tienen los cursos nivelatorios?

10. ¿Cómo evoluciona la calidad de ingreso a través del tiempo?

---

# Entregables Esperados

Generar:

1. docs/specs.md

2. AGENTS.md

3. Estructura completa del proyecto FastAPI

4. Scripts de extracción PDF

5. Base de datos PostgreSQL

6. Dashboard Streamlit

7. Docker Compose para despliegue local

8. Manual técnico

9. Manual de usuario

10. Dataset de ejemplo para pruebas
