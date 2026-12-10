from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.middleware import Middleware


class RejectUnknownArguments(Middleware):
    """FastMCP drops undeclared tool arguments silently. For write tools that turns a
    mistyped or unsupported argument into an action with different semantics than requested."""

    async def on_call_tool(self, context, call_next):
        arguments = context.message.arguments or {}
        tool = await context.fastmcp_context.fastmcp.get_tool(context.message.name)
        unknown = sorted(set(arguments) - set(tool.parameters.get("properties", {})))
        if unknown:
            raise ToolError(f"Unknown argument(s) for tool '{tool.name}': {', '.join(unknown)}")
        return await call_next(context)


app = FastMCP("mcp-apache-airflow")
app.add_middleware(RejectUnknownArguments())
