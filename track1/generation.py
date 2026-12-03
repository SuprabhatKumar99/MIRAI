"""Generate feature plans from public Click source using bounded Gemini API requests."""
import ast
from dataclasses import asdict
import json
import os
from pathlib import Path
import re
from time import sleep
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from recipes import Edit, Feature

DEFAULT_MODEL = "gemini-flash-lite-latest"
MODEL_PATTERN = re.compile(r"gemini-[a-z0-9][a-z0-9.-]{1,64}")
URL = "https://generativelanguage.googleapis.com/v1beta/models/"

# Distinct source surfaces keep the batch focused on different behaviors.
SURFACES = (
    "src/click/formatting.py",
    "src/click/utils.py",
    "src/click/types.py",
    "src/click/testing.py",
    "src/click/termui.py",
)

TEXT = {"type": "string"}
EDIT_SCHEMA = {
    "type": "object",
    "properties": {
        "path": TEXT, "before": TEXT, "after": TEXT,
        "mutation": {"anyOf": [{"type": "null"}, {
            "type": "array", "items": TEXT, "minItems": 2, "maxItems": 2,
        }]},
    },
    "required": ["path", "before", "after", "mutation"],
    "additionalProperties": False,
}
PLAN_PROPERTIES = {key: TEXT for key in ("slug", "title", "requirements", "tests", "upstream_marker")}
PLAN_PROPERTIES["edits"] = {"type": "array", "items": EDIT_SCHEMA, "minItems": 1, "maxItems": 5}
PLAN_SCHEMA = {
    "type": "object",
    "properties": PLAN_PROPERTIES,
    "required": list(PLAN_PROPERTIES),
    "additionalProperties": False,
}


def decode_feature(row, allowed_path):
    required = {"slug", "title", "requirements", "edits", "tests", "upstream_marker"}
    if not isinstance(row, dict) or set(row) != required:
        raise ValueError("Expected one complete feature plan.")
    if any(not isinstance(row[k], str) or not row[k].strip() for k in required - {"edits"}):
        raise ValueError("Feature text fields must be nonempty strings.")
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)+", row["slug"]) or len(row["slug"]) > 55:
        raise ValueError("Expected a short lowercase feature slug.")
    marker = row["upstream_marker"].strip()
    if len(marker) < 8 or "\n" in marker:
        raise ValueError("Expected one distinctive new upstream API marker.")
    spec = row["edits"]
    if not isinstance(spec, list) or not 1 <= len(spec) <= 5:
        raise ValueError("Expected 1 to 5 focused source edits.")
    edits = []
    for entry in spec:
        if not isinstance(entry, dict) or set(entry) != {"path", "before", "after", "mutation"}:
            raise ValueError("Invalid source edit.")
        if entry["path"] != allowed_path or any(not isinstance(entry[k], str) for k in ("before", "after")):
            raise ValueError("Every edit must target the selected Click source file.")
        if not entry["before"] or entry["before"] == entry["after"]:
            raise ValueError("Each edit must change a nonempty source anchor.")
        mutation = entry["mutation"]
        if mutation is not None and (not isinstance(mutation, list) or len(mutation) != 2
                                     or any(not isinstance(part, str) for part in mutation)
                                     or not mutation[0] or mutation[0] == mutation[1]):
            raise ValueError("A mutation must be a source substitution or null.")
        edits.append(Edit(entry["path"], entry["before"], entry["after"], tuple(mutation) if mutation else None))
    if sum(edit.mutation is not None for edit in edits) != 1:
        raise ValueError("Expected exactly one deliberate mutant.")
    tests = row["tests"].strip()
    functions = [node for node in ast.parse(tests).body
                 if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")]
    if len(functions) != 3 or any(node.decorator_list or not any(
            isinstance(item, ast.Assert) for item in ast.walk(node)) for node in functions):
        raise ValueError("Expected three distinct, unparametrized pytest cases with assertions.")
    return Feature(row["slug"], row["title"], row["requirements"], tuple(edits),
                   "\n\n" + tests + "\n", marker)


def validate_plan(data):
    if (not isinstance(data, dict) or data.get("provider") != "gemini"
            or not MODEL_PATTERN.fullmatch(str(data.get("model", ""))) or not isinstance(data.get("features"), list)
            or len(data["features"]) != len(SURFACES)):
        raise ValueError("Invalid generated plan. Expected five Gemini feature records.")
    features = tuple(decode_feature(row, surface) for row, surface in zip(data["features"], SURFACES))
    if len({feature.slug for feature in features}) != len(features):
        raise ValueError("Generated feature slugs must be distinct.")
    return features


def context_from_source(source, limit=7600):
    if len(source) <= limit:
        return source
    lines = source.splitlines(keepends=True)
    first = "".join(lines[:45])
    selected = [first]
    length = len(first)
    for node in ast.parse(source).body:
        if not isinstance(node, (ast.FunctionDef, ast.ClassDef)) or node.name.startswith("_"):
            continue
        excerpt = "".join(lines[node.lineno - 1:node.end_lineno])
        if len(excerpt) <= 3200 and length + len(excerpt) < limit:
            selected.append(excerpt)
            length += len(excerpt)
        elif isinstance(node, ast.ClassDef):
            for method in node.body:
                if not isinstance(method, ast.FunctionDef) or method.name.startswith("_"):
                    continue
                excerpt = "".join(lines[method.lineno - 1:method.end_lineno])
                if len(excerpt) <= 2200 and length + len(excerpt) < limit:
                    selected.append(excerpt)
                    length += len(excerpt)
    return "\n# --- source excerpt ---\n".join(selected)


def request_feature(api_key, model, path, source, feedback):
    system = """Design one small, useful new backward-compatible feature by reading the
supplied public Click module. Do not add a security feature or a bug fix.
All code and tests must be offline and must not access network, secrets,
subprocesses, or files outside pytest temp fixtures. Return a single JSON
object with exactly slug, title, requirements, upstream_marker, edits, tests.

Use a lowercase hyphenated slug, a clear requirements text including the public
API and edge cases, and an upstream marker identifying a novel API. In edits
return a list of objects with path, before, after, mutation. Before must be
an exact, unique, verbatim substring of the given source (including spaces
and newlines). Use small anchors. An edit may only target the supplied path.
Mutation is null on all but one edit, where it is [old,new] and old is an
exact unique substring of after. It should break one or two cases only.

In tests return Python source with exactly three unparametrized pytest test
functions using assert. The factory supplies import click, from click.testing
import CliRunner, and import pytest. Explicitly import other Click submodules
if needed. Every case must fail on untouched Click and pass with the patch.
For API extensions each case should exercise the new API, even when testing
default behavior. Keep the tests independent and test the public behavior."""
    user = f"Module: {path}\nVerbatim excerpts from the checked-out source:\n{context_from_source(source)}"
    if feedback:
        user += f"\nPrevious candidate was rejected. Correct the following issue:\n{feedback[-2000:]}"
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"temperature": 0.25, "maxOutputTokens": 3000,
                             "responseMimeType": "application/json", "responseJsonSchema": PLAN_SCHEMA},
    }
    request = Request(URL + model + ":generateContent", data=json.dumps(body).encode(), headers={
        "x-goog-api-key": api_key, "Content-Type": "application/json",
    })
    try:
        with urlopen(request, timeout=120) as response:
            result = json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f"Gemini generation failed with HTTP {exc.code}. Check provider access and quota.") from None
    candidate = result["candidates"][0]
    if candidate.get("finishReason") != "STOP":
        raise ValueError(f"The model reply was incomplete ({candidate.get('finishReason')}).")
    return json.loads("".join(part.get("text", "") for part in candidate["content"]["parts"]
                              if not part.get("thought")))


def generate(read_source, check_candidate, log_failures):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL).strip()
    if not MODEL_PATTERN.fullmatch(model):
        raise ValueError("Expected a Gemini model ID in GEMINI_MODEL.")
    if not api_key:
        raise RuntimeError("Set GEMINI_API_KEY in the environment for live generation.")
    features = []
    for path in SURFACES:
        source = read_source(path)
        feedback = ""
        for attempt in range(1, 4):
            print(f"[generate] {path} / attempt {attempt}", flush=True)
            try:
                spec = request_feature(api_key, model, path, source, feedback)
                feature = decode_feature(spec, path)
                check_candidate(feature)
            except (SyntaxError, ValueError, KeyError, RuntimeError) as exc:
                feedback = str(exc)
                log_failures(path, attempt, feedback)
                if isinstance(exc, RuntimeError) and feedback.startswith("Gemini generation failed"):
                    if not any(f"HTTP {code}." in feedback for code in (429, 500, 502, 503, 504)):
                        raise
                    if attempt < 3:
                        sleep(attempt * 3)
                    feedback = ""
                continue
            features.append(asdict(feature))
            print(f"[generate] accepted candidate {feature.slug}", flush=True)
            break
        else:
            raise RuntimeError(f"No valid feature plan for {path} after 3 attempts.")
    plan = {"provider": "gemini", "model": model, "features": features}
    # Exercise the serialized replay representation before publishing it.
    validate_plan(json.loads(json.dumps(plan)))
    return plan
