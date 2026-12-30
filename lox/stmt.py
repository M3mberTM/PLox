from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Protocol, TypeVar, override

from .expression import Expression
from .token import Token

R_co = TypeVar("R_co", covariant=True)

class StmtVisitor(Protocol[R_co]):
    @abstractmethod
    def visit_expr_stmt(self, stmt: Expr) -> R_co: ...

    @abstractmethod
    def visit_print_stmt(self, stmt: Print) -> R_co: ...

    @abstractmethod
    def visit_var_stmt(self, stmt: Var) -> R_co: ...

    @abstractmethod
    def visit_block_stmt(self, stmt: Block) -> R_co: ...

    @abstractmethod
    def visit_if_stmt(self, stmt: If) -> R_co: ...

    @abstractmethod
    def visit_while_stmt(self, stmt: While) -> R_co: ...

    @abstractmethod
    def visit_break_stmt(self, stmt: Break) -> R_co: ...

    @abstractmethod
    def visit_function_stmt(self, stmt: Function) -> R_co: ...

    @abstractmethod
    def visit_return_stmt(self, stmt: Return) -> R_co: ...

    @abstractmethod
    def visit_class_stmt(self, stmt: Class) -> R_co: ...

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

class Var(Stmt):
    def __init__(self, name: Token, initializer: Expression | None):
        self.name = name
        self.initializer = initializer

    @override
    def accept(self, visitor: StmtVisitor[R_co]):
        return visitor.visit_var_stmt(self)


class Block(Stmt):
    def __init__(self, statements: list[Stmt]):
        self.statements = statements

    @override
    def accept(self, visitor: StmtVisitor[R_co]):
        return visitor.visit_block_stmt(self)


class If(Stmt):
    def __init__(self, condition: Expression, thenBranch: Stmt, elseBranch: Stmt|None):
        self.condition = condition
        self.thenBranch = thenBranch
        self.elseBranch = elseBranch

    @override
    def accept(self, visitor: StmtVisitor[R_co]):
        return visitor.visit_if_stmt(self)


class While(Stmt):
    def __init__(self, condition: Expression, body: Stmt):
        self.condition = condition
        self.body = body

    @override
    def accept(self, visitor: StmtVisitor[R_co]):
        return visitor.visit_while_stmt(self)


class Break(Stmt):

    def __init__(self, myself: Token):
        self.myself = myself

    @override
    def accept(self, visitor: StmtVisitor[R_co]):
        return visitor.visit_break_stmt(self)

class Function(Stmt):

    def __init__(self, name: Token, params: list[Token], body: list[Stmt]):
        self.name = name
        self.params = params
        self.body = body

    @override
    def accept(self, visitor: StmtVisitor[R_co]):
        return visitor.visit_function_stmt(self)


class Return(Stmt):

    def __init__(self, keyword: Token, value: Expression | None):
        self.keyword = keyword
        self.value = value

    @override
    def accept(self, visitor: StmtVisitor[R_co]):
        return visitor.visit_return_stmt(self)

class Class(Stmt):

    def __init__(self, name: Token, methods: list[Function]) -> None:
        self.name = name
        self.methods = methods

    @override
    def accept(self, visitor: StmtVisitor[R_co]):
        return visitor.visit_class_stmt(self)

