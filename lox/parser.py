from .errors import ParseError, Reporter
from .expression import (
    Assignment,
    Binary,
    Call,
    CommaExpr,
    Conditional,
    Expression,
    Grouping,
    Literal,
    Logical,
    Unary,
    Variable,
)
from .token import Token, TokenType
from .stmt import Block, Break, Class, Function, Return, Stmt, Expr, Print, Var, If, While

"""
Two things to worry about here:
    PRECEDENCE - in case there is multiple operators in the expression, which one is evaluated
    first. Example is division being evaluated before additon

    ASSOCIATIVITY - if there is multiple of the same operator, which expression do we evaluate
    first. Example can be subtraction, which is left-associative as we go from left to right. 
    Assignment on the other hand is right-associative


Here is our "grammar" (what is possible to write):

expression     → equality ;
equality       → comparison ( ( "!=" | "==" ) comparison )* ;
comparison     → term ( ( ">" | ">=" | "<" | "<=" ) term )* ;
term           → factor ( ( "-" | "+" ) factor )* ;
factor         → unary ( ( "/" | "*" ) unary )* ;
unary          → ( "!" | "-" ) unary
               | primary ;
primary        → NUMBER | STRING | "true" | "false" | "nil"
               | "(" expression ")" ;

Each level matches the same level or one precedence higher. Equality has the lowest precedence so
it's done first. Then it's comparison, term, factor, unary, etc

This is an implementation of a RECURSIVE DESCENT PARSER which is simple to write yet quite strong.

ERROR HANDLING
- needs to detect and report
- can't hang or crash as the user uses it to see which syntax is valid
- be fast
- report as many errors as possible
- minimize cascading errors if possible

Here, I only implemented some of these rules.

In todays parsers, error recovery is used. To avoid just showing one error that can cascade and
therefore cover the whole buffer/file, we employ a rule that makes sure this is not the case.
An interesting one is called PANIC MODE. When a token is missing/incorrect, we enter panic mode.
The parser consumes tokens until it reaches one that might fit and then continues. This still
cascades a bit and might not report everything, however it's a good trade-off for how simple it 
is.


Now, in order to parse the entire program, we add another grammar in there:
program        → statement* EOF ;

statement      → exprStmt
               | printStmt ;

exprStmt       → expression ";" ;
printStmt      → "print" expression ";" ;

We also decided to not allow variable declarations inside control flow as it might be complicated
to debug therefore the grammar is updated as so:

program        → declaration* EOF ;

declaration    → varDecl
               | statement ;

varDecl        → "var" IDENTIFIER ( "=" expression )? ";" ;

statement      → exprStmt
               | printStmt ;

This grammar is a bit old in this comment but the idea stays the same still.
"""

class Parser:
    """
        Class for turning tokens into logical grammar with rules of precedence and associativity
    """

    def __init__(self, tokens: list[Token]) -> None:
        self.current = 0
        self.tokens = tokens

    def _expression(self) -> Expression:
        return self._assignment()

    def _assignment(self) -> Expression:
        # this one is weird as we cannot just look ahead as we don't want to evaluate the left
        # side if it's assignment. This one is called an l-value as we evaluate its storage location
        # rather than its content. R-values are values that produce a value instead and it's everything
        # else we discussed so far

        # here is a workaround for our one token lookahead only which would normally not be enough
        expr = self._or()

        if self._match(TokenType.EQUAL):
            equals = self._previous()
            value = self._comma()

            if isinstance(expr, Variable):
                name = expr.name
                return Assignment(name, value)

            self._error(equals, "Invalid assignment target")

        return expr
    
    def _or(self) -> Expression:
        expr = self._and()

        if self._match(TokenType.OR):
            operator = self._previous()
            right = self._and()
            expr = Logical(expr, operator, right)

        return expr

    def _and(self) -> Expression:
        expr = self._comma()

        if self._match(TokenType.AND):
            operator = self._previous()
            right = self._equality()
            expr = Logical(expr, operator, right)

        return expr

    def _comma(self) -> Expression:
        expr = self._ternary()

        while self._match(TokenType.COMMA):
            right = self._ternary()
            expr = CommaExpr(expr, right)

        return expr

    def _ternary(self) -> Expression:
        expr = self._equality()

        if self._match(TokenType.QUESTION):
            left = self._expression()
            self._consume(TokenType.COLON, "Ternary operator requires a colon between statements")
            right = self._ternary()
            expr = Conditional(expr, left, right)

        return expr


    def _equality(self) -> Expression:
        expr = self._comparison()

        while self._match(TokenType.BANG_EQUAL, TokenType.EQUAL_EQUAL):
            operator = self._previous()
            right = self._comparison()
            expr = Binary(expr, operator, right)

        return expr

    def _comparison(self) -> Expression:
        expr = self._term()

        while self._match(TokenType.GREATER, TokenType.GREATER_EQUAL,TokenType.LESS,
        TokenType.LESS_EQUAL):
            operator = self._previous()
            right = self._term()
            expr = Binary(expr, operator, right)

        return expr

    def _term(self) -> Expression:
        expr = self._factor()

        while self._match(TokenType.MINUS, TokenType.PLUS):
            operator = self._previous()
            right = self._factor()
            expr = Binary(expr, operator, right)

        return expr

    def _factor(self) -> Expression:
        expr = self._unary()

        while self._match(TokenType.SLASH, TokenType.STAR):
            operator = self._previous()
            right = self._unary()
            expr = Binary(expr, operator, right)

        return expr

    def _unary(self) -> Expression:
        if self._match(TokenType.BANG, TokenType.MINUS):
            operator = self._previous()
            right = self._unary()
            return Unary(operator, right)

        return self._call()

    def _call(self) -> Expression:
        expr = self._primary()

        while(True):
            if self._match(TokenType.LEFT_PAREN):
                expr = self._finishCall(expr)
            else:
                break

        return expr

    def _unwind_comma_expression(self, expression: CommaExpr)->list[Expression]:
        values: list[Expression] = [] 
        expr = expression
        while True:
            values.append(expr.left)
            if not isinstance(expr.right, CommaExpr):
                break
            expr = expr.right
        values.append(expr.right)
        return values

    def _finishCall(self, callee: Expression) -> Expression:
        arguments: list[Expression] = []
        if not self._check(TokenType.RIGHT_PAREN):
            while True:
                if len(arguments) >= 255:
                    self._error(self._peek(), "Can't have more than 255 arguments")
                expression = self._expression()
                if isinstance(expression,CommaExpr):
                    arguments.extend(self._unwind_comma_expression(expression))
                else:
                    arguments.append(expression)
                if not self._match(TokenType.COMMA):
                    break

        paren = self._consume(TokenType.RIGHT_PAREN, "Expected ')' after arguments")

        return Call(callee, paren, arguments)


    def _primary(self) -> Expression:
        if self._match(TokenType.FALSE):
            return Literal(False)
        if self._match(TokenType.TRUE):
            return Literal(True)
        if self._match(TokenType.NIL):
            return Literal(None)

        if self._match(TokenType.NUMBER, TokenType.STRING):
            return Literal(self._previous().literal)

        if self._match(TokenType.IDENTIFIER):
            return Variable(self._previous())

        if self._match(TokenType.LEFT_PAREN):
            expr = self._expression()
            self._consume(TokenType.RIGHT_PAREN, "Expected ')' after expression")
            return Grouping(expr)
        if self._is_at_the_end():
            raise ParseError("EOF")

        raise self._error(self._peek(), "Invalid token")

    def _match(self, *tokens: TokenType) -> bool:
        for token_type in tokens:
            if self._check(token_type):
                self._advance()
                return True
        return False

    def _advance(self) -> Token:
        if not self._is_at_the_end():
            self.current += 1
        return self._previous()

    def _check(self, token_type: TokenType) -> bool:
        if self._is_at_the_end():
            return False
        return self._peek().type == token_type

    def _is_at_the_end(self):
        return self._peek().type == TokenType.EOF

    def _peek(self)->Token:
        return self.tokens[self.current]

    def _previous(self) -> Token:
        return self.tokens[self.current-1]

    def _consume(self, token_type: TokenType, msg: str) -> Token:
        if self._check(token_type):
            return self._advance()
        
        # needs to use previous, otherwise it reports the error on 
        raise self._error(self._previous(), msg) 

    def _error(self, token: Token, msg: str):
        Reporter.token_error(token, msg)
        return ParseError(msg)

    def _synchronize(self):
        self._advance()

        while not self._is_at_the_end():
            if self._previous().type == TokenType.SEMICOLON:
                return

            match self._peek().type:
                case TokenType.CLASS:
                    pass
                case TokenType.FUN:
                    pass
                case TokenType.VAR:
                    pass
                case TokenType.FOR:
                    pass
                case TokenType.IF:
                    pass
                case TokenType.WHILE:
                    pass
                case TokenType.PRINT:
                    pass
                case TokenType.RETURN:
                    return

            self._advance()

    def _print_statement(self) -> Stmt:
        value = self._expression()
        self._consume(TokenType.SEMICOLON, "Expected ';' after value.")
        return Print(value)
    
    def _expression_statement(self) -> Stmt:
        value = self._expression()
        self._consume(TokenType.SEMICOLON, "Expected ';' after value.")
        return Expr(value)

    def block(self) -> list[Stmt]:
        statements: list[Stmt] = []

        while not self._check(TokenType.RIGHT_BRACE) and not self._is_at_the_end():
            statement = self.declaration()
            if statement is None:
                continue
            statements.append(statement)

        self._consume(TokenType.RIGHT_BRACE, "Expected '}' after block")
        return statements

    def _break_statement(self) -> Stmt:
        self._consume(TokenType.SEMICOLON, "Expected ';' after break statement")
        return Break(self._previous())

    def _return_statement(self) -> Stmt:
        keyword = self._previous()
        value: Expression | None = None
        if not self._check(TokenType.SEMICOLON):
            value = self._expression()

        self._consume(TokenType.SEMICOLON, "Expected ';' after return value")
        return Return(keyword, value)

    def statement(self) -> Stmt:
        if self._match(TokenType.FOR):
            return self._for_statement()
        if self._match(TokenType.IF):
            return self.if_statement()
        if self._match(TokenType.PRINT):
            return self._print_statement()
        if self._match(TokenType.RETURN):
            return self._return_statement()
        if self._match(TokenType.WHILE):
            return self._while_statement()
        if self._match(TokenType.BREAK):
            return self._break_statement()
        if self._match(TokenType.LEFT_BRACE):
            return Block(self.block())
        return self._expression_statement()

    def _while_statement(self) -> Stmt:
        self._consume(TokenType.LEFT_PAREN, "Expected '(' after 'while'")
        condition = self._expression()
        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after 'condition'")

        body = self.statement()
        return While(condition, body)

    def _for_statement(self) -> Stmt:
        self._consume(TokenType.LEFT_PAREN, "Expected '(' after 'while'")
        
        initializer = None
        if self._match(TokenType.SEMICOLON):
            initializer = None
        elif self._match(TokenType.VAR):
            initializer = self.var_declaration()
        else:
            initializer = self._expression_statement()

        condition = None
        if not self._check(TokenType.SEMICOLON):
            condition = self._expression()

        self._consume(TokenType.SEMICOLON, "Expected ';' after loop condition")

        increment = None
        if not self._check(TokenType.RIGHT_PAREN):
            increment = self._expression()

        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after for clauses")

        body = self.statement()

        if increment is not None:
            body = Block([body, Expr(increment)])

        if condition is None:
            condition = Literal(True)

        body = While(condition, body)

        if initializer is not None:
            body = Block([initializer, body])

        return body

    def if_statement(self) -> Stmt:
        self._consume(TokenType.LEFT_PAREN, "Expected '(' after 'if'")
        condition = self._expression()
        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after condition")

        thenBranch = self.statement()
        elseBranch = None
        if self._match(TokenType.ELSE):
            elseBranch = self.statement()

        return If(condition, thenBranch, elseBranch)
    
    def declaration(self) -> Stmt | None:
        try:
            if self._match(TokenType.CLASS):
                return self._class_declaration()
            if self._match(TokenType.FUN):
                return self._function("function")
            if self._match(TokenType.VAR):
                return self.var_declaration()
            return self.statement()
        except ParseError as e:
            self._synchronize()
            return None

    def _class_declaration(self) -> Class:
        """
            class = "class" IDENTIFIER "{" function* "}" ;
        """
        name = self._consume(TokenType.IDENTIFIER, "Expected class name")
        self._consume(TokenType.LEFT_BRACE, "Expected '{' before class body")

        methods: list[Function] = []

        while not self._check(TokenType.RIGHT_BRACE) and not self._is_at_the_end():
            methods.append(self._function("method"))

        self._consume(TokenType.RIGHT_BRACE, "Expected '}' after class body")

        return Class(name, methods)

    def _function(self, kind: str) -> Function:
        """
            function = IDENTIFIER "(" parameters? ")"  block;
            parameters = IDENTIFIER ( "," IDENTIFIER )*;
        """
        # parsing function name
        name = self._consume(TokenType.IDENTIFIER, f"Expected {kind} name.")
        
        # parsing function arguments
        self._consume(TokenType.LEFT_PAREN, f"Expected '(' after {kind} name.")
        parameters: list[Token] = []

        if not self._check(TokenType.RIGHT_PAREN):
            while True:
                if len(parameters) >= 255:
                    self._error(self._peek(), "Can't have more than 255 parameters")

                parameters.append(self._consume(TokenType.IDENTIFIER, "Expected parameter name"))
                if not self._match(TokenType.COMMA):
                    break

        self._consume(TokenType.RIGHT_PAREN, "Expected ')' after parameters")
        
        # parsing function body
        self._consume(TokenType.LEFT_BRACE, "Expected '{' before " + kind + " body.")
        body = self.block()
        return Function(name, parameters, body)

    def var_declaration(self) -> Stmt:
        """
        var = "var" IDENTIFIER ( = expression )?;
        """
        name = self._consume(TokenType.IDENTIFIER, "Expected a variable name")

        initializer: Expression | None = None

        if self._match(TokenType.EQUAL):
            initializer = self._expression()

        self._consume(TokenType.SEMICOLON, "Expected ';' after variable declaration")
        return Var(name, initializer)

    def parse(self) -> list[Stmt]:
        statements: list[Stmt] = []
        while not self._is_at_the_end():
            statement = self.declaration()
            if statement is not None:
                statements.append(statement)
        return statements
