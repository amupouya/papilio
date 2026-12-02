from dishka import FromDishka

from papilio.mcp.router import MCPRouter
from <<PKG>>.<<M>>.app.results import <<P>>Out
from <<PKG>>.<<M>>.interfaces import I<<P>>Service

tools = MCPRouter()


@tools.tool(name="<<TOOL_PREFIX>>_get")
async def get_by_id(
    id: int, service: FromDishka[I<<P>>Service]
) -> <<P>>Out:
    """Get a <<S>> by its identifier."""
    row = await service.get_by_id(id)
    return <<P>>Out.from_obj(row)
