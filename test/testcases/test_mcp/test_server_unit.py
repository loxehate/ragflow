#
#  Copyright 2026 The InfiniFlow Authors. All Rights Reserved.
#
#  Licensed under the Apache License, Version 2.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.
#
import asyncio
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

try:
    import httpx  # noqa: F401
except ModuleNotFoundError:
    httpx_stub = ModuleType("httpx")

    class _Timeout:
        def __init__(self, *_args, **_kwargs):
            pass

    class _AsyncClient:
        def __init__(self, *_args, **_kwargs):
            pass

        async def aclose(self):
            return None

    httpx_stub.Timeout = _Timeout
    httpx_stub.AsyncClient = _AsyncClient
    sys.modules["httpx"] = httpx_stub

try:
    import mcp.types  # noqa: F401
except ModuleNotFoundError:
    mcp_pkg = ModuleType("mcp")
    types_mod = ModuleType("mcp.types")
    lowlevel_mod = ModuleType("mcp.server.lowlevel")

    class _Tool:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    class _TextContent:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    class _ImageContent:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    class _EmbeddedResource:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    class _RequestContext:
        def __init__(self):
            self.lifespan_context = {}
            self.request = None

    class _Server:
        def __init__(self, *_args, **_kwargs):
            self.request_context = _RequestContext()

        def list_tools(self):
            def _decorator(func):
                return func

            return _decorator

        def call_tool(self):
            def _decorator(func):
                return func

            return _decorator

    types_mod.Tool = _Tool
    types_mod.TextContent = _TextContent
    types_mod.ImageContent = _ImageContent
    types_mod.EmbeddedResource = _EmbeddedResource
    lowlevel_mod.Server = _Server

    sys.modules["mcp"] = mcp_pkg
    sys.modules["mcp.types"] = types_mod
    sys.modules["mcp.server.lowlevel"] = lowlevel_mod

try:
    import click  # noqa: F401
except ModuleNotFoundError:
    click_mod = ModuleType("click")

    def _identity_decorator(*_args, **_kwargs):
        def _decorator(func):
            return func

        return _decorator

    class _Choice:
        def __init__(self, *_args, **_kwargs):
            pass

    click_mod.command = _identity_decorator
    click_mod.option = _identity_decorator
    click_mod.Choice = _Choice
    click_mod.UsageError = RuntimeError
    sys.modules["click"] = click_mod

try:
    from starlette.applications import Starlette  # noqa: F401
except ModuleNotFoundError:
    starlette_pkg = ModuleType("starlette")
    applications_mod = ModuleType("starlette.applications")
    middleware_mod = ModuleType("starlette.middleware")
    responses_mod = ModuleType("starlette.responses")
    routing_mod = ModuleType("starlette.routing")

    class _Starlette:
        def __init__(self, **_kwargs):
            pass

    class _Middleware:
        def __init__(self, *_args, **_kwargs):
            pass

    class _JSONResponse:
        def __init__(self, *_args, **_kwargs):
            pass

    class _Response:
        def __init__(self, *_args, **_kwargs):
            pass

    class _Mount:
        def __init__(self, *_args, **_kwargs):
            pass

    class _Route:
        def __init__(self, *_args, **_kwargs):
            pass

    applications_mod.Starlette = _Starlette
    middleware_mod.Middleware = _Middleware
    responses_mod.JSONResponse = _JSONResponse
    responses_mod.Response = _Response
    routing_mod.Mount = _Mount
    routing_mod.Route = _Route

    sys.modules["starlette"] = starlette_pkg
    sys.modules["starlette.applications"] = applications_mod
    sys.modules["starlette.middleware"] = middleware_mod
    sys.modules["starlette.responses"] = responses_mod
    sys.modules["starlette.routing"] = routing_mod

try:
    from strenum import StrEnum  # noqa: F401
except ModuleNotFoundError:
    strenum_mod = ModuleType("strenum")

    class _StrEnum(str):
        pass

    strenum_mod.StrEnum = _StrEnum
    sys.modules["strenum"] = strenum_mod

_SERVER_PATH = Path(__file__).resolve().parents[3] / "mcp" / "server" / "server.py"
_SERVER_SPEC = importlib.util.spec_from_file_location("ragflow_mcp_server_module", _SERVER_PATH)
server_mod = importlib.util.module_from_spec(_SERVER_SPEC)
_SERVER_SPEC.loader.exec_module(server_mod)


def _run(coro):
    return asyncio.run(coro)


def test_resolve_dataset_ids_supports_names_and_dedupes(monkeypatch):
    connector = server_mod.RAGFlowConnector("http://unit.test")

    async def _list_datasets_raw(**_kwargs):
        return [
            {"id": "ds-1", "name": "Product Docs", "description": "A"},
            {"id": "ds-2", "name": "Runbooks", "description": "B"},
        ]

    monkeypatch.setattr(connector, "list_datasets_raw", _list_datasets_raw)

    resolved = _run(
        connector.resolve_dataset_ids(
            api_key="token",
            dataset_ids=["ds-1"],
            dataset_names=["Runbooks", "Product Docs"],
        )
    )

    assert resolved == ["ds-1", "ds-2"]


def test_list_documents_supports_dataset_names_and_document_name_filter(monkeypatch):
    connector = server_mod.RAGFlowConnector("http://unit.test")

    async def _resolve_dataset_ids(**_kwargs):
        return ["ds-1"]

    async def _get_document_metadata_cache(dataset_ids, **_kwargs):
        assert dataset_ids == ["ds-1"]
        return (
            {
                "doc-1": {"document_id": "doc-1", "name": "Install Guide", "dataset_id": "ds-1", "meta_fields": {}},
                "doc-2": {"document_id": "doc-2", "name": "FAQ", "dataset_id": "ds-1", "meta_fields": {}},
            },
            {"ds-1": {"name": "Product Docs", "description": "Knowledge base"}},
        )

    monkeypatch.setattr(connector, "resolve_dataset_ids", _resolve_dataset_ids)
    monkeypatch.setattr(connector, "_get_document_metadata_cache", _get_document_metadata_cache)

    documents = _run(
        connector.list_documents(
            api_key="token",
            dataset_names=["Product Docs"],
            document_names=["Install Guide"],
        )
    )

    assert documents == [
        {
            "document_id": "doc-1",
            "name": "Install Guide",
            "dataset_id": "ds-1",
            "meta_fields": {},
            "dataset_name": "Product Docs",
            "dataset_description": "Knowledge base",
        }
    ]


def test_call_tool_list_datasets_returns_structured_payload(monkeypatch):
    connector = server_mod.RAGFlowConnector("http://unit.test")

    async def _list_datasets_raw(**_kwargs):
        return [{"id": "ds-1", "name": "Product Docs", "description": "Knowledge base"}]

    monkeypatch.setattr(connector, "list_datasets_raw", _list_datasets_raw)

    response = _run(server_mod.call_tool.__wrapped__("ragflow_list_datasets", {}, connector=connector, api_key="token"))

    payload = json.loads(response[0].text)
    assert payload == {
        "datasets": [{"id": "ds-1", "name": "Product Docs", "description": "Knowledge base"}],
        "total": 1,
    }


def test_call_tool_retrieval_resolves_names_before_query(monkeypatch):
    connector = server_mod.RAGFlowConnector("http://unit.test")

    async def _resolve_dataset_ids(**_kwargs):
        return ["ds-1"]

    async def _resolve_document_ids(**_kwargs):
        return ["doc-9"]

    async def _retrieval(**kwargs):
        assert kwargs["dataset_ids"] == ["ds-1"]
        assert kwargs["document_ids"] == ["doc-9"]
        assert kwargs["question"] == "how to deploy"
        return [server_mod.types.TextContent(type="text", text="ok")]

    monkeypatch.setattr(connector, "resolve_dataset_ids", _resolve_dataset_ids)
    monkeypatch.setattr(connector, "resolve_document_ids", _resolve_document_ids)
    monkeypatch.setattr(connector, "retrieval", _retrieval)

    response = _run(
        server_mod.call_tool.__wrapped__(
            "ragflow_retrieval",
            {
                "dataset_names": ["Product Docs"],
                "document_names": ["Deploy Guide"],
                "question": "how to deploy",
            },
            connector=connector,
            api_key="token",
        )
    )

    assert response[0].text == "ok"
