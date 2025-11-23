from fastapi import FastAPI, HTTPException
from typing import List, Dict, Any
import asyncio
from pydantic import BaseModel
from assistant import Assistant, register_all_nodes


# Create global assistant instance
assistant = Assistant(start_node="random_int_node")

app = FastAPI()

class MaxNumberRequest(BaseModel):
    max_number: int

class ExecutionResult(BaseModel):
    deciding_number: int
    result: Dict[str, Any]

@app.post("/execute", response_model=List[ExecutionResult])
async def execute_graph(request: MaxNumberRequest):
    try:
        max_number = request.max_number
        results = []
        
        for deciding_number in range(max_number):
            initial_state = {'deciding_number': deciding_number}
            result = await assistant.execute(initial_state)
            
            results.append({
                "deciding_number": deciding_number,
                "result": result
            })
            
            # Adding a small delay between executions
            await asyncio.sleep(0.1)
        
        return results
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)