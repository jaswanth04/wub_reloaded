import asyncio
from typing import Dict, Any
from base_node import Node
from node_registry import NODE_REGISTRY

class Graph:
    def __init__(self, start_node: str):
        self.start_node = start_node
        
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the graph and return results"""
        # Create node instance
        node_info = NODE_REGISTRY.get(self.start_node)
        if not node_info:
            raise ValueError(f"No registered function found for node '{self.start_node}'")
            
        node = Node(self.start_node, node_info['agent'])
        result = await node(state)
        return result