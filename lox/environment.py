"""
    Throughout the code, we will need to store variables and their current values. These
    are stored in what's called an Environment. This is a simple implementation of such a thing

    We need methods for definition of a new variable

    We also need to worry about referring to variable vs using it. Referring to a variable 
    in code should be allowed even if it wasn't declared yet, but using it on the other hand
    no.
"""

from .token import Token


class Environment:

    def __init__(self) -> None:
        self.values: dict[str, object] = {}

    def define(self, name: str, value: object):
        self.values[name] = value

    def get(self, name: Token) -> object:
        value = self.values.get(name.lexeme)
        if value is not None:
            return value

        raise RuntimeError(name, "Undefined variable '", name.lexeme, "'.")
