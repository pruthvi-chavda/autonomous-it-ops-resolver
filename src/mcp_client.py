import asyncio
from fastmcp import Client
from src.config import MCP_URL



async def _check_server_health_async(server_id: str) -> dict:
    async with Client(MCP_URL) as client:
        result = await client.call_tool("check_server_health", {"server_id": server_id})
        return result.data


def check_server_health_sync(server_id: str) -> dict:
    """Fetch live CPU, memory, and status telemetry for a given server_id."""
    return asyncio.run(_check_server_health_async(server_id))


if __name__ == "__main__":
    async def test():
        async with Client(MCP_URL) as client:
            tools = await client.list_tools()
            print("Available tools:", [t.name for t in tools])
            result = await client.call_tool(
                "check_server_health", {"server_id": "srv-staging-api-02"}
            )
            print("Result:", result.data)

    asyncio.run(test())