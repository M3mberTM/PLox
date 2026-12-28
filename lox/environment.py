"""
    Throughout the code, we will need to store variables and their current values. These
    are stored in what's called an Environment. This is a simple implementation of such a thing

    We need methods for definition of a new variable

    We also need to worry about referring to variable vs using it. Referring to a variable 
    in code should be allowed even if it wasn't declared yet, but using it on the other hand
    no.
"""

from __future__ import annotations

from typing import Final
from .token import Token


class Environment:

    def __init__(self, enclosing: Environment | None = None) -> None:
        self.values: dict[str, object] = {}
        self.enclosing = enclosing

    def define(self, name: str, value: object):
        self.values[name] = value

    def get(self, name: Token) -> object:
        if name.lexeme in self.values:
            return self.values.get(name.lexeme)
        
        if self.enclosing is not None:
            return self.enclosing.get(name)
        raise RuntimeError(name, "Undefined variable '", name.lexeme, "'.")

    def assign(self, name: Token, value: object):
        if name.lexeme in self.values:
            self.values[name.lexeme] = value
            return

        if self.enclosing is not None:
            return self.enclosing.assign(name, value)

        raise RuntimeError(name, "Undefined variable '", name.lexeme, "'.")

    def get_at(self, distance: int, name: str):
        ancestor = self.ancestor(distance)
        if ancestor is None:
            return None
        return ancestor.values.get(name)

    def assign_at(self, distance: int, name: Token, value: object):
        ancestor = self.ancestor(distance)
        if ancestor is not None:
            ancestor.values[name.lexeme] = value
    
    def ancestor(self, distance: int):
        environment = self
        for i in range(distance):
            if environment is None:
                break
            environment = environment.enclosing

        return environment

