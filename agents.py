# In agents.py, you can create a base agent class:
class BaseAgent:
    def __init__(self):
        self._node_logger_callback = None
    
    def set_logger_callback(self, callback):
        """Set the logger callback provided by the Node"""
        self._node_logger_callback = callback
    
    def log_message(self, message: str):
        """Use the logger callback to log messages with Node's context"""
        if self._node_logger_callback:
            self._node_logger_callback(message)

# Then modify existing agents to inherit from BaseAgent:
class LetterAgent(BaseAgent):
    def __call__(self, max_value: int):
        result = [chr(ord('A') + i) for i in range(max_value)]
        self.log_message(f"Generated {len(result)} letters")
        return result

class NumberAgent(BaseAgent):
    def __call__(self, max_value: int):
        result = list(range(max_value))
        self.log_message(f"Generated {len(result)} numbers")
        return result

class RandomIntGeneratorAgent(BaseAgent):
    def __call__(self, max_value: int = 26):
        import random
        result = random.randint(0, max_value - 1)
        self.log_message(f"Generated random number: {result}")
        return result