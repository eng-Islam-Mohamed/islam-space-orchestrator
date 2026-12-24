"""Connect plain functions to addresses of the local dashboard."""

from datetime import date
import inspect
import json
from pathlib import PurePath
from typing import get_type_hints

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from .checked import Invalid, Model, convert


def plain(value):
    if isinstance(value, (PurePath, date)):
        return str(value) if isinstance(value, PurePath) else value.isoformat()
    if isinstance(value, (set, frozenset)):
        return list(value)
    raise TypeError(f"{type(value).__name__} cannot be sent as JSON")


class JSONResponse(Response):
    media_type = "application/json"

    def render(self, content) -> bytes:
        return json.dumps(content, ensure_ascii=False, allow_nan=False, separators=(",", ":"), default=plain).encode()


async def body(request: Request):
    # A page on another site cannot send this content type without asking first.
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        raise Invalid(("body",), "Send JSON.")
    try:
        return json.loads(await request.body())
    except (ValueError, RecursionError):
        raise Invalid(("body",), "This is not valid JSON.") from None


class LocalApp(Starlette):
    """A function's parameters say what it needs: a part of the address, a query value, a JSON body or the request."""

    def __init__(self):
        super().__init__()
        self.add_exception_handler(HTTPException, self.refused)
        self.add_exception_handler(Invalid, self.invalid)

    async def refused(self, request, error):
        return JSONResponse({"detail": error.detail}, error.status_code, headers=error.headers)

    async def invalid(self, request, error):
        return JSONResponse({"detail": [{"loc": error.loc, "msg": error.message}]}, 422)

    def middleware(self, kind):
        def add(work):
            self.add_middleware(BaseHTTPMiddleware, dispatch=work)
            return work
        return add

    def exception_handler(self, kind):
        def add(work):
            self.add_exception_handler(kind, work)
            return work
        return add

    def api_route(self, path, methods, status_code=200):
        def add(work):
            hints, parameters = get_type_hints(work), inspect.signature(work).parameters

            async def answer(request: Request):
                values = {}
                for name, parameter in parameters.items():
                    kind = hints.get(name, str)
                    if kind is Request:
                        values[name] = request
                    elif name in request.path_params:
                        values[name] = request.path_params[name]
                    elif kind is dict or isinstance(kind, type) and issubclass(kind, Model):
                        values[name] = convert(kind, await body(request), False, ("body",))
                    elif name in request.query_params:
                        values[name] = convert(kind, request.query_params[name], False, ("query", name))
                    elif parameter.default is not parameter.empty:
                        values[name] = parameter.default
                    else:
                        raise Invalid(("query", name), "This value is required.")
                result = await run_in_threadpool(work, **values)
                return result if isinstance(result, Response) else JSONResponse(result, status_code)

            self.add_route(path, answer, methods=methods, name=work.__name__)
            return work
        return add

    def get(self, path):
        return self.api_route(path, ["GET"])

    def post(self, path, status_code=200):
        return self.api_route(path, ["POST"], status_code)

    def put(self, path):
        return self.api_route(path, ["PUT"])
