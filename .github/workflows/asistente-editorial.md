---
on: daily

engine: gemini

permissions:
  contents: read
  issues: read
  pull-requests: read

network: defaults

tools:
  github:
    toolsets: [default]

safe-outputs:
  create-issue:
---

# Resumen y Triage Editorial — Eficiencia & Norma

Revisa la actividad reciente del repositorio, especialmente los envíos nuevos en Issues (etiquetados con `pendiente-revision`) y los cambios en el diario.

Para cada envío pendiente de revisión:
1. Verifica que tenga definidas la Sección del Diario, la Materia (Consumo, Financiero y Bancario, Libre Competencia, Ambiental o Energía), el Título, la Bajada y el Autor.
2. Evalúa en lenguaje claro si la bajada es suficientemente concisa para portada y si el texto tiene una estructura ordenada (introducción, desarrollo y cierre).
3. Sugiere posibles inconsistencias de forma o puntos que el Comité Editorial debería revisar antes de asignar la etiqueta `aprobado`.

Genera un Issue resumen diario para el Comité Editorial con el listado de envíos pendientes, su estado de completitud y las recomendaciones de edición, manteniendo un tono académico acorde al Departamento de Derecho Económico.
