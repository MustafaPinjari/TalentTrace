"""Modular runtime adapters for the 7 supported sandboxed assessment languages/engines."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RuntimeAdapter:
    runtime_id: str
    default_image: str
    env_image_var: str
    compile_step: str
    default_entrypoint: str
    supports_compiled_binary: bool = False
    tmpfs_size: str = "64m"


RUNTIME_ADAPTERS: dict[str, RuntimeAdapter] = {
    "python-3.12": RuntimeAdapter(
        runtime_id="python-3.12",
        default_image="python:3.12-slim",
        env_image_var="ASSESSMENT_RUNNER_PYTHON_IMAGE",
        compile_step="",
        default_entrypoint="python -m unittest discover -s tests",
    ),
    "node-20": RuntimeAdapter(
        runtime_id="node-20",
        default_image="node:20-alpine",
        env_image_var="ASSESSMENT_RUNNER_NODE_IMAGE",
        compile_step="",
        default_entrypoint="node --test",
    ),
    "postgres-16": RuntimeAdapter(
        runtime_id="postgres-16",
        default_image="postgres:16-alpine",
        env_image_var="ASSESSMENT_RUNNER_POSTGRES_IMAGE",
        compile_step="",
        default_entrypoint="sh run_sql_tests.sh",
        tmpfs_size="128m",
    ),
    "java-21": RuntimeAdapter(
        runtime_id="java-21",
        default_image="eclipse-temurin:21-jdk-alpine",
        env_image_var="ASSESSMENT_RUNNER_JAVA_IMAGE",
        compile_step="javac -d /tmp/classes *.java",
        default_entrypoint="java -cp /tmp/classes TestMain",
        supports_compiled_binary=True,
        tmpfs_size="96m",
    ),
    "go-1.22": RuntimeAdapter(
        runtime_id="go-1.22",
        default_image="golang:1.22-alpine",
        env_image_var="ASSESSMENT_RUNNER_GO_IMAGE",
        compile_step="",
        default_entrypoint="GOCACHE=/tmp/go-cache GOPATH=/tmp/gopath go test -v ./...",
        tmpfs_size="128m",
    ),
    "cpp-17": RuntimeAdapter(
        runtime_id="cpp-17",
        default_image="gcc:13-bookworm",
        env_image_var="ASSESSMENT_RUNNER_CPP_IMAGE",
        compile_step="g++ -O2 -std=c++17 solution.cpp test_main.cpp -o /tmp/a.out",
        default_entrypoint="/tmp/a.out",
        supports_compiled_binary=True,
        tmpfs_size="96m",
    ),
    "rust-1.78": RuntimeAdapter(
        runtime_id="rust-1.78",
        default_image="rust:1.78-slim",
        env_image_var="ASSESSMENT_RUNNER_RUST_IMAGE",
        compile_step="rustc --edition 2021 --test main.rs -o /tmp/rust_tests",
        default_entrypoint="/tmp/rust_tests",
        supports_compiled_binary=True,
        tmpfs_size="128m",
    ),
}


def get_runtime_adapter(runtime_id: str) -> RuntimeAdapter:
    if runtime_id not in RUNTIME_ADAPTERS:
        raise ValueError(f"Unsupported runtime '{runtime_id}'. Supported: {sorted(RUNTIME_ADAPTERS)}")
    return RUNTIME_ADAPTERS[runtime_id]
