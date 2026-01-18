import httpx
import asyncio
from typing import Any


async def test_api() -> None:
    async with httpx.AsyncClient(base_url="http://localhost:8001") as client:
        try:
            # Test list sessions
            resp = await client.get("/sessions")
            print(f"Sessions: {resp.status_code}")
            print(resp.json())

            # Test list configs
            resp = await client.get("/configs")
            print(f"Configs: {resp.status_code}")
            print(resp.json()[:5] if resp.status_code == 200 else "Error")

        except Exception as e:
            print(f"API Test failed: {e}")


if __name__ == "__main__":
    asyncio.run(test_api())
