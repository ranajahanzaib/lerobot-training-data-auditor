"""Small SPDX-aware expression parser; unknown/custom terms stay unresolved."""

from __future__ import annotations

import re

ALIASES = {
    "cc0-1.0": "CC0-1.0",
    "cc0": "CC0-1.0",
    "cc-by-1.0": "CC-BY-1.0",
    "cc-by-2.0": "CC-BY-2.0",
    "cc-by-2.5": "CC-BY-2.5",
    "cc-by-3.0": "CC-BY-3.0",
    "cc-by-4.0": "CC-BY-4.0",
    "cc-by-sa-2.0": "CC-BY-SA-2.0",
    "cc-by-sa-3.0": "CC-BY-SA-3.0",
    "cc-by-sa-4.0": "CC-BY-SA-4.0",
    "cc-by-nc-4.0": "CC-BY-NC-4.0",
    "ccby-nc-4.0": "CC-BY-NC-4.0",
    "cc-by-nc-sa-4.0": "CC-BY-NC-SA-4.0",
    "ccby-nc-sa-4.0": "CC-BY-NC-SA-4.0",
    "ccby-nc-sa4.0": "CC-BY-NC-SA-4.0",
    "cc-by-nd-4.0": "CC-BY-ND-4.0",
    "cc-by-nc-nd-4.0": "CC-BY-NC-ND-4.0",
    "mit": "MIT",
    "apache-2.0": "Apache-2.0",
    "bsd-3-clause": "BSD-3-Clause",
    "bsd-2-clause": "BSD-2-Clause",
    "bsd-4-clause": "BSD-4-Clause",
    "odc-by-1.0": "ODC-By-1.0",
    "odbl-1.0": "ODbL-1.0",
}
NONCOMMERCIAL = {"CC-BY-NC-4.0", "CC-BY-NC-SA-4.0", "CC-BY-NC-ND-4.0"}
SHARE_ALIKE = {"CC-BY-SA-2.0", "CC-BY-SA-3.0", "CC-BY-SA-4.0", "CC-BY-NC-SA-4.0", "ODbL-1.0"}
NO_DERIVATIVES = {"CC-BY-ND-4.0", "CC-BY-NC-ND-4.0"}
NO_ATTRIBUTION = {"CC0-1.0"}
TOKEN = re.compile(r"\s*(\(|\)|AND\b|OR\b|WITH\b|[A-Za-z0-9.+-]+)", re.IGNORECASE)


class _Parser:
    def __init__(self, raw: str):
        self.tokens = TOKEN.findall(raw)
        self.position = 0
        residue = TOKEN.sub("", raw)
        if residue.strip():
            raise ValueError("Invalid SPDX expression")

    def peek(self) -> str | None:
        return self.tokens[self.position] if self.position < len(self.tokens) else None

    def take(self) -> str:
        token = self.peek()
        if token is None:
            raise ValueError("Unexpected end of SPDX expression")
        self.position += 1
        return token

    def parse(self):
        node = self.parse_or()
        if self.peek() is not None:
            raise ValueError("Unexpected token in SPDX expression")
        return node

    def parse_or(self):
        node = self.parse_and()
        while (self.peek() or "").upper() == "OR":
            self.take()
            node = ("OR", node, self.parse_and())
        return node

    def parse_and(self):
        node = self.parse_primary()
        while (self.peek() or "").upper() == "AND":
            self.take()
            node = ("AND", node, self.parse_primary())
        return node

    def parse_primary(self):
        token = self.take()
        if token == "(":
            node = self.parse_or()
            if self.take() != ")":
                raise ValueError("Unclosed SPDX parenthesis")
            return node
        if token.upper() in {"AND", "OR", "WITH", ")"}:
            raise ValueError("Expected SPDX licence identifier")
        identifier = ALIASES.get(token.lower())
        if identifier is None:
            raise ValueError(f"Unrecognized SPDX identifier: {token}")
        if (self.peek() or "").upper() == "WITH":
            raise ValueError("SPDX WITH exceptions are not normalized by this version")
        return ("ID", identifier)


def _commercial(node):
    if node[0] == "ID":
        return node[1] not in NONCOMMERCIAL
    left, right = _commercial(node[1]), _commercial(node[2])
    if node[0] == "AND":
        if left is False or right is False:
            return False
        if left is None or right is None:
            return None
        return True
    if left is True or right is True:
        return True
    if left is None or right is None:
        return None
    return False


def _attribution(node):
    if node[0] == "ID":
        return node[1] not in NO_ATTRIBUTION
    left, right = _attribution(node[1]), _attribution(node[2])
    if node[0] == "AND":
        return left or right
    return left and right


def _restrictions(node) -> list[str]:
    if node[0] == "ID":
        result = []
        if node[1] in SHARE_ALIKE:
            result.append("SHARE_ALIKE_REVIEW")
        if node[1] in NO_DERIVATIVES:
            result.append("NO_DERIVATIVES_REVIEW")
        if node[1] in NONCOMMERCIAL:
            result.append("NON_COMMERCIAL_RESTRICTION")
        return result
    return sorted(set(_restrictions(node[1]) + _restrictions(node[2])))


def _render(node, parent_precedence=0):
    if node[0] == "ID":
        return node[1]
    precedence = 2 if node[0] == "AND" else 1
    text = f"{_render(node[1], precedence)} {node[0]} {_render(node[2], precedence)}"
    return f"({text})" if precedence < parent_precedence else text


def normalize(raw: str | None) -> tuple[str | None, bool | None, bool | None, list[str]]:
    if not raw or not raw.strip():
        return None, None, None, []
    compact = re.sub(r"\s+", "", raw).lower()
    if compact in ALIASES:
        node = ("ID", ALIASES[compact])
    else:
        try:
            node = _Parser(raw.strip()).parse()
        except ValueError as exc:
            return None, None, None, [str(exc)]
    return _render(node), _commercial(node), _attribution(node), _restrictions(node)
