import asyncio
from time import perf_counter
import uuid
from typing import Dict, Any
from node_registry import NODE_REGISTRY
import logging

class NodeAgentLogger:
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - [ID: %(state_id)s] - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)

    def info(self, msg: str, node_instance):
        """Log message with ID automatically picked from node instance"""
        state_id = getattr(node_instance, 'current_id', 'unknown')
        self.logger.info(msg, extra={'state_id': state_id})

    def error(self, msg: str, node_instance):
        """Log error with ID automatically picked from node instance"""
        state_id = getattr(node_instance, 'current_id', 'unknown')
        self.logger.error(msg, extra={'state_id': state_id})

class Node:
    def __init__(self, name: str, agent=None):
        self._name = name
        self._agent = agent
        self._queue = None
        self.logger = NodeAgentLogger(name)
        self.current_id = None

    def set_queue(self, queue: asyncio.Queue):
        self._queue = queue

    async def stream_message(self, value):
        if self._queue:
            await self._queue.put({"value": value})

    async def __call__(self, state: Dict[str, Any]) -> Dict[str, Any]:
        # Generate and store ID
        state['id'] = str(uuid.uuid4())
        self.current_id = state['id']
        
        self.logger.info("Node execution started", self)
        start = perf_counter()

        node_info = NODE_REGISTRY.get(self._name)
        if not node_info:
            self.logger.error(f"No registered function found for node '{self._name}'", self)
            raise ValueError(f"No registered function found for node '{self._name}'")

        execute_func = node_info['function']
        updated_state = await execute_func(state, self)
        
        self.logger.info("Node execution completed", self)
        return updated_state