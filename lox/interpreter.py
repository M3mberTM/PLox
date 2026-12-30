from typing import cast, override
import ast

from lox.loxClass import LoxClass
from lox.loxFunction import LoxFunction, NativeFunction
from lox.natives import clock
from .loxCallable import LoxCallable

from lox.environment import Environment
from lox.expression import (
    Binary,
    CommaExpr,
    Conditional,
    Expression,
    Grouping,
    Literal,
    Unary,
    Variable
)

from .errors import BreakError, Reporter, ReturnError, RuntimedError
from .expression import Assignment, Call, ExprVisitor, Logical
from .token import Token, TokenType
from .stmt import Block, Break, Class, Function, If, Return, Stmt, StmtVisitor, Expr, Print, Var, While

"""
    Actual logic of the code. This evaluates the expressions and statements
"""

UNINITIALIZED = object()

class Interpreter(ExprVisitor[object], StmtVisitor[None]):

    def __init__(self) -> None:
        super().__init__()
        self.globals = Environment()
        self.environment = self.globals
        self.locals: dict[Expression, int] = {}
        
        self.globals.define("clock", NativeFunction(clock, 0))

    @override
    def visit_return_stmt(self, expression: Return) -> object:
        value = None
        if expression.value is not None:
            value = self.evaluate(expression.value)
        
        raise ReturnError(value)

    @override
    def visit_call_expression(self, expression: Call) -> object:
        callee = self.evaluate(expression.callee)
        
        arguments: list[object] = []
        for argument in expression.arguments:
            arguments.append(self.evaluate(argument))

        if not isinstance(callee, LoxCallable):
            raise RuntimedError(expression.paren, "Can only call functions or classes")

        function: LoxCallable = callee
        
        if len(arguments) != function.arity():
            raise RuntimedError(expression.paren, f"Expected {function.arity()} arguments but got {len(arguments)}.")

        return function.call(self, arguments)

    @override
    def visit_function_stmt(self, stmt: Function) -> object:
        function: LoxFunction = LoxFunction(stmt, self.environment)
        self.environment.define(stmt.name.lexeme, function)

    @override
    def visit_assignment_expression(self, expression: Assignment) -> object:
        value = self.evaluate(expression.value)

        distance = self.locals.get(expression)
        if distance is not None:
            self.environment.assign_at(distance, expression.name, value)
        else:
            self.globals.assign(expression.name, value)

        return value

    @override
    def visit_logical_expression(self, expression: Logical) -> object:
        left = self.evaluate(expression.left)

        if expression.operator.type == TokenType.OR:
            if self.is_truthy(left): return left
        else: # and
            if not self.is_truthy(left): return left

        return self.evaluate(expression.right)

    @override
    def visit_break_stmt(self, stmt: Break):
        raise BreakError(stmt.myself)

    @override
    def visit_while_stmt(self, stmt: While):
        while self.is_truthy(self.evaluate(stmt.condition)):
            try:
                self.execute(stmt.body)
            except BreakError:
                break

    @override
    def visit_if_stmt(self, stmt: If):
        if self.is_truthy(self.evaluate(stmt.condition)):
            self.execute(stmt.thenBranch)
        elif stmt.elseBranch is not None:
            self.execute(stmt.elseBranch)

    @override
    def visit_block_stmt(self, stmt: Block):
        self.execute_block(stmt.statements, Environment(self.environment))
    
    @override
    def visit_variable_expression(self, expression: Variable) -> object:
        return self.lookup_variable(expression.name, expression)
        var_value = self.environment.get(expression.name)
        if var_value is UNINITIALIZED:
            raise RuntimedError(expression.name, "Trying to use uninitialized variable. Set value explicitly")
        return var_value

    @override
    def visit_var_stmt(self, stmt: Var):
        value = UNINITIALIZED
        if stmt.initializer is not None:
            value = self.evaluate(stmt.initializer)
        
        self.environment.define(stmt.name.lexeme, value)

    @override
    def visit_literal_expression(self, expression: Literal) -> object:
        return expression.value # returns the value we stuffed here in the parser still

    @override
    def visit_grouping_expression(self, expression: Grouping) -> object:
        # just evaluate the expression inside the parenthesis. Simple!
        return self.evaluate(expression.expression)

    @override
    def visit_unary_expression(self, expression: Unary) -> object:
        right = self.evaluate(expression.right) # evaluate the internal expression
        
        # based on the operator, figure out what to do
        match expression.operator.type:
            case TokenType.MINUS:
                self.check_number_operand(expression.operator, expression.right)
                return -float(cast(float, right))
            case TokenType.BANG:
                return not self.is_truthy(right)

    @override
    def visit_binary_expression(self, expression: Binary) -> object:
        left = self.evaluate(expression.left)
        right = self.evaluate(expression.right)

        match expression.operator.type:

            case TokenType.MINUS:
                self.check_number_operands(expression.operator, left, right)
                return float(cast(float, left)) - float(cast(float, right))

            case TokenType.SLASH:
                self.check_number_operands(expression.operator, left, right)
                if float(cast(float, right)) == 0:
                    raise RuntimedError(expression.operator,
                    "Zero Division error: cannot divide by zero")
                return float(cast(float, left)) / float(cast(float, right))

            case TokenType.STAR:
                self.check_number_operands(expression.operator, left, right)
                return float(cast(float, left)) * float(cast(float, right))

            case TokenType.PLUS:
                if isinstance(left, float) and isinstance(right, float):
                    return left + right
                if isinstance(left, str) and isinstance(right, str):
                    return left + right

                if isinstance(left, str) or isinstance(right, str):
                    return self.stringify(left) + self.stringify(right)

                raise RuntimedError(expression.operator,
                "Operands must be two numbers or two strings")

            case TokenType.GREATER:
                self.check_number_operands(expression.operator, left, right)
                return float(cast(float, left)) > float(cast(float, right))

            case TokenType.GREATER_EQUAL:
                self.check_number_operands(expression.operator, left, right)
                return float(cast(float, left)) >= float(cast(float, right))

            case TokenType.LESS:
                self.check_number_operands(expression.operator, left, right)
                return float(cast(float, left)) < float(cast(float, right))

            case TokenType.LESS_EQUAL:
                self.check_number_operands(expression.operator, left, right)
                return float(cast(float, left)) <= float(cast(float, right))

            case TokenType.EQUAL_EQUAL:
                return self.is_equal(left, right)

            case TokenType.BANG_EQUAL:
                return not self.is_equal(left, right)
        return None

    @override
    def visit_comma_expression(self, expression: CommaExpr) -> object:
        self.evaluate(expression.left)
        return self.evaluate(expression.right)

    @override
    def visit_conditional_expression(self, expression: Conditional) -> object:
        is_condition_true = self.is_truthy(self.evaluate(expression.condition))

        if is_condition_true:
            return self.evaluate(expression.left)
        else:
            return self.evaluate(expression.right)

    def is_equal(self, left: object, right: object) -> bool:
        return left == right

    def evaluate(self, expression: Expression) -> object:
        return expression.accept(self)

    @override
    def visit_expr_stmt(self, stmt: Expr) -> None:
        self.evaluate(stmt.expression)
        return None

    @override
    def visit_class_stmt(self, stmt: Class) -> None:
        self.environment.define(stmt.name.lexeme, None)
        klass: LoxClass = LoxClass(stmt.name.lexeme)
        self.environment.assign(stmt.name, klass)

    @override
    def visit_print_stmt(self, stmt: Print) -> None:
        value = self.evaluate(stmt.expression)
        print(self.stringify(value))
        return None

    def is_truthy(self, obj: object) -> bool:
        if obj is None:
            return False
        if isinstance(obj, bool):
            return obj
        return True

    def check_number_operand(self, operator: Token, operand: object):
        if not isinstance(operand, float):
            raise RuntimedError(operator, "Operand must be a number")

    def check_number_operands(self, operator: Token, left: object, right: object):
        if isinstance(left, float) and isinstance(right, float):
            return
        raise RuntimedError(operator, "Operands must be a numbers")

    def interpret(self, statements: list[Stmt]):
        try:
            for statement in statements:
                self.execute(statement)
        except RuntimedError as err:
            Reporter.runtime_error(err)

    def execute(self, statement: Stmt):
        statement.accept(self)

    def execute_block(self, statements: list[Stmt], environment: Environment):
        previousEnv = self.environment
        try:
            self.environment = environment
            for statement in statements:
                self.execute(statement)
        finally:
            self.environment = previousEnv

    def stringify(self, value: object) -> str:
        if value is None:
            return "nil"

        if isinstance(value, float):
            text =  str(value)
            if text.endswith(".0"):
                text = text[:len(text) -2]
            return text

        return str(value)
    
    def resolve(self, expr: Expression, depth: int):
        self.locals[expr] = depth

    def lookup_variable(self, name: Token, expr: Expression):
        distance = self.locals.get(expr)
        if distance is not None:
            return self.environment.get_at(distance, name.lexeme)
        return self.globals.get(name)
