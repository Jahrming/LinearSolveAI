import pulp
import re
import matplotlib.pyplot as plt
import numpy as np

def parse_expression_and_add(prob, expression_str, variables_dict):
    expr_regex = re.compile(r'([\+\-]?\s*\d*\.?\d*)\s*\*?\s*([a-zA-Z_]+)')
    match = re.search(r'([\<\=\>])', expression_str)
    if not match:
        raise ValueError(f"Invalid constraint format: {expression_str}")

    op_symbol = match.group(1)
    operator = None
    if op_symbol == '<': operator = pulp.LpConstraintLE
    elif op_symbol == '>': operator = pulp.LpConstraintGE
    elif op_symbol == '=': operator = pulp.LpConstraintEQ

    lhs_str, rhs_str = expression_str.split(op_symbol)
    lhs_expr = pulp.LpExpression()
    for term in expr_regex.finditer(lhs_str):
        coeff_str = term.group(1).strip()
        var_name = term.group(2).strip()
        coeff = float(coeff_str) if coeff_str else 1.0
        if coeff_str == "-": coeff = -1.0
        lhs_expr += coeff * variables_dict[var_name]

    rhs_val = float(rhs_str.strip())
    prob += operator(lhs_expr, rhs_val)

def solve_and_plot(problem_data):
    variables = {v: pulp.LpVariable(v, lowBound=0) for v in problem_data["variables"]}
    prob = pulp.LpProblem("PL_Problem",
                          pulp.LpMaximize if problem_data["sense"] == "max" else pulp.LpMinimize)

    # Construir la función objetivo
    objective_expr = pulp.LpExpression()
    objective_str = problem_data["objective_function"]
    objective_parts = re.split(r'([\+\-])', objective_str.replace(' ', ''))
    current_sign = 1
    for part in objective_parts:
        if part == '+': current_sign = 1
        elif part == '-': current_sign = -1
        elif part:
            if '*' in part:
                coeff_str, var_name = part.split('*')
                coeff = float(coeff_str)
                objective_expr += current_sign * coeff * variables[var_name]
            else:
                objective_expr += current_sign * variables[part]
    prob += objective_expr

    # Agregar restricciones
    for c in problem_data["constraints"]:
        parse_expression_and_add(prob, c, variables)

    # Resolver
    prob.solve(pulp.PULP_CBC_CMD(msg=False))
    if pulp.LpStatus[prob.status] != "Optimal":
        return {"status": "failed", "message": "No se encontró una solución óptima."}

    solution = {v: variables[v].value() for v in variables}
    solution["objective_value"] = pulp.value(prob.objective)

    # === GRAFICAR solo si hay 2 variables ===
    if len(variables) == 2:
        x_var, y_var = list(variables.keys())
        x = np.linspace(0, max(solution[x_var]*2, 10), 400)

        plt.figure(figsize=(7,6))

        # Dibujar restricciones usando coordenadas si existen
        if "coordenadas" in problem_data:
            for line in problem_data["coordenadas"]:
                pts = np.array(line)
                plt.plot(pts[:,0], pts[:,1], label="Restricción")
        else:
            # Si no hay coordenadas, dibujar aproximación de restricciones
            for c in problem_data["constraints"]:
                if "<=" in c:
                    lhs, rhs = c.split("<=")
                    rhs = float(rhs.strip())
                    coeffs = re.findall(r"([\-]?\d*\.?\d*)\*?([a-zA-Z_]+)", lhs)
                    a, b = 0, 0
                    for coeff, var in coeffs:
                        coeff = float(coeff) if coeff not in ["", "+", "-"] else (1 if coeff != "-" else -1)
                        if var == x_var: a = coeff
                        if var == y_var: b = coeff
                    if b != 0:
                        y_line = (rhs - a*x)/b
                        plt.plot(x, y_line, label=c)
                        plt.fill_between(x, y_line, 0, alpha=0.1)

        # Dibujar solución óptima
        plt.plot(solution[x_var], solution[y_var], "ro", label="Óptimo")
        plt.text(solution[x_var]+0.5, solution[y_var]+0.5,
                 f"({solution[x_var]:.2f},{solution[y_var]:.2f})")

        plt.xlabel(x_var)
        plt.ylabel(y_var)
        plt.legend()
        plt.title("Región factible y solución óptima")
        plt.grid(True)
        plt.show()

    return {"status": "success", "solution": solution}
