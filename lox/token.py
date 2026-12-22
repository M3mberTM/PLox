from .token_type import TokenType


class Token:
    def __init__(self, token_type: TokenType, lexeme: str, literal: object, line: int,
                 col: int) -> None:
        self.type = token_type # the type that we can match later
        self.lexeme = lexeme # the actual thing we matched
        self.literal = literal # the value of the thing we matched
        self.line = line
        self.col = col

    def to_string(self) -> str:
        return f"{self.type} {self.lexeme} {self.literal}"
