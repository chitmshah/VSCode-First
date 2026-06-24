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


class CalculatorEngine:
    def calculate(self, expression: str) -> float | int:
        if not isinstance(expression, str) or not expression.strip():
            raise ValueError("Expression is required")

        try:
            node = ast.parse(expression, mode="eval")
        except SyntaxError as exc:
            raise ValueError("Invalid expression") from exc

        return self._evaluate_node(node)

    def _evaluate_node(self, current_node: ast.AST) -> float | int:
        if isinstance(current_node, ast.Expression):
            return self._evaluate_node(current_node.body)

        if isinstance(current_node, ast.Constant) and isinstance(current_node.value, (int, float)):
            return current_node.value

        if isinstance(current_node, ast.UnaryOp) and isinstance(current_node.op, (ast.UAdd, ast.USub)):
            operand = self._evaluate_node(current_node.operand)
            return operand if isinstance(current_node.op, ast.UAdd) else -operand

        if isinstance(current_node, ast.BinOp):
            left = self._evaluate_node(current_node.left)
            right = self._evaluate_node(current_node.right)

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


class CalculatorApp:
    def __init__(self) -> None:
        self.engine = CalculatorEngine()
        self.app = FastAPI(title="Modern Calculator", version="1.0.0")
        self._configure_routes()
        self.app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    def _configure_routes(self) -> None:
        @self.app.get("/")
        async def index() -> FileResponse:
            return FileResponse(STATIC_DIR / "index.html")

        @self.app.api_route("/api/calc", methods=["GET", "POST"])
        async def calculate(request: Request) -> dict[str, Any]:
            if request.method == "POST":
                data = await request.json()
                expression = data.get("expression") if isinstance(data, dict) else None
            else:
                expression = request.query_params.get("expression")

            try:
                result = self.engine.calculate(expression)
            except ZeroDivisionError as exc:
                raise HTTPException(status_code=400, detail="Cannot divide by zero") from exc
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc

            return {"expression": expression.strip(), "result": result}

    def run(self) -> None:
        uvicorn.run(self.app, host="0.0.0.0", port=8000, reload=False)


calculator_app = CalculatorApp()
app = calculator_app.app


if __name__ == "__main__":
    calculator_app.run()
