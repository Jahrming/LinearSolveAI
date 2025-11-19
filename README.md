# Linear Solver (Gemini + Express)

Aplicacion web que toma un problema de programacion lineal en texto libre, usa Gemini para estructurarlo (objetivo, restricciones, coordenadas) y muestra:
- Respuesta estructurada (texto crudo y campos parseados).
- Grafico de las rectas (si hay coordenadas).
- Resumen en lenguaje natural (metodo y solucion sugerida).

Pensado para personas no tecnicas: basta con escribir el problema y presionar **Resolver**.

## Que hay en el proyecto
- `server.js` (Node + Express): expone `/solve` y `/solve-linear`, carga la clave de Gemini, llama al modelo dos veces (estructura y respuesta natural) y sirve la carpeta `public/`.
- `public/index.html` + `style.css`: interfaz web minimalista con formulario, resumen, texto crudo, grafico (Chart.js) y respuesta en lenguaje natural.
- `.env`: variables de entorno `GEMINI_API_KEY` (obligatoria) y `PORT` (opcional).
- (Opcional) `public/app.py` y `public/solver.py`: flujo alternativo en Python no usado por el servidor Node.

## Requisitos
- Node.js 18 o superior.
- Clave de API de Gemini: asignala a `GEMINI_API_KEY`.
- Acceso a internet (el servidor llama a Gemini).

## Instalacion (paso a paso)
1) Instala dependencias:
```bash
npm install
```
2) Edita `.env` (en la raiz del proyecto) y coloca tu clave:
```
GEMINI_API_KEY=tu_clave
PORT=8080  # opcional; 8080 por defecto
```
3) Arranca el servidor:
```bash
npm start
```
Deberias ver en consola:
```
[config] GEMINI_API_KEY detectada (longitud: N caracteres)
Servidor corriendo en http://localhost:8080
```
4) Abre `http://localhost:8080` en el navegador.

## Como usar la interfaz web
1) Escribe o pega el problema en el cuadro de texto (hay botones de ejemplo).
2) Presiona **Resolver**.
3) Revisar paneles:
   - **Resumen estructurado**: objetivo, restricciones y conteo de coordenadas.
   - **Respuesta cruda**: texto tal cual lo devuelve Gemini.
   - **Respuesta en lenguaje natural**: explicacion breve con metodo y solucion sugerida.
   - **Grafico**: se muestra solo si vienen coordenadas.
4) Usa **Limpiar** para reiniciar el formulario.

## Uso via API
- Endpoint: `POST /solve` o `POST /solve-linear`
- Body JSON:
```json
{"problem": "Max Z = 3x + 2y sujeto a x + y <= 4, x <= 2, y <= 3, x,y >= 0"}
```
- Respuesta JSON:
```json
{
  "raw": "...texto de Gemini...",
  "structured": {
    "objective": "...",
    "restricciones": ["..."],
    "coordenadas": [[[x,y],[x,y]], ...]
  },
  "nl": "...respuesta concisa en espanol...",
  "model": "gemini-2.5-flash"
}
```
- Prueba rapida (PowerShell):
```bash
curl -X POST http://localhost:8080/solve-linear ^
  -H "Content-Type: application/json" ^
  -d "{\"problem\":\"Max Z = 3x + 2y s.a. x + y <= 4, x <= 2, y <= 3, x,y >= 0\"}"
```

## Estructura de carpetas
- `server.js`: servidor Express.
- `public/`: UI estatica (HTML, CSS, JS) y recursos.
- `.env`: configuracion de claves y puerto.
- `package.json`: scripts `start` y `dev` (nodemon).

## Problemas comunes y soluciones
- **500 Falta configurar GEMINI_API_KEY**: revisa `.env`, guarda y reinicia `npm start`.
- **Console muestra error de red a Gemini**: verifica conexion a internet y que la clave tenga permiso en el proyecto GCP.
- **Grafico no aparece**: el modelo no devolvio coordenadas; revisa `raw` para ver si hay texto aprovechable.
- **CORS/fetch falla**: abre la UI con el mismo puerto que usa el backend (`http://localhost:8080` si no cambiaste `PORT`).

## Casos de prueba sugeridos
1) Maximizacion simple (tres restricciones): confirma que objective/restricciones se llenen y que haya coordenadas.  
2) Minimizacion: verifica que se respete el sentido y se devuelvan restricciones.  
3) Campo vacio: deberia responder 400 con mensaje `"El campo 'problem' es requerido."`.  
4) Texto con ruido: comprueba que el modelo sigue extrayendo coeficientes coherentes.  
5) Puerto alternativo: inicia con `PORT=5000 npm start` y prueba contra `http://localhost:5000`.

## Notas sobre el flujo Python (opcional)
El proyecto incluye `public/app.py` y `public/solver.py` como alternativa con Flask y PuLP; el servidor Node no los usa. Si quieres probarlos, crea un virtualenv, instala Flask, google-generativeai, pulp, matplotlib, numpy y ejecuta `python public/app.py` (usa la misma `GEMINI_API_KEY`).

## Limitaciones
- La calidad de la estructura depende de la salida de Gemini; problemas ambiguos pueden requerir ajustar el enunciado.
- Las coordenadas se grafican solo si el modelo las devuelve en el texto.
- No hay persistencia de datos; cada peticion se procesa en memoria.
