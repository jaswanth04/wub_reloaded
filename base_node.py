import asyncio
from typing import Any, Callable, Self, Protocol
import logging
from agents import BaseAgent
from collections.abc import Mapping, Awaitable, Hashable
from dataclasses import dataclass

type QueueItem = dict[str, Any]


class Node[State: Mapping[str, Any]]:
    def __init__(self, name: str,  
                 func: Callable[[State, Self], Awaitable[State]], 
                max_fanout_edges: int,
                 agent: BaseAgent | None = None,
                 ):
        self.name = name
        self.agent = agent
        self._queue = None
        self.logger = NodeLogger(name, self)
        self._func = func
        self.current_id = "unknown"
        self.max_fanout_edges = max_fanout_edges


    def set_queue(self, queue: asyncio.Queue[QueueItem]):
        self._queue = queue

    async def stream_message(self, value: QueueItem):
        if self._queue:
            await self._queue.put({"value": value})

    async def __call__(self, state: State) -> State:
        # Generate and store ID


        self.current_id = state['id']
        
        self.logger.info("Node execution started")

        updated_state = await self._func(state, self)
        
        self.logger.info("Node execution completed")
        return updated_state

class NodeLogger[State: Mapping[str, Any]]:
    def __init__(self, name: str, node_instance: Node[State]):
        self.logger = logging.getLogger(name)
        self.node_instance = node_instance
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - [ID: %(state_id)s] - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)

    def info(self, msg: str) -> None:
        """Log message with ID automatically picked from node instance"""
        self.logger.info(msg, extra={'state_id': self.node_instance.current_id})

    def error(self, msg: str) -> None:
        """Log error with ID automatically picked from node instance"""
        self.logger.error(msg, extra={'state_id': self.node_instance.current_id})


END = "__end__"

NextTargets = tuple[str, ...]   # empty tuple == stop (END)


class Edge[State: Mapping[str, Any]](Protocol):
    @property
    def name(self) -> str: ...

    @property
    def possible_targets(self) -> NextTargets: ...

    def resolve(self, state: State) -> NextTargets: ...


@dataclass(frozen=True)
class StaticEdge[State: Mapping[str, Any]]:
    name: str
    target: str | tuple[str, ...]

    @property
    def possible_targets(self) -> NextTargets:
        return self._flatten()

    def resolve(self, state: State) -> NextTargets:
        return self._flatten()

    def _flatten(self) -> NextTargets:
        candidates = self.target if isinstance(self.target, tuple) else (self.target,)
        return tuple(t for t in candidates if t != END)


@dataclass(frozen=True)
class ConditionalEdge[State: Mapping[str, Any]]:
    name: str
    router: Callable[[State], Hashable]             # state -> route
    routes: dict[Hashable, str | tuple[str, ...]]   # route -> target(s), or END

    @property
    def possible_targets(self) -> NextTargets:
        targets: list[str] = []
        for target in self.routes.values():
            candidates = (target,) if isinstance(target, str) else target
            targets.extend(t for t in candidates if t != END)
        return tuple(targets)

    def resolve(self, state: State) -> NextTargets:
        route = self.router(state)
        if route not in self.routes:
            raise KeyError(f"edge {self.name!r}: router returned unknown route {route!r}")
        target = self.routes[route]
        candidates = (target,) if isinstance(target, str) else target
        return tuple(t for t in candidates if t != END)  # () == stop