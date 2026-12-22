from typing import TYPE_CHECKING
from abc import abstractmethod

if TYPE_CHECKING:
    from interpreter import Interpreter


class LoxCallable:

    @abstractmethod
    def call(self, interpreter: "Interpreter", arguments: list[object]) -> object: ...

    @abstractmethod
    def arity(self) -> int: ...

