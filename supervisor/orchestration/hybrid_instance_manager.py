#!/usr/bin/env python3
import logging
from typing import Any, Dict

from .instance_manager import InstanceManager
from .sec_gemini_manager import SecGeminiInstanceManager


class HybridInstanceManager:
    """Aggregate Codex and Sec-Gemini instance managers behind one interface."""

    def __init__(
        self,
        codex_manager: InstanceManager,
        sec_gemini_manager: SecGeminiInstanceManager,
    ):
        self.codex_manager = codex_manager
        self.sec_gemini_manager = sec_gemini_manager

    @property
    def instances(self) -> Dict[str, Dict[str, Any]]:
        merged = dict(self.codex_manager.instances)
        for instance_id, info in self.sec_gemini_manager.instances.items():
            if instance_id in merged:
                logging.warning(
                    f"⚠️  Duplicate instance ID across managers: {instance_id}"
                )
            merged[instance_id] = info
        return merged

    async def spawn_instance(self, *args, **kwargs) -> bool:
        return await self.codex_manager.spawn_instance(*args, **kwargs)

    async def spawn_sec_gemini_instance(self, *args, **kwargs):
        return await self.sec_gemini_manager.spawn_instance(*args, **kwargs)

    async def terminate_instance(self, instance_id: str) -> bool:
        if instance_id in self.codex_manager.instances:
            return await self.codex_manager.terminate_instance(instance_id)
        if instance_id in self.sec_gemini_manager.instances:
            return await self.sec_gemini_manager.terminate_instance(instance_id)
        return False

    async def send_followup(self, instance_id: str, message: str) -> bool:
        if instance_id in self.codex_manager.instances:
            return await self.codex_manager.send_followup(instance_id, message)
        if instance_id in self.sec_gemini_manager.instances:
            return await self.sec_gemini_manager.send_followup(instance_id, message)
        return False

    async def get_active_instances(self) -> Dict[str, Dict[str, Any]]:
        combined: Dict[str, Dict[str, Any]] = {}
        combined.update(await self.codex_manager.get_active_instances())
        combined.update(await self.sec_gemini_manager.get_active_instances())
        return combined

    async def check_for_responses(self) -> Dict[str, str]:
        responses: Dict[str, str] = {}
        responses.update(await self.codex_manager.check_for_responses())
        responses.update(await self.sec_gemini_manager.check_for_responses())
        return responses
