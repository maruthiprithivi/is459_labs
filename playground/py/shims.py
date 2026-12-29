"""Stand-ins that let the Week 7 lab files run with no server.

sim/kafka.py is a FastAPI router and labs/lesson07/minikafka.py talks to it with
`requests`. A browser tab has neither. These small modules provide only the parts
those two files use, so both lab files run unchanged, with the HTTP hop replaced
by a direct function call. Bodies still go through JSON, as they do over HTTP.
"""
import inspect
import json as jsonlib
import re
import sys
import types
import typing
from urllib.parse import urlsplit


class HTTPException(Exception):
    def __init__(self, status_code, detail=None):
        super().__init__(detail)
        self.status_code, self.detail = status_code, detail


class APIRouter:
    def __init__(self, prefix="", **_):
        self.prefix, self.routes = prefix, []

    def _add(self, method, path):
        pattern = re.compile("^" + re.sub(r"{(\w+)}", r"(?P<\1>[^/]+)", self.prefix + path) + "$")

        def register(fn):
            self.routes.append((method, pattern, fn))
            return fn
        return register

    def get(self, path, **_):
        return self._add("GET", path)

    def post(self, path, **_):
        return self._add("POST", path)


def _convert(value, want, where):
    """The part of pydantic's type checking these models need."""
    origin, args = typing.get_origin(want), typing.get_args(want)
    if origin in (typing.Union, types.UnionType):
        for option in args:
            if option is type(None) and value is None:
                return None
            if isinstance(option, type) and isinstance(value, option) and not isinstance(value, bool):
                return value
        names = " or ".join("None" if a is type(None) else a.__name__ for a in args)
        raise HTTPException(422, f"{where} should be {names}, but it is {type(value).__name__}: {value!r}")
    if origin is list:
        if not isinstance(value, list):
            raise HTTPException(422, f"{where} should be a list")
        return [_convert(v, args[0], where) for v in value]
    if isinstance(want, type) and issubclass(want, BaseModel):
        return want(**value)
    if want is int:
        try:
            if isinstance(value, float) and value != int(value):
                raise ValueError
            return int(value)
        except (TypeError, ValueError):
            raise HTTPException(422, f"{where} should be a whole number, but it is {value!r}") from None
    if want is str and not isinstance(value, str):
        raise HTTPException(422, f"{where} should be text, but it is {type(value).__name__}: {value!r}")
    return value


class BaseModel:
    def __init__(self, **data):
        for name, want in typing.get_type_hints(type(self)).items():
            if name in data:
                setattr(self, name, _convert(data[name], want, name))
            elif not hasattr(type(self), name):
                raise HTTPException(422, f"{name} is required")


class Response:
    def __init__(self, status_code, body):
        self.status_code, self.text = status_code, jsonlib.dumps(body)

    def json(self):
        return jsonlib.loads(self.text)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.json().get("detail"))


def _call(method, url, body=None, params=None):
    from sim.kafka import router
    path = urlsplit(url).path
    for verb, pattern, fn in router.routes:
        found = pattern.match(path)
        if verb != method or not found:
            continue
        given = {**(params or {}), **found.groupdict()}
        kwargs = {}
        try:
            for name, p in inspect.signature(fn).parameters.items():
                if isinstance(p.annotation, type) and issubclass(p.annotation, BaseModel):
                    kwargs[name] = p.annotation(**jsonlib.loads(jsonlib.dumps(body or {})))
                elif name in given:
                    kwargs[name] = _convert(given[name], p.annotation, name)
            return Response(200, fn(**kwargs))
        except HTTPException as e:
            return Response(e.status_code, {"detail": e.detail})
    return Response(404, {"detail": f"Not Found: {path}"})


def install():
    fastapi, pydantic, requests = (types.ModuleType(n) for n in ("fastapi", "pydantic", "requests"))
    fastapi.APIRouter, fastapi.HTTPException = APIRouter, HTTPException
    pydantic.BaseModel = BaseModel
    requests.post = lambda url, json=None, timeout=None: _call("POST", url, body=json)
    requests.get = lambda url, params=None, timeout=None: _call("GET", url, params=params)
    sys.modules.update(fastapi=fastapi, pydantic=pydantic, requests=requests)
    # Newer versions of the lab client import the "run this step first" helper. The exercises never show it.
    needs = types.ModuleType("labs.needs")
    needs.how_to_run = needs.need = lambda *args, **kwargs: ""
    sys.modules["labs.needs"] = needs
