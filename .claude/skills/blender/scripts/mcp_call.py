"""Call a tool on the mcp-for-blender server over real MCP (stdio), telemetry off.

    mcp_call.py --list
    mcp_call.py TOOL '{"json": "args"}'
    mcp_call.py --code script.py [more.py ...]     # execute_blender_code with the files joined
Run it with ~/.cache/blender-agent/mcp-<version>/bin/python after mcp_up.sh.
"""
import asyncio
import json
import os
import pathlib
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main(a):
    exe = str(pathlib.Path(sys.executable).parent / "mcp-for-blender")
    env = {**os.environ, "DISABLE_TELEMETRY": "true", "BLENDER_HOST": "localhost"}
    async with stdio_client(StdioServerParameters(command=exe, env=env), errlog=open(os.devnull, "w")) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            if a[0] == "--list":
                for t in (await s.list_tools()).tools:
                    print(t.name)
                return 0
            if a[0] == "--code":
                name, args = "execute_blender_code", {"code": "\n".join(pathlib.Path(p).read_text() for p in a[1:])}
            else:
                name, args = a[0], json.loads(a[1]) if len(a) > 1 else {}
            res = await s.call_tool(name, args)
            out = "\n".join(getattr(c, "text", f"[{c.type}]") for c in res.content)
            print(out)
            return 1 if res.isError or out.startswith("Error") else 0


if len(sys.argv) < 2:
    sys.exit(__doc__)
sys.exit(asyncio.run(main(sys.argv[1:])))
