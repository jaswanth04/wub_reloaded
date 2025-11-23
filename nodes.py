from typing import Dict, Any
from node_registry import register_node
from agents import letter_agent, number_agent, random_agent

@register_node("letter_node", agent=letter_agent)
async def letter_node_execute(state: Dict[str, Any], instance) -> Dict[str, Any]:
    max_value = state['max']
    alphabets = instance._agent(max_value)

    for alphabet in alphabets:
        await instance.stream_message(alphabet)

    state['alphabets'] = alphabets
    return state

@register_node("number_node", agent=number_agent)
async def number_node_execute(state: Dict[str, Any], instance) -> Dict[str, Any]:
    max_value = state['max']
    numbers = instance._agent(max_value)

    for num in numbers:
        await instance.stream_message(num)

    state['numbers'] = numbers
    return state

@register_node("random_int_node", agent=random_agent, 
               edges=[("letter_node", lambda state: state.get('random_number', 0) < state.get('deciding_number', 0)),
                      ("number_node", lambda state: state.get('random_number', 0) >= state.get('deciding_number', 0))])
async def random_int_node_execute(state: Dict[str, Any], instance) -> Dict[str, Any]:
    deciding_number = state['deciding_number']
    max_value = deciding_number if deciding_number else 26  # default value
    random_number = instance._agent(max_value)
    
    await instance.stream_message(random_number)
    
    state['max'] = random_number
    return state