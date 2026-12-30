from typing import TYPE_CHECKING

from dataclasses import dataclass
from enum import Enum, auto
from lox.errors import Reporter
from lox.expression import *
from lox.interpreter import Interpreter
from lox.stmt import *

if TYPE_CHECKING:
    from interpreter import Interpreter

class FunctionType(Enum):
    NONE = auto()
    FUNCTION = auto()

class ScopeData:

    def __init__(self, declaration: Token) -> None:
        self.is_defined: bool = False
        self.is_read: bool = False
        self.declaration: Token = declaration

class Resolver(ExprVisitor[None], StmtVisitor[None]):

    def __init__(self, interpreter: Interpreter) -> None:
        self.interpreter = interpreter
        self.scopes: list[dict[str, ScopeData]] = []
        self.current_function = FunctionType.NONE
    
    
    def visit_binary_expression(self, expression: Binary):
        self.resolve_expr(expression.left)
        self.resolve_expr(expression.right)

    
    def visit_grouping_expression(self, expression: Grouping):
        self.resolve_expr(expression.expression)

    
    def visit_literal_expression(self, expression: Literal):
        pass

    
    def visit_unary_expression(self, expression: Unary):
        self.resolve_expr(expression.right)

    
    def visit_comma_expression(self, expression: CommaExpr):
        self.resolve_expr(expression.left)
        while True:
            if not isinstance(expression.right, CommaExpr):
                break
            expression = expression.right
            self.resolve_expr(expression.left)

        self.resolve_expr(expression.right)

    
    def visit_conditional_expression(self, expression: Conditional):
        self.resolve_expr(expression.condition)
        self.resolve_expr(expression.left)
        self.resolve_expr(expression.right)

    
    def visit_variable_expression(self, expression: Variable):
        if len(self.scopes) > 0:
            variable = self.scopes[-1].get(expression.name.lexeme)
            if variable is not None and variable.is_defined == False:
                Reporter.token_error(expression.name, "Can't read local variable in its own initializer")
        
        index = self.resolve_local(expression, expression.name)
        if index is None:
            return

        foundVar = self.scopes[index].get(expression.name.lexeme)
        if foundVar is not None:
            foundVar.is_read = True

    
    def visit_assignment_expression(self, expression: Assignment):
        self.resolve_expr(expression.value)
        self.resolve_local(expression, expression.name)

    
    def visit_logical_expression(self, expression: Logical):
        self.resolve_expr(expression.left)
        self.resolve_expr(expression.right)

    
    def visit_call_expression(self, expression: Call):
        self.resolve_expr(expression.callee)
        
        for argument in expression.arguments:
            self.resolve_expr(argument)

    
    def visit_expr_stmt(self, stmt: Expr):
        self.resolve_expr(stmt.expression)

    def visit_if_stmt(self, stmt: If):
        self.resolve_expr(stmt.condition)
        self.resolve_stmt(stmt.thenBranch)
        if stmt.elseBranch is not None:
            self.resolve_stmt(stmt.elseBranch)
    
    def visit_print_stmt(self, stmt: Print):
        self.resolve_expr(stmt.expression)
    
    def visit_var_stmt(self, stmt: Var):
        self.declare(stmt.name)

        if stmt.initializer is not None:
            self.resolve_expr(stmt.initializer)

        self.define(stmt.name)

    
    def visit_block_stmt(self, stmt: Block):
        self.begin_scope()
        self.resolve(stmt.statements)
        self.end_scope()
    
    
    def visit_while_stmt(self, stmt: While):
        self.resolve_expr(stmt.condition)
        self.resolve_stmt(stmt.body)

    
    def visit_break_stmt(self, stmt: Break):
        pass

    
    def visit_function_stmt(self, stmt: Function):
        self.declare(stmt.name)
        self.define(stmt.name)

        self.resolve_function(stmt, FunctionType.FUNCTION)
    
    def visit_return_stmt(self, stmt: Return):
        if self.current_function == FunctionType.NONE:
            Reporter.token_error(stmt.keyword, "Can't return from top level code")
        if stmt.value is not None:
            self.resolve_expr(stmt.value)
    
    def visit_class_stmt(self, stmt: Class):
        self.declare(stmt.name)
        self.define(stmt.name)

    def begin_scope(self):
        self.scopes.append({})

    def end_scope(self):
        scope = self.scopes.pop()
        for var in scope:
            variable = scope[var]
            if variable.is_read == False:
                Reporter.error(variable.declaration.line, variable.declaration.col, "Variable is not being read")

    def resolve(self, statements: list[Stmt]):
        for statement in statements:
            self.resolve_stmt(statement)

    def resolve_expr(self, expr: Expression):
        expr.accept(self)

    def resolve_stmt(self, statement: Stmt):
        statement.accept(self)

    def declare(self, name: Token):
        """
            Function responsible for declaring of identifiers. Example being "var hello" in
            "var hello = 15;"
        """
        if len(self.scopes) < 1:
            return

        scope = self.scopes[-1]

        if name.lexeme in scope:
            Reporter.token_error(name, "Variable with this name is already in this scope")
        scope[name.lexeme] = ScopeData(name)


    def define(self, name: Token):
        """
            Function responsible for definitions. Giving values to the identifiers, such as
            "= 15" in "var hello = 15;"
        """
        if len(self.scopes) < 1:
            return

        self.scopes[-1][name.lexeme].is_defined = True

    def resolve_local(self, expr: Expression, name: Token):
        for i in range(len(self.scopes)-1, -1, -1):
            if self.scopes[i].get(name.lexeme) is not None:
                self.interpreter.resolve(expr, len(self.scopes)-1-i)
                return i

    def resolve_function(self, function: Function, type: FunctionType):
        enclosing_function = self.current_function
        self.current_function = type

        self.begin_scope()
        for param in function.params:
            self.declare(param)
            self.define(param)

        self.resolve(function.body)
        self.end_scope()

        self.current_function = enclosing_function
