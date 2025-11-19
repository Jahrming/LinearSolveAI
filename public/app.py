import os
import json
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
import google.generativeai as genai

# Carga las variables de entorno desde el archivo .env
load_dotenv()

# Inicializa la aplicación Flask y habilita CORS
app = Flask(__name__)
CORS(app) 

# Obtén la clave API de forma segura
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

# La inicialización de la app debe estar antes de las rutas
@app.route('/')
def serve_html():
    return send_from_directory('.', 'index.html')

# El resto del código sigue igual
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY no se encontró en las variables de entorno.")

# Configura la API de Gemini
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-1.5-pro-latest')

# Endpoint de la API
@app.route('/solve', methods=['POST'])
def solve_problem_endpoint():
    try:
        data = request.get_json()
        problem_statement = data.get('problem')

        if not problem_statement:
            return jsonify({"error": "No se proporcionó un problema."}), 400

        prompt = f"""
        Dado el siguiente problema de programación lineal, extrae la función objetivo, el sentido de optimización ('max' o 'min'), las restricciones y las variables. Formatea la respuesta como un objeto JSON con las claves `objective_function`, `sense`, `constraints` (una lista de strings) y `variables` (una lista de strings). Asegúrate de que las inecuaciones usen los símbolos <= o >=. El problema es: {problem_statement}
        """

        response = model.generate_content(prompt)
        
        gemini_output_json = json.loads(response.text)
        
        from public.solver import solve_problem
        solver_solution = solve_problem(gemini_output_json)
        
        return jsonify({
            "solver_data": gemini_output_json,
            "solution": solver_solution
        })

    except Exception as e:
        print(f"Error en el servidor: {e}")
        return jsonify({"error": f"Ocurrió un error al procesar la solicitud: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(port=5000, debug=True)