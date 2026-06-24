from pathlib import Path
import ast
import operator
from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="Modern Calculator", version="1.0.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.api_route("/api/calc", methods=["GET", "POST"])
async def calculate(request: Request) -> dict[str, Any]:
    if request.method == "POST":
        data = await request.json()
        expression = data.get("expression") if isinstance(data, dict) else None
    else:
        expression = request.query_params.get("expression")

    if not isinstance(expression, str) or not expression.strip():
        raise HTTPException(status_code=400, detail="Expression is required")

    try:
        result = evaluate_expression(expression)
    except ZeroDivisionError as exc:
        raise HTTPException(status_code=400, detail="Cannot divide by zero") from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"expression": expression.strip(), "result": result}


def evaluate_expression(expression: str) -> float | int:
    try:
        node = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError("Invalid expression") from exc

    def visit(current_node: ast.AST) -> float | int:
        if isinstance(current_node, ast.Expression):
            return visit(current_node.body)
        if isinstance(current_node, ast.Constant) and isinstance(current_node.value, (int, float)):
            return current_node.value
        if isinstance(current_node, ast.UnaryOp) and isinstance(current_node.op, (ast.UAdd, ast.USub)):
            operand = visit(current_node.operand)
            return operand if isinstance(current_node.op, ast.UAdd) else -operand
        if isinstance(current_node, ast.BinOp):
            left = visit(current_node.left)
            right = visit(current_node.right)
            if isinstance(current_node.op, ast.Add):
                return operator.add(left, right)
            if isinstance(current_node.op, ast.Sub):
                return operator.sub(left, right)
            if isinstance(current_node.op, ast.Mult):
                return operator.mul(left, right)
            if isinstance(current_node.op, ast.Div):
                return operator.truediv(left, right)
            raise ValueError("Unsupported operator")
        raise ValueError("Invalid expression")

    return visit(node)


if __name__ == "__main__":
    uvicorn.run("calculator:app", host="0.0.0.0", port=8000, reload=False)
