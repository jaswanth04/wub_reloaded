
from graph import get_state_difference, map_keys_per_conflict, get_state_value_combinations
import copy
from typing import Callable

sum_reducer: Callable[[list[int]], int] = lambda x: sum(x)

reducers = {
    'b': sum_reducer,
    'e': sum_reducer,
    'c': sum_reducer
}


def test_state_difference():
    state = {
        "a": 1,
        "b": 2,
        "c": 3,
        "d": 4
    }

    updated_state = {
        "a": 1,
        "b": 3,
        "c": 3,
        "d": 4,
        "e": 6
                }

    state_difference = get_state_difference(state=state,
                                            updated_state=updated_state)

    print(state_difference)

    modified = state_difference['modified']
    common = state_difference['common']
    added = state_difference['added']

    assert modified == {'b'}
    assert common == {'a', 'c', 'd'}
    assert added == {'e'}


def test_multiple_state_differences():
    state = {
            "a": 1,
            "b": 2,
            "c": 3,
            "d": 4
        }
    
    updated_state = {
        "a": 1,
        "b": 3,
        "c": 3,
        "d": 4,
        "e": 6
                }

    another_updated_state = {
        "a": 1,
        "b": 3,
        "c": 4,
        "d": 4,
        "e": 7,
        "g": 9

    }

    one_more_updated_state = {
        "a": 1,
                    "b": 2,
                    "c": 4,
                    "d": 4,
                    "f": 7
    }

    state_difference = get_state_difference(state, updated_state)
    another_state_difference = get_state_difference(state, another_updated_state)
    one_more_state_difference = get_state_difference(state, one_more_updated_state)

    print(state_difference)
    print(another_state_difference)

    print("Type of state difference modified: ", type(state_difference['modified']))

    updated_states = [updated_state, another_updated_state, one_more_updated_state]
    write_diffs = [state_difference, another_state_difference, one_more_state_difference]

    conflict_map = map_keys_per_conflict([
        diff['modified'] | diff['added'] for diff in write_diffs
    ])

    non_conflicted_combinations = get_state_value_combinations(conflict_map['non_conflicted'], updated_states) # type: ignore
    conflicted_combinations = get_state_value_combinations(conflict_map['conflicted'], updated_states) # type: ignore

    print(conflicted_combinations)
    print(non_conflicted_combinations)

    assert conflicted_combinations == {'b': [3, 3, 2], 'c': [3, 4, 4], 'e': [6, 7]}
    assert non_conflicted_combinations == {'f': [7], 'g': [9]}

    for _, value in non_conflicted_combinations.items():
        assert len(value) == 1

    merged = copy.deepcopy(state)
    
    # In the above all the common is something that has not been added or modified
    # Hence they stay unchanged, which can be obtained by taking deep copy of the initial state

    # For non-conflicted it is easy as the length will be 1 and we can always take the first item and keep in it merged
    
    for k, v in non_conflicted_combinations.items():
        merged[k] = v.pop()

    # for conflicted values run throught the reducer and add it to the merged dict
    for k, v in conflicted_combinations.items():
        merged[k] = reducers[k](v)

    print(merged)

