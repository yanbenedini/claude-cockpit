"""Aliases de tipo compartilhados."""

from __future__ import annotations

#: Objeto JSON decodificado. Usamos ``object`` no valor para forcar verificacao
#: explicita de tipo antes de qualquer uso.
JsonObject = dict[str, object]
