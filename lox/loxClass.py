from typing import override
from lox.loxCallable import LoxCallable
from typing import TYPE_CHECKING
from lox.loxInstance import LoxInstance

if TYPE_CHECKING:
    from interpreter import Interpreter


class LoxClass(LoxCallable):

    def __init__(self, name: str):
        self.name = name

    def __str__(self) -> str:
        return self.name
    
    @override
    def call(self, interpreter: "Interpreter", arguments: list[object]) -> object:
        instance = LoxInstance(self)
        return instance


    @override
    def arity(self) -> int:
        return 0
