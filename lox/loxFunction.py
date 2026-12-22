from typing import override, Callable

from lox.environment import Environment
from lox.loxCallable import LoxCallable
from lox.stmt import Function


class LoxFunction(LoxCallable):

    def __init__(self, declaration: Function) -> None:
        self.declaration = declaration

    @override
    def call(self, interpreter, arguments: list[object]) -> object:
        environment = Environment(interpreter.globals)

        # pretty much create an environment where we take the parameter names from the original
        # function and put their values as the current arguments. Nothing too complex

        for i in range(len(self.declaration.params)):
            environment.define(self.declaration.params[i].lexeme, arguments[i])

        interpreter.execute_block(self.declaration.body, environment)
        return None

    @override
    def arity(self) -> int:
        return len(self.declaration.params)

    def __str__(self) -> str:
        return f"<fn {self.declaration.name.lexeme}>"

class NativeFunction(LoxCallable):

    def __init__(self, function: Callable, arity: int) -> None:
        self.function = function
        self._arity = arity

    @override
    def call(self, interpreter, arguments: list[object]) -> object:
        return self.function(*arguments)

    @override
    def arity(self) -> int:
        return self._arity

    def __str__(self) -> str:
        return "<native fn>"
