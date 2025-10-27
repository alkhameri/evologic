"""
AI Model Integration for EvoLogic
Handles interactions with OpenAI and other potential AI models
"""

import os
import time
from typing import Dict, Optional, Any
import openai
from tenacity import retry, stop_after_attempt, wait_exponential

class AIModelManager:
    """Manages AI model interactions with proper error handling and retries"""
    
    def __init__(self, model_name: str = "gpt-3.5-turbo"):
        self.api_key = os.environ.get('OPENAI_API_KEY')
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")
        
        openai.api_key = self.api_key
        self.model_name = model_name
        self.last_call_time = 0
        self.min_delay = 1.0  # Minimum delay between API calls

    def _wait_for_rate_limit(self):
        """Ensure we don't exceed rate limits"""
        current_time = time.time()
        time_since_last = current_time - self.last_call_time
        if time_since_last < self.min_delay:
            time.sleep(self.min_delay - time_since_last)
        self.last_call_time = time.time()

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def generate_verilog(self, behavior: str, ports: Dict[str, str]) -> str:
        """Generate Verilog code for a given behavior and port specification
        
        Args:
            behavior: Description of the desired circuit behavior
            ports: Dictionary of port names to their types/widths
        
        Returns:
            Generated Verilog code as a string
        """
        self._wait_for_rate_limit()
        
        # Construct port declarations
        port_declarations = []
        for name, spec in ports.items():
            port_declarations.append(f"{spec} {name}")
        
        ports_str = ",\n    ".join(port_declarations)
        
        prompt = f"""Write a Verilog module named Vmodule that implements {behavior}.
Use these port declarations:
    {ports_str}
    
Requirements:
- Provide only the Verilog code
- Include proper module declaration
- Use only assign statements (no always blocks)
- Make it synthesizable
- Keep it simple and efficient
"""

        try:
            response = openai.ChatCompletion.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,  # Lower temperature for more deterministic output
                max_tokens=500
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            raise RuntimeError(f"Failed to generate Verilog: {str(e)}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def optimize_parameters(self, history: list, current_error: float) -> Dict[str, Any]:
        """Use AI to suggest optimized parameters based on evolution history
        
        Args:
            history: List of previous parameter combinations and their results
            current_error: Current error metric
            
        Returns:
            Dictionary of suggested parameters
        """
        self._wait_for_rate_limit()
        
        # Format history for the model
        history_str = "\n".join([
            f"Params: {h['params']}, Error: {h['error']:.2f}" 
            for h in history[-5:]  # Last 5 entries
        ])
        
        prompt = f"""Given the evolution history of circuit parameters and their errors:

{history_str}

Current error: {current_error:.2f}

Suggest new parameters to minimize the error. Consider:
1. Patterns in successful parameters
2. Trends in error reduction
3. Balance between exploration and exploitation

Return only a JSON object with:
- target_delay (between 200-2000 ms)
- duty_cycle (between 10-90)
"""

        try:
            response = openai.ChatCompletion.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,  # Higher temperature for more exploration
                max_tokens=150
            )
            
            # Parse the response and validate ranges
            import json
            suggestion = json.loads(response.choices[0].message.content)
            
            # Ensure values are within bounds
            suggestion['target_delay'] = max(200, min(2000, int(suggestion['target_delay'])))
            suggestion['duty_cycle'] = max(10, min(90, int(suggestion['duty_cycle'])))
            
            return suggestion
        except Exception as e:
            raise RuntimeError(f"Failed to optimize parameters: {str(e)}")