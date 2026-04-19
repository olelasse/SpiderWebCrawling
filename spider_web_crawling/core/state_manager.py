import json
import aiofiles
import os
from typing import Set, List, Dict, Any

class StateManager:
    def __init__(self, state_file: str):
        self.state_file = state_file
        self.visited: Set[str] = set()
        self.queue: List[Dict[str, Any]] = []
        self.results: List[Dict[str, Any]] = []
        self.errors: List[Dict[str, Any]] = []

    async def save_state(self):
        state = {
            "visited": list(self.visited),
            "queue": self.queue,
            "results": self.results,
            "errors": self.errors
        }
        async with aiofiles.open(self.state_file, 'w', encoding='utf-8') as f:
            await f.write(json.dumps(state, indent=2))

    async def load_state(self) -> bool:
        if not os.path.exists(self.state_file):
            return False
        try:
            async with aiofiles.open(self.state_file, 'r', encoding='utf-8') as f:
                content = await f.read()
                state = json.loads(content)
                self.visited = set(state.get("visited", []))
                self.queue = state.get("queue", [])
                self.results = state.get("results", [])
                self.errors = state.get("errors", [])
                return True
        except Exception as e:
            print(f"[ERROR] Could not load state: {e}")
            return False