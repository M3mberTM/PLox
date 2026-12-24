from .token import Token, TokenType


class ParseError(Exception):
    pass

class RuntimedError(RuntimeError):
    def __init__(self, token: Token, message: str) -> None:
        super().__init__(message)
        self.token = token

class BreakError(RuntimedError):
    def __init__(self, myself: Token) -> None:
        super().__init__(myself, "Break statement must be inside of a loop")

class ReturnError(RuntimeError):
    def __init__(self, value: object) -> None:
        super().__init__("Return statement must be inside of a function")
        self.value = value

class Reporter:

    had_error = False
    had_runtime_error = False
    source_lines: list[str] = []

    @staticmethod
    def set_source(source: str):
        Reporter.source_lines = source.split("\n")

    @staticmethod
    def error(line: int, col: int, message: str):
        Reporter.report(line, col, "", message)

    @staticmethod
    def token_error(token: Token, message: str):
        if token.type == TokenType.EOF:
            Reporter.report(token.line, token.col, "at the end", message)
        else:
            Reporter.report(token.line, token.col, f"at '{token.lexeme}'", message)

    @staticmethod
    def runtime_error(error: RuntimedError):
        print(f"{error!s}\n[line {error.token.line}]")
        print(Reporter.source_lines[error.token.line - 1])
        print(f"{' '*(error.token.col - 1)}^")
        Reporter.had_runtime_error = True

    @staticmethod
    def report(line: int, col: int, origin: str, message: str):
        print(f"[line {line}, col: {col}] Error {origin}: {message}")
        print(Reporter.source_lines[line - 1])
        print(f"{' '*(col -1)}^")
        Reporter.had_error = True
