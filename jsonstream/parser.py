"""Parse JSON that arrives in pieces.

Two modes matter in practice: a stream of concatenated values (JSON Lines, log dumps) and one large
top-level array whose elements should be handed over as they arrive. Both are handled by scanning
for value boundaries with a depth counter that knows about strings and escapes, then delegating the
actual parse of each complete value to the standard json module.
"""
from __future__ import annotations

import json


class JSONStreamParser:
    def __init__(self):
        self.buffer = ""
        self.values_emitted = 0

    def feed(self, chunk: str):
        """Add a chunk and return every complete value it completed."""
        if not isinstance(chunk, str):
            raise TypeError("chunks must be strings")
        self.buffer += chunk
        return self._drain()

    def _drain(self):
        out = []
        while True:
            start = self._skip_whitespace(0)
            if start >= len(self.buffer):
                self.buffer = ""
                return out
            end = self._value_end(start)
            if end is None:
                self.buffer = self.buffer[start:]
                return out
            text = self.buffer[start:end]
            try:
                value = json.loads(text)
            except json.JSONDecodeError as exc:
                raise ValueError(f"incomplete or invalid JSON value {text[:40]!r}: {exc}") from None
            out.append(value)
            self.values_emitted += 1
            self.buffer = self.buffer[end:]

    def _skip_whitespace(self, position):
        while position < len(self.buffer) and self.buffer[position] in " \t\r\n":
            position += 1
        return position

    def _value_end(self, start):
        """Index just past the value starting at `start`, or None when it is not complete yet."""
        if start >= len(self.buffer):
            return None
        char = self.buffer[start]
        if char in "{[":
            depth = 0
            in_string = False
            escaped = False
            for index in range(start, len(self.buffer)):
                current = self.buffer[index]
                if in_string:
                    if escaped:
                        escaped = False
                    elif current == "\\":
                        escaped = True
                    elif current == '"':
                        in_string = False
                    continue
                if current == '"':
                    in_string = True
                elif current in "{[":
                    depth += 1
                elif current in "}]":
                    depth -= 1
                    if depth == 0:
                        return index + 1
            return None
        if char == '"':
            escaped = False
            for index in range(start + 1, len(self.buffer)):
                current = self.buffer[index]
                if escaped:
                    escaped = False
                elif current == "\\":
                    escaped = True
                elif current == '"':
                    return index + 1
            return None
        # numbers, true, false, null: end at whitespace or a structural character
        for index in range(start, len(self.buffer)):
            if self.buffer[index] in " \t\r\n,]}":
                return index
        return None                      # still growing

    def close(self):
        """Anything left over is an incomplete value."""
        if self.buffer.strip():
            raise ValueError(f"stream ended with incomplete data: {self.buffer[:40]!r}")
        return self.values_emitted


def parse_stream(chunks):
    """Yield each complete JSON value from an iterable of text chunks."""
    parser = JSONStreamParser()
    for chunk in chunks:
        yield from parser.feed(chunk)
    parser.close()


class ArrayStreamParser:
    """Emits the elements of one top-level array as each element completes."""

    def __init__(self):
        self.buffer = ""
        self.pos = 0
        self.started = False
        self.done = False

    def feed(self, chunk: str):
        if not isinstance(chunk, str):
            raise TypeError("chunks must be strings")
        self.buffer += chunk
        out = []
        while not self.done:
            if not self.started:
                index = self.pos
                while index < len(self.buffer) and self.buffer[index] in " \t\r\n":
                    index += 1
                if index >= len(self.buffer):
                    self.pos = index
                    break
                if self.buffer[index] != "[":
                    raise ValueError("stream did not contain a top-level array")
                self.started = True
                self.pos = index + 1
                continue
            index = self.pos
            while index < len(self.buffer) and self.buffer[index] in " \t\r\n,":
                index += 1
            if index >= len(self.buffer):
                self.pos = index
                break
            if self.buffer[index] == "]":
                self.done = True
                self.pos = index + 1
                break
            end = self._element_end(index)
            if end is None:
                self.pos = index
                break
            out.append(json.loads(self.buffer[index:end]))
            self.pos = end
        return out

    def _element_end(self, start):
        char = self.buffer[start]
        if char in "{[":
            depth = 0
            in_string = False
            escaped = False
            for index in range(start, len(self.buffer)):
                current = self.buffer[index]
                if in_string:
                    if escaped:
                        escaped = False
                    elif current == "\\":
                        escaped = True
                    elif current == '"':
                        in_string = False
                    continue
                if current == '"':
                    in_string = True
                elif current in "{[":
                    depth += 1
                elif current in "}]":
                    depth -= 1
                    if depth == 0:
                        return index + 1
            return None
        if char == '"':
            escaped = False
            for index in range(start + 1, len(self.buffer)):
                current = self.buffer[index]
                if escaped:
                    escaped = False
                elif current == "\\":
                    escaped = True
                elif current == '"':
                    return index + 1
            return None
        for index in range(start, len(self.buffer)):
            if self.buffer[index] in ",]":
                return index
        return None

    def close(self):
        if not self.started:
            raise ValueError("stream did not contain a top-level array")
        if not self.done:
            raise ValueError("array stream ended before the closing bracket")


def parse_array_stream(chunks):
    """Yield elements of a single top-level JSON array as they complete."""
    parser = ArrayStreamParser()
    for chunk in chunks:
        yield from parser.feed(chunk)
    parser.close()
