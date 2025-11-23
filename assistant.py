import asyncio
from typing import Dict, Any
import importlib
from graph import Graph



def register_all_nodes():
    """Import all node modules to trigger registration"""
    node_modules = ['nodes']  # Add all your node module names here
    for module_name in node_modules:
        importlib.import_module(module_name)

class Assistant:
    def __init__(self, start_node: str):
        self.start_node = start_node
        self.queue = asyncio.Queue()
        register_all_nodes()
        
    async def execute(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the graph and return results"""
        graph = Graph(start_node=self.start_node)
        updated_state = await graph.execute(state)
            
        return updated_state