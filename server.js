import express from "express";
import cors from "cors";
import dotenv from "dotenv";
import path from "path";
import { fileURLToPath } from "url";
import { GoogleGenerativeAI } from "@google/generative-ai";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Cargar .env explícitamente desde la raíz del backend
const envPath = path.join(__dirname, ".env");
dotenv.config({ path: envPath });
console.log(`[config] Cargando .env desde: ${envPath}`);

const GEMINI_API_KEY = process.env.GEMINI_API_KEY?.trim();
if (!GEMINI_API_KEY) {
  console.warn(
    "[config] Falta GEMINI_API_KEY en .env. Configurala antes de usar /solve o /solve-linear."
  );
} else {
  console.log(`[config] GEMINI_API_KEY detectada (longitud: ${GEMINI_API_KEY.length} caracteres)`);
}

const app = express();
const PORT = process.env.PORT || 8080;
const MODEL_NAME = "gemini-2.5-flash";

app.use(cors());
app.use(express.json());
app.use(express.static(path.join(__dirname, "public")));

function parseGeminiOutput(text) {
  const objectiveMatch = text.match(/Funcion objetivo:\s*(.*)/i);
  const restriccionesMatch = text.match(/Restricciones:\s*([\s\S]*?)Coordenadas/i);
  const coordsMatch = text.match(/Coordenadas[\s\S]*/i);

  const objective = objectiveMatch ? objectiveMatch[1].trim() : null;
  const restricciones = restriccionesMatch
    ? restriccionesMatch[1]
        .split("\n")
        .map(r => r.replace(/^\d+\)\s*/, "").trim())
        .filter(r => r.length > 0)
    : [];
  const coordenadas = coordsMatch
    ? coordsMatch[0]
        .split("\n")
        .slice(1)
        .map(c => c.replace(/^- Recta \d+:\s*/, "").trim())
        .filter(c => c.length > 0)
        .map(pair => {
          const matches = [...pair.matchAll(/\((\d+),\s*(\d+)\)/g)];
          return matches.map(m => [parseFloat(m[1]), parseFloat(m[2])]);
        })
    : [];

  return {
    objective,
    restricciones,
    coordenadas
  };
}

async function handleSolve(req, res) {
  try {
    if (!GEMINI_API_KEY) {
      return res
        .status(500)
        .json({ error: "Falta configurar GEMINI_API_KEY en .env" });
    }

    const { problem } = req.body;
    if (!problem) {
      return res.status(400).json({ error: "El campo 'problem' es requerido." });
    }

    const genAI = new GoogleGenerativeAI(GEMINI_API_KEY);
    const model = genAI.getGenerativeModel({ model: MODEL_NAME });

    const rawResult = await model.generateContent(
      `Resuelve este problema de programacion lineal identificando el metodo de resolucion (simplex o grafico) y devuelveme SOLO:
      - Funcion objetivo
      - Restricciones
      - Coordenadas de las rectas
      - No anadir comentarios o aclaraciones
      Problema:
      ${problem}`
    );

    const rawText = rawResult.response.text();
    const parsed = parseGeminiOutput(rawText);

    // Segunda pasada: respuesta concisa en lenguaje natural con la recomendacion final
    const nlResult = await model.generateContent(
      `Problema de programacion lineal:
      ${problem}

      Respuesta estructurada previa:
      Funcion objetivo: ${parsed.objective || "no detectada"}
      Restricciones: ${parsed.restricciones?.join(" | ") || "no detectadas"}

      Dame UNA respuesta concisa en espanol que indique el metodo usado, la solucion (valores de variables y valor optimo) si es posible, y cualquier condicion importante. Usa tono profesional y directo. No devuelvas JSON ni listas; maximo 4 lineas.`
    );

    const nlAnswer = nlResult.response.text();

    res.json({
      raw: rawText,
      structured: parsed,
      nl: nlAnswer,
      model: MODEL_NAME
    });
  } catch (error) {
    console.error("[API ERROR]", error);
    res.status(500).json({ error: error.message });
  }
}

app.post("/solve", handleSolve);
app.post("/solve-linear", handleSolve);

app.get("/", (req, res) => {
  res.send("Servidor funcionando correctamente.");
});

app.listen(PORT, () => {
  console.log(`Servidor corriendo en http://localhost:${PORT}`);
  console.log(`Usando modelo: ${MODEL_NAME}`);
});
