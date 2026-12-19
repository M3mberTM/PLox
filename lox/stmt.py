from abc import ABC, abstractmethod
from typing import Protocol, TypeVar, override

from .expression import Expression

R_co = TypeVar("R_co", covariant=True)

class StmtVisitor(Protocol[R_co]):
    def visit_expr_stmt(self, stmt: "Expr") -> R_co: ...

    def visit_print_stmt(self, stmt: "Print") -> R_co: ...

class Stmt(ABC):
    @abstractmethod
    def accept(self, visitor: StmtVisitor[R_co]) -> R_co:
        raise NotImplementedError()

class Expr(Stmt):
    def __init__(self, expression: Expression):
        self.expression = expression

    @override
    def accept(self, visitor: StmtVisitor[R_co]):
        return visitor.visit_expr_stmt(self)

class Print(Stmt):
    def __init__(self, expression: Expression):
        self.expression = expression

    @override
    def accept(self, visitor: StmtVisitor[R_co]):
        return visitor.visit_print_stmt(self)
