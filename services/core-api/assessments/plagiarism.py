"""Structural Python AST plagiarism detection for Core API (mirrors assessment-runner logic)."""

from __future__ import annotations

import ast
import hashlib
import re
from typing import Any


class _CanonicalAstNormalizer(ast.NodeTransformer):
    def __init__(self) -> None:
        self._var_map: dict[str, str] = {}
        self._counter = 0

    def _alias(self, name: str) -> str:
        if name in {"self", "cls", "True", "False", "None"}:
            return name
        if name not in self._var_map:
            self._var_map[name] = f"V{self._counter}"
            self._counter += 1
        return self._var_map[name]

    def _strip_docstring(self, body: list[ast.stmt]) -> list[ast.stmt]:
        if (
            body
            and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)
        ):
            return body[1:]
        return body

    def visit_Module(self, node: ast.Module) -> ast.AST:
        node.body = self._strip_docstring(node.body)
        return self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        node.name = self._alias(node.name)
        node.body = self._strip_docstring(node.body)
        return self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AST:
        node.name = self._alias(node.name)
        node.body = self._strip_docstring(node.body)
        return self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
        node.name = self._alias(node.name)
        node.body = self._strip_docstring(node.body)
        return self.generic_visit(node)

    def visit_arg(self, node: ast.arg) -> ast.AST:
        node.arg = self._alias(node.arg)
        return self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> ast.AST:
        node.id = self._alias(node.id)
        return node

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        if isinstance(node.value, str):
            return ast.Constant(value="<STR>")
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return ast.Constant(value=0)
        return node


def extract_ast_shingles(code: str, shingle_size: int = 4) -> tuple[str, list[str], bool]:
    src = (code or "").strip()
    if not src:
        return "", [], True
    try:
        tree = ast.parse(src)
        normalized = _CanonicalAstNormalizer().visit(tree)
        dumped = ast.dump(normalized, annotate_fields=False, include_attributes=False)
        tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|[()\[\],]", dumped)
        parse_ok = True
    except SyntaxError:
        stripped = re.sub(r"#.*", "", src)
        tokens = re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\S", stripped)
        dumped = " ".join(tokens)
        parse_ok = False

    structural_hash = hashlib.sha256(dumped.encode("utf-8")).hexdigest()
    if len(tokens) < shingle_size:
        shingles = [" ".join(tokens)] if tokens else []
    else:
        shingles = [
            " ".join(tokens[i : i + shingle_size])
            for i in range(len(tokens) - shingle_size + 1)
        ]
    return structural_hash, shingles, parse_ok


def jaccard_similarity(shingles_a: list[str], shingles_b: list[str]) -> float:
    set_a, set_b = set(shingles_a), set(shingles_b)
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / len(set_a | set_b)


def analyze_python_similarity(
    *,
    target_code: str,
    prior_submissions: list[dict[str, str]],
    reference_templates: list[dict[str, str]] | None = None,
    advisory_threshold: int = 75,
) -> dict[str, Any]:
    """Computes tenant-scoped AST structural similarity without exposing private source code."""
    struct_hash, target_shingles, parse_ok = extract_ast_shingles(target_code)
    if not target_shingles:
        return {
            "structural_sha256": struct_hash,
            "ast_parse_ok": parse_ok,
            "max_similarity_percent": 0,
            "matched_references": [],
            "advisory_flag": False,
            "note": "No executable code provided for AST similarity check.",
        }

    matches: list[dict[str, Any]] = []
    max_pct = 0

    for item in prior_submissions:
        peer_hash, peer_shingles, _ = extract_ast_shingles(item.get("code", ""))
        sim = jaccard_similarity(target_shingles, peer_shingles)
        pct = 100 if (peer_hash and peer_hash == struct_hash) else round(sim * 100)
        max_pct = max(max_pct, pct)
        if pct >= 50:
            matches.append(
                {
                    "source_type": "cohort_submission",
                    "reference_id": str(item.get("attempt_id", "")),
                    "similarity_percent": pct,
                }
            )

    for tmpl in reference_templates or []:
        tmpl_hash, tmpl_shingles, _ = extract_ast_shingles(tmpl.get("code", ""))
        sim = jaccard_similarity(target_shingles, tmpl_shingles)
        pct = 100 if (tmpl_hash and tmpl_hash == struct_hash) else round(sim * 100)
        max_pct = max(max_pct, pct)
        if pct >= 50:
            matches.append(
                {
                    "source_type": "reference_template",
                    "reference_id": str(tmpl.get("template_id", "template")),
                    "similarity_percent": pct,
                }
            )

    matches.sort(key=lambda m: m["similarity_percent"], reverse=True)
    advisory_flag = max_pct >= advisory_threshold
    return {
        "structural_sha256": struct_hash,
        "ast_parse_ok": parse_ok,
        "max_similarity_percent": max_pct,
        "matched_references": matches[:5],
        "advisory_flag": advisory_flag,
        "note": (
            "Elevated AST similarity detected; flagged strictly as advisory for human review."
            if advisory_flag
            else "No elevated AST structural overlap detected."
        ),
    }
