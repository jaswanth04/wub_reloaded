import copy
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, Callable, cast
# import uuid

from base_node import Node, Edge, ConditionalEdge, END

Reducer = Callable[..., Any]


@dataclass
class RunConfig:
    max_steps: int = 20


class MissingReducerError(KeyError):
    """Two or more nodes wrote the same key in one pass, but no reducer exists."""


@dataclass
class NodeEntry[StateT: Mapping[str, Any]]:
    name: str
    node: Node[StateT]
    _edges: dict[str, Edge[StateT]] = field(default_factory=dict[str, Edge[StateT]])
    _conditional_edge_present: bool = False

    @property
    def edges(self) -> Iterable[Edge[StateT]]:
        return self._edges.values()

    def get_edge(self, edge_name: str) -> Edge[StateT] | None:
        return self._edges.get(edge_name)

    def update_edge(self, edge: Edge[StateT]) -> None:
        if isinstance(edge, ConditionalEdge):
            if self._conditional_edge_present:
                raise ValueError(f"Node {self.name} can have only one conditional edge")
            self._conditional_edge_present = True

        if edge.name in self._edges:
            raise ValueError(f"Node {self.name} already has an edge named {edge.name!r}")

        current_fanout = sum(len(e.possible_targets) for e in self._edges.values())
        if current_fanout + len(edge.possible_targets) > self.node.max_fanout_edges:
            raise ValueError(
                f"Node {self.name} fan-out would exceed {self.node.max_fanout_edges} "
                f"(has {current_fanout})"
            )

        self._edges[edge.name] = edge


def get_state_difference(
    state: Mapping[str, Any], updated_state: Mapping[str, Any]
) -> dict[str, set[str]]:
    keys_a = set(state.keys())
    keys_b = set(updated_state.keys())
    added = keys_b - keys_a
    shared = keys_a & keys_b
    modified = {k for k in shared if state[k] != updated_state[k]}
    common = shared - modified
    return {"added": added, "common": common, "modified": modified}


def map_keys_per_conflict(mappings: Iterable[set[str]]) -> dict[str, set[str]]:
    key_counts = Counter(item for m in mappings for item in m)
    conflicted = {k for k, cnt in key_counts.items() if cnt > 1}
    non_conflicted = set(key_counts) - conflicted
    return {"conflicted": conflicted, "non_conflicted": non_conflicted}


def get_state_value_combinations(
    diff_keys: set[str], updated_states: Iterable[Mapping[str, Any]]
) -> dict[str, list[Any]]:
    return {k: [us[k] for us in updated_states if k in us] for k in diff_keys}


@dataclass
class CompiledStateGraph[StateT: Mapping[str, Any]]:
    node_registry: dict[str, NodeEntry[StateT]]
    start_node: str
    reducers: dict[str, Reducer] = field(default_factory=dict[str, Reducer])
    max_steps: int = 20

    async def _run_node(
        self, nodes: Iterable[Node[StateT]], state: StateT
    ) -> StateT:
        updated_states: list[StateT] = []

        for node in nodes:
            state_copy = copy.deepcopy(state)
            updated_state = await node(state=state_copy)
            updated_states.append(updated_state)

        write_diffs = [get_state_difference(state, us) for us in updated_states]
        conflict_map = map_keys_per_conflict(
            [diff["modified"] | diff["added"] for diff in write_diffs]
        )

        for key in conflict_map["conflicted"]:
            if key not in self.reducers:
                raise MissingReducerError(
                    f"State key {key!r} was modified by multiple nodes in a single pass, "
                    f"but no reducer is registered for it. Register one with "
                    f"StateGraph.add_reducer({key!r}, reducer) before compile()."
                )

        # merged is deliberately a concrete dict — Mapping is read-only,
        # and the merge needs to write. cast() back to StateT at the end.
        merged: dict[str, Any] = copy.deepcopy(dict(state))

        non_conflicted = get_state_value_combinations(
            conflict_map["non_conflicted"], updated_states
        )
        for k, vs in non_conflicted.items():
            merged[k] = vs.pop()

        conflicted = get_state_value_combinations(
            conflict_map["conflicted"], updated_states
        )
        for k, vs in conflicted.items():
            merged[k] = self.reducers[k](vs)

        return cast(StateT, merged)

    # def _inject_run_id(self, state: StateT) -> StateT:
    #     if "id" in state:
    #         return state
    #     return cast(StateT, {**state, "id": str(uuid.uuid4())})


    async def run(self, state: StateT) -> StateT:
        return await self._run_frontier((self.start_node,), state, 0)

    async def _run_frontier(
        self, frontier: tuple[str, ...], state: StateT, step: int
    ) -> StateT:
        if not frontier:
            return state

        if step >= self.max_steps:
            raise RuntimeError(
                f"StateGraph did not terminate after {self.max_steps} super-steps "
                f"(last frontier: {frontier!r}). Likely a cycle — add an edge "
                f"leading to END, or raise max_steps."
            )

        nodes = [self.node_registry[name].node for name in frontier]
        merged = await self._run_node(nodes, state)
        next_frontier = self._resolve_next(frontier, merged)
        return await self._run_frontier(next_frontier, merged, step + 1)

    def _resolve_next(
        self, frontier: tuple[str, ...], state: StateT
    ) -> tuple[str, ...]:
        next_nodes: list[str] = []
        seen: set[str] = set()

        for name in frontier:
            for edge in self.node_registry[name].edges:
                for target in edge.resolve(state):
                    if target == END or target in seen:
                        continue
                    seen.add(target)
                    next_nodes.append(target)

        return tuple(next_nodes)


class StateGraph[StateT: Mapping[str, Any]]:
    def __init__(self, name: str) -> None:
        self.name = name
        self._start_node: str | None = None
        self._node_entry_registry: dict[str, NodeEntry[StateT]] = {}
        self._reducers: dict[str, Reducer] = {}
        self._run_config = RunConfig()

    def add_node(self, node: Node[StateT]) -> None:
        node_entry = NodeEntry(name=node.name, node=node)
        self._node_entry_registry[node.name] = node_entry

    def add_edge(self, source: str, edge: Edge[StateT]) -> None:
        if source not in self._node_entry_registry:
            raise ValueError("Source Node is not yet registered, please register the node first")

        for target in edge.possible_targets:
            if target not in self._node_entry_registry:
                raise ValueError("Target node of Edge is not yet registered")

        node_entry = self._node_entry_registry[source]
        node_entry.update_edge(edge)

    def add_reducer(self, state_key: str, reducer: Reducer) -> None:
        if state_key in self._reducers:
            raise ValueError(f"A reducer for State key {state_key!r} is already registered")
        self._reducers[state_key] = reducer

    def set_start_node(self, node: str) -> None:
        self._start_node = node

    def set_run_config(self, config: RunConfig) -> None:
        self._run_config = config

    def _check_for_empty(self) -> None:
        if self._start_node is None:
            raise ValueError("Start Node is Empty")
        if self._node_entry_registry == {}:
            raise ValueError("Nodes and Edges are empty")

    def compile(self) -> CompiledStateGraph[StateT]:
        self._check_for_empty()
        node = self._start_node
        assert node is not None
        return CompiledStateGraph(
            node_registry=self._node_entry_registry,
            start_node=node,
            reducers=self._reducers,
            max_steps=self._run_config.max_steps,
        )