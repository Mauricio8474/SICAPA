# Manual de Usuario — SICAPA

**Audiencia:** Coordinadores académicos de la Institución Universitaria de Santa Marta  
**Versión:** 1.0 — MVP

---

## ¿Qué hace SICAPA?

SICAPA recibe los PDFs de resultados Saber 11 que el ICFES entrega individualmente a cada estudiante, extrae automáticamente los puntajes y genera:

- Un perfil académico de cada admitido
- Estadísticas comparativas por programa y cohorte
- Recomendaciones de nivelación para las áreas con mayor debilidad

No requiere digitar datos manualmente; basta con subir los archivos PDF.

---

## Acceso al sistema

Abrir el navegador y entrar a:

```
http://localhost:8501
```

El sistema tiene cinco páginas en el menú lateral izquierdo.

---

## Página 1 — Carga de PDFs

### Subir un PDF individual

1. Seleccionar la página **Carga** en el menú
2. En el panel izquierdo, elegir la **Cohorte** (ej. `2024-2`) y el **Programa** (`IDIA`, `ITG` o `IE`)
3. En la pestaña **Individual**, hacer clic en "Browse files" y seleccionar el PDF del estudiante
4. Clic en **Procesar PDF**
5. El resultado aparece en segundos:
   - `SUCCESS` → extracción correcta
   - `PENDING_REVIEW` → inconsistencia detectada, requiere revisión manual
   - `REJECTED` → formato A (captura web), no procesable
   - `FAILED` → archivo corrupto o error inesperado

### Subir múltiples PDFs a la vez

1. Seleccionar la pestaña **Batch**
2. Seleccionar todos los PDFs (se pueden seleccionar varios con Ctrl+clic)
3. Elegir cohorte y programa
4. Clic en **Procesar lote**
5. Aparece una barra de progreso; esperar a que termine

> **Nota sobre formatos:** SICAPA acepta PDFs Formato B (2020 en adelante, nombre `PDF_RESULTADOS_AC*.pdf`) y Formato C (pre-2020, nombre `AC*_1.pdf`). Si un estudiante entrega una captura de pantalla web (Formato A), el sistema la rechazará con un mensaje explicativo — pedir al estudiante que descargue el PDF oficial desde icfes.gov.co.

---

## Página 2 — Dashboard General

Muestra un resumen de todos los estudiantes procesados.

**Indicadores principales (KPIs):**
- Total de estudiantes procesados
- Promedio de puntaje global
- Distribución de riesgo (bajo / medio / alto)

**Gráficas disponibles:**
- Distribución de puntaje global (histograma)
- Promedios por área (barras)
- Distribución de niveles de inglés (MCER: A-, A1, A2, B1, B+)

Usar el panel lateral para filtrar por **Cohorte** o **Programa**.

---

## Página 3 — Por Programa

Compara los promedios entre los tres programas académicos (IDIA, ITG, IE).

- Ver qué programa tiene mejores promedios en cada área
- Filtrar por cohorte para comparar entre semestres
- Las barras rojas indican áreas por debajo del umbral de nivelación configurado

---

## Página 4 — Territorial

Muestra de dónde provienen los estudiantes admitidos.

- Mapa de distribución por departamento
- Tabla con los 20 municipios de mayor procedencia
- Promedio de puntaje global por origen geográfico

Útil para identificar si estudiantes de ciertos municipios presentan brechas sistemáticas.

---

## Página 5 — Nivelación

Esta es la página más importante para la gestión académica. Tiene tres pestañas:

### Pestaña: Riesgo Alto

Lista todos los estudiantes con **puntaje global < 250** (riesgo alto).  
Ordenados de menor a mayor puntaje.

Acciones sugeridas: priorizar estos estudiantes para entrevista o tutoría antes del inicio de clases.

### Pestaña: Por Área

Muestra **todos los estudiantes que requieren nivelación** en al menos un área (Matemáticas, Lectura Crítica o Inglés), usando los umbrales configurados en el sistema.

Columnas de la tabla:
| Columna | Descripción |
|---|---|
| Nombre | Nombre completo del estudiante |
| Documento | Número de documento |
| Programa | Programa académico asignado |
| Cohorte | Semestre de admisión |
| Global | Puntaje global Saber 11 (0–500) |
| Mat. | Puntaje Matemáticas (0–100) |
| L.Crít. | Puntaje Lectura Crítica (0–100) |
| Inglés | Puntaje Inglés (0–100) |
| Riesgo | 🔴 alto / 🟡 medio / 🟢 bajo |

**Distribución de recomendaciones:** tabla de frecuencia que muestra cuántos estudiantes tienen cada tipo de recomendación activa (útil para dimensionar los cursos nivelatorios).

**Detalle individual:** buscar un estudiante por nombre o documento para ver sus puntajes por área y las recomendaciones generadas automáticamente.

### Pestaña: Revisión Manual

Lista los PDFs que el sistema procesó parcialmente y necesitan corrección humana (`PENDING_REVIEW`).

**¿Cuándo ocurre esto?**
- El puntaje global extraído no coincide con la fórmula ICFES (diferencia > 2 puntos)
- Faltó extraer algún campo obligatorio
- El formato del PDF no fue reconocido completamente

**Cómo corregir:**
1. Revisar la columna `error_message` para entender qué falló
2. Escribir el número de documento del estudiante en el campo de búsqueda
3. Seleccionar el estudiante y completar los campos manualmente
4. Clic en **Guardar corrección**
5. El sistema recalcula la consistencia y regenera las recomendaciones automáticamente

---

## Tipos de recomendación

El sistema genera recomendaciones automáticamente al procesar cada PDF:

| Recomendación | Condición | Prioridad |
|---|---|---|
| `NIVELACION_MATEMATICAS` | Matemáticas < umbral | 🔴 HIGH si brecha ≥ 15 pts / 🟡 MEDIUM si menor |
| `NIVELACION_LECTURA` | Lectura Crítica < umbral | 🔴 HIGH si brecha ≥ 15 pts / 🟡 MEDIUM si menor |
| `NIVELACION_INGLES` | Inglés < umbral | 🔴 HIGH si brecha ≥ 15 pts / 🟡 MEDIUM si menor |
| `RIESGO_ACADEMICO` | Global < 300 | 🔴 HIGH si global < 250 / 🟡 MEDIUM si 250–299 |

Los umbrales (por defecto 50 para cada área, 300/250 para riesgo) son configurables por el administrador del sistema en el archivo `.env`.

---

## Niveles de riesgo

| Nivel | Condición | Acción sugerida |
|---|---|---|
| 🟢 Bajo | Global ≥ 300 | Seguimiento rutinario |
| 🟡 Medio | Global 250–299 | Monitoreo en primer semestre |
| 🔴 Alto | Global < 250 | Intervención temprana antes de inicio de clases |

---

## Preguntas frecuentes

**¿Qué hago si el sistema rechaza un PDF?**  
El PDF es de Formato A (captura de pantalla web). Pedir al estudiante que inicie sesión en [icfes.gov.co](https://www.icfes.gov.co) → Resultados → Individuales → descargar el PDF oficial (no hacer captura de pantalla).

**¿Qué hago si un estudiante aparece en Revisión Manual?**  
Revisar el campo `error_message`. Si el error es de consistencia, comparar el PDF original del estudiante con los valores ingresados. Corregir manualmente en la Página 5, pestaña "Revisión Manual".

**¿Puedo subir el mismo PDF dos veces?**  
No hay problema — el sistema detecta duplicados por hash SHA-256 y devuelve el resultado anterior sin reprocesar.

**¿Los umbrales de nivelación son fijos?**  
No. El administrador del sistema puede cambiarlos en el archivo `.env` y reiniciar el backend. Los cambios aplican a todos los PDFs procesados a partir de ese momento.

**¿Cómo exporto la lista de estudiantes en riesgo?**  
Desde cualquier tabla en el dashboard, hacer clic en el ícono de descarga (↓) que aparece en la esquina superior derecha del DataFrame de Streamlit. Descarga como CSV.

**¿Dónde veo los puntajes de un estudiante específico?**  
En la Página 2 (Dashboard) o Página 5 (Nivelación) → Pestaña "Por Área" → buscar por nombre o documento → clic en "Ver detalle completo".

---

## Glosario

| Término | Significado |
|---|---|
| SNP | Número de registro ICFES (ej. `AC202536138812`) |
| Cohorte | Semestre de admisión (ej. `2024-2`) |
| MCER | Marco Común Europeo de Referencia para idiomas (niveles A-, A1, A2, B1, B+) |
| PENDING_REVIEW | PDF procesado parcialmente, requiere corrección manual |
| REJECTED | PDF de Formato A (no procesable automáticamente) |
| DUPLICATE | PDF idéntico a uno ya procesado (por contenido, no por nombre) |
| Puntaje global | Promedio ponderado de las 5 áreas: (LC×3 + Mat×3 + Soc×3 + Cien×3 + Ing×1) / 13 × 5 |
