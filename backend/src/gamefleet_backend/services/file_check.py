"""Syntax checks for the raw file editor. Each problem names a line and column (1-based) so the editor can mark
the spot. Errors are files the game or compose cannot read (broken JSON or YAML) and refuse a save; warnings
are likely mistakes in formats that accept almost anything (properties, ini) and only inform.
"""
import json
import re
from typing import Literal, Optional

from ruamel.yaml import YAML
from ruamel.yaml.constructor import DuplicateKeyError
from ruamel.yaml.error import MarkedYAMLError

from gamefleet_backend.models.config_info import FileProblem

Kind = Literal["yaml", "json", "properties", "ini", "text"]
MAX_PROBLEMS = 50


def kind_of(path: str) -> Kind:
    name = path.rsplit("/", 1)[-1].lower()
    if name.endswith((".yml", ".yaml")):
        return "yaml"
    if name.endswith(".json"):
        return "json"
    if name.endswith(".properties"):
        return "properties"
    if name.endswith(".ini"):
        return "ini"
    return "text"


def check(kind: Kind, text: str, service: Optional[str] = None) -> list[FileProblem]:
    """`service`: for a compose file, the service the server runs as; the file must still define it."""
    if kind == "json":
        problems = _json(text)
    elif kind == "yaml":
        problems = _yaml(text, service)
    elif kind == "properties":
        problems = _properties(text)
    elif kind == "ini":
        problems = _ini(text)
    else:
        problems = []
    return problems[:MAX_PROBLEMS]


def first_error(problems: list[FileProblem]) -> Optional[str]:
    """The first error as one sentence for a refused save, or None."""
    for p in problems:
        if p.severity == "error":
            return f"Line {p.line}, column {p.column}: {p.message}"
    return None


def _json(text: str) -> list[FileProblem]:
    try:
        json.loads(text)
    except json.JSONDecodeError as exc:
        return [FileProblem(line=exc.lineno, column=exc.colno, message=_sentence(exc.msg))]
    return []


def _yaml(text: str, service: Optional[str]) -> list[FileProblem]:
    try:
        document = YAML(typ="rt").load(text)
    except DuplicateKeyError as exc:
        mark = exc.problem_mark
        key = re.search(r'duplicate key "([^"]*)"', exc.problem or "")
        first = exc.context_mark.line + 1 if exc.context_mark else None
        message = f"{key.group(1) if key else 'This key'} is set twice in the same block"
        return [FileProblem(line=mark.line + 1, column=mark.column + 1,
                            message=message + (f" (the block starts on line {first})." if first else "."))]
    except MarkedYAMLError as exc:
        mark = exc.problem_mark or exc.context_mark
        if mark is None:
            return [FileProblem(line=1, message=_sentence(str(exc)))]
        return [FileProblem(line=mark.line + 1, column=mark.column + 1, message=_yaml_message(exc))]
    if service is None:
        return []
    services = document.get("services") if isinstance(document, dict) else None
    if not isinstance(services, dict) or service not in services:
        line = _line_of(text, r"^services\s*:") or 1
        return [FileProblem(line=line, message=f"The file must keep the service {service}; GameFleet runs this server as it.")]
    return []


def _yaml_message(exc: MarkedYAMLError) -> str:
    problem = exc.problem or exc.context or "Not valid YAML"
    if "'\\t'" in problem:
        return "Tab character: YAML indents with spaces only."
    if "<block end>" in problem or "expected <block" in problem:
        return "The indentation does not fit the lines above."
    if "mapping values are not allowed" in problem:
        return "Unexpected ':'; put text with ': ' in quotes."
    if "end of stream" in problem and "quoted" in (exc.context or ""):
        opened = exc.context_mark.line + 1 if exc.context_mark else None
        return "A quote is never closed" + (f" (it opens on line {opened})." if opened else ".")
    message = _sentence(problem)
    if exc.context and exc.context_mark:
        message = message.rstrip(".") + f" ({exc.context} from line {exc.context_mark.line + 1})."
    return message


# Java properties: the key ends at the first unescaped '=', ':' or whitespace; '#' and '!' start a comment.
_PROPERTY_KEY = re.compile(r"^\s*((?:\\.|[^=:\s\\])+)\s*([=:]?)")


def _properties(text: str) -> list[FileProblem]:
    problems: list[FileProblem] = []
    seen: dict[str, int] = {}
    lines = text.split("\n")
    continued = False
    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        if continued:  # the previous line ended in an odd number of backslashes
            continued = _continues(line)
            continue
        if not stripped or stripped[0] in "#!":
            continue
        continued = _continues(line)
        match = _PROPERTY_KEY.match(line)
        if not match:
            continue
        key = match.group(1)
        # "key value" is valid too: whitespace alone separates; only a bare key has no value at all.
        if not match.group(2) and not line[match.end():].strip():
            problems.append(FileProblem(line=number, column=match.start(1) + 1, severity="warning",
                                        message=f"No '=' on this line: {key} is read as a key without a value."))
        if key in seen:
            problems.append(FileProblem(line=number, column=match.start(1) + 1, severity="warning",
                                        message=f"{key} is already set on line {seen[key]}; this later line wins."))
        seen[key] = number
    return problems


def _continues(line: str) -> bool:
    trailing = len(line) - len(line.rstrip("\\"))
    return trailing % 2 == 1


def _ini(text: str) -> list[FileProblem]:
    problems: list[FileProblem] = []
    in_section = False
    for number, line in enumerate(text.split("\n"), 1):
        stripped = line.strip()
        if not stripped or stripped[0] in ";#":
            continue
        column = len(line) - len(line.lstrip()) + 1
        if stripped.startswith("["):
            if not stripped.endswith("]"):
                problems.append(FileProblem(line=number, column=column, severity="warning",
                                            message="The section name has no closing ']'."))
            in_section = True
        elif "=" not in stripped:
            problems.append(FileProblem(line=number, column=column, severity="warning",
                                        message="No '=' on this line; the game ignores it."))
        elif not in_section:
            problems.append(FileProblem(line=number, column=column, severity="warning",
                                        message="This setting is outside of any [section]; the game ignores it."))
    return problems


def _sentence(text: str) -> str:
    text = text.strip()
    if not text:
        return "Not valid."
    text = text[0].upper() + text[1:]
    return text if text.endswith(".") else text + "."


def _line_of(text: str, pattern: str) -> Optional[int]:
    for number, line in enumerate(text.split("\n"), 1):
        if re.match(pattern, line):
            return number
    return None
