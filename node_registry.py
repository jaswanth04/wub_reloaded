from typing import Dict, Callable, Any, List, Optional, Tuple
from abc import ABC

# Global registry for node functions with edge definitions
NODE_REGISTRY: Dict[str, Dict] = {}

def register_node(name: str, agent=None, edges: List[Tuple[str, Callable]] = None):
    """Decorator to register a function as a node's execute logic with its agent and edges."""
    def decorator(func: Callable[[Dict, Any], Dict]):
        NODE_REGISTRY[name] = {
            'function': func,
            'agent': agent,
            'edges': edges or []
        }
        return func
    return decorator