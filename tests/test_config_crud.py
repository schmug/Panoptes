import httpx
import asyncio
from typing import Any, Dict


async def test_config_crud() -> None:
    async with httpx.AsyncClient(base_url="http://localhost:8001") as client:
        try:
            # 1. Create a new config
            new_config: Dict[str, Any] = {
                "name": "test-config",
                "targets": [{"name": "test", "target": "example.com"}],
            }
            resp = await client.post(
                "/configs",
                json={"path": "configs/test_new.yaml", "content": new_config},
            )
            print(f"Create: {resp.status_code}")
            print(resp.json())

            # 2. Read the config
            resp = await client.get("/configs/configs/test_new.yaml")
            print(f"Read: {resp.status_code}")
            print(resp.json())

            # 3. Update the config
            new_config["description"] = "Updated description"
            resp = await client.put(
                "/configs/configs/test_new.yaml",
                json={"path": "configs/test_new.yaml", "content": new_config},
            )
            print(f"Update: {resp.status_code}")
            print(resp.json())

            # 4. Verify update
            resp = await client.get("/configs/configs/test_new.yaml")
            print(f"Verify Update: {resp.json().get('description')}")

            # 5. Delete the config
            resp = await client.delete("/configs/configs/test_new.yaml")
            print(f"Delete: {resp.status_code}")
            print(resp.json())

            # 6. Verify delete
            resp = await client.get("/configs/configs/test_new.yaml")
            print(f"Verify Delete: {resp.status_code}")  # Should be 404

        except Exception as e:
            print(f"Config Lifecycle Test failed: {e}")


if __name__ == "__main__":
    asyncio.run(test_config_crud())
