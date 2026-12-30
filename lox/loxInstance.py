from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from lox.loxClass import LoxClass

class LoxInstance:

    def __init__(self, klass: "LoxClass") -> None:
        self.klass = klass

    def __str__(self) -> str:
        return self.klass.name + " instance"
