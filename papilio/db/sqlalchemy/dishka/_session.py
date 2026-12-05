from collections.abc import Awaitable, Callable
from functools import wraps
from inspect import BoundArguments, Parameter, iscoroutinefunction, signature
from typing import Concatenate, get_type_hints

from ..engine import AsyncSession
from ..transactions import use_session
from ._handler import SessionHandler
from ._native import NoFactoryError, default_parse_dependency


def session[Instance: SessionHandler, Result](
    method: Callable[Concatenate[Instance, ...], Awaitable[Result]],
    /,
) -> Callable[Concatenate[Instance, ...], Awaitable[Result]]:
    """Resolve the method's FromDishka parameters in one request scope."""
    if not iscoroutinefunction(method):
        raise TypeError("A session-scoped method must be async.")

    original = signature(method)
    parameters = tuple(original.parameters.values())
    if not parameters or parameters[0].kind not in (
        Parameter.POSITIONAL_ONLY,
        Parameter.POSITIONAL_OR_KEYWORD,
    ):
        raise TypeError("A session-scoped method requires a positional receiver.")

    hints = get_type_hints(method, include_extras=True)
    dependencies = {
        parameter.name: key
        for parameter in parameters
        if (
            key := default_parse_dependency(
                parameter, hints.get(parameter.name, parameter.annotation)
            )
        )
        is not None
    }
    if parameters[0].name in dependencies or any(
        original.parameters[name].kind
        in (Parameter.VAR_POSITIONAL, Parameter.VAR_KEYWORD)
        for name in dependencies
    ):
        raise TypeError("Use FromDishka on named parameters after the receiver.")

    caller = original.replace(
        parameters=[
            parameter for parameter in parameters if parameter.name not in dependencies
        ]
    )

    @wraps(method)
    async def invoke(instance: Instance, /, *args: object, **kwargs: object) -> Result:
        if dependencies.keys() & kwargs.keys():
            raise TypeError("Pass injected dependencies through Dishka.")
        bound = caller.bind(instance, *args, **kwargs)
        bound.apply_defaults()

        async with instance.session_request() as request:
            for name, dependency in dependencies.items():
                bound.arguments[name] = await request.get(
                    dependency.type_hint, component=dependency.component
                )
            complete = BoundArguments(original, bound.arguments)

            try:
                db = await request.get(AsyncSession)
            except NoFactoryError as error:
                if error.requested.type_hint is not AsyncSession or error.path:
                    raise
                db = None

            with use_session(db):
                return await method(*complete.args, **complete.kwargs)

    invoke.__dict__["__signature__"] = caller
    invoke.__annotations__ = {
        name: hint for name, hint in hints.items() if name not in dependencies
    }
    return invoke
