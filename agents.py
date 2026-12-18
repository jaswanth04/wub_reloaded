# In agents.py, you can create a base agent class:
class BaseAgent:
    def __init__(self):
        ...

# Then modify existing agents to inherit from BaseAgent:
class LetterAgent(BaseAgent):
    def __call__(self, max_value: int):
        result = [chr(ord('A') + i) for i in range(max_value)]
        print(f"Generated {len(result)} letters")
        return result

class NumberAgent(BaseAgent):
    def __call__(self, max_value: int):
        result = list(range(max_value))
        print(f"Generated {len(result)} numbers")
        return result

class RandomIntGeneratorAgent(BaseAgent):
    def __call__(self, max_value: int = 26):
        import random
        result = random.randint(0, max_value - 1)
        print(f"Generated random number: {result}")
        return result