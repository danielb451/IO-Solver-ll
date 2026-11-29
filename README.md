# IO Solver II
Laboratorio académico local de Investigación de Operaciones II. No utiliza base de datos, cuentas, servicios externos ni almacenamiento automático. Los datos existen en memoria durante la resolución. El botón Exportar JSON descarga el ejercicio completo para importarlo nuevamente; Imprimir / PDF utiliza el diálogo del navegador.

## Windows (PowerShell)
Requiere Python 3.10–3.13, instalado y disponible mediante `py`.
Extrae el ZIP y abre PowerShell dentro de IO-Solver-II.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py
```

Abre http://127.0.0.1:8000 . Para detener el servidor, Ctrl+C.
También puedes ejecutar iniciar.bat (instala las dependencias si no están disponibles).
La instalación inicial de dependencias requiere internet; después el programa funciona sin conexión. No requiere Node.js.

## Linux / macOS
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python server.py
```

## Modelos
- Tema 1: guía interactiva de selección y metodología.
- Tema 2: metas prioritarias lexicográficas y ponderadas (variables continuas no negativas).
- Tema 3: Dijkstra, Prim (recorrido y comunicación), flujo máximo y trasbordo capacitado dirigido.
- Tema 4: asignación discreta de recursos, redes acíclicas por etapas y mochila binaria.
- Tema 5: punto de equilibrio, riesgo, cinco criterios de incertidumbre, árbol de decisión y actualización bayesiana.
- Tema 6: proyección, equilibrio, clasificación, primera llegada, estimación por frecuencias y simulación Monte Carlo.
- Tema 7: cuatro modelos Poisson de fuente infinita, probabilidades, costos y búsqueda de servidores óptimos en un rango.

Las tablas se editan directamente. Agrega filas y columnas según el formato indicado; al agregar una variable en metas, asegúrate de mantener los operadores y objetivos en las últimas columnas. Los vectores se introducen separados por comas usando punto decimal. Los árboles de decisión usan un editor JSON estructurado. Los modelos de flujo usan arcos dirigidos; los árboles mínimos usan arcos no dirigidos. En teoría de colas N incluye clientes atendidos y en espera.

Cada modelo contiene un ejemplo inicial editable. El ejemplo de optimización de colas reproduce los datos del Excel del curso: 4 servidores, costo 643.0564784053. Los demás ejemplos son ilustrativos; no se han cotejado individualmente todos los ejercicios de los PDF. El motor de optimización usa SciPy HiGHS, no expone cada pivote interno de simplex; muestra formulación, solución y tablas. Las fórmulas de colas usan sumas normalizadas para estabilidad numérica y la probabilidad de espera equivalente al modelo del material. Si el documento contiene ambigüedades, se privilegia la consistencia matemática. Los análisis de sensibilidad se realizan modificando los datos y resolviendo escenarios sucesivos; no hay módulo automático de sensibilidad.

## Pruebas
```bash
python -m unittest -v
```
## Estructura
- server.py: servidor HTTP exclusivamente local y API JSON.
- solver.py: funciones matemáticas.
- static/: HTML, CSS y JavaScript sin CDN ni dependencias de frontend.
- test_solver.py: pruebas de los seis motores matemáticos.
