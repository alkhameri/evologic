import random
import math
from typing import Optional
from ai_model import AIModelManager

class EvolutionOptimizer:
    """Evolutionary optimizer for blink parameters with AI assistance.

    Candidate parameters:
      - target_delay (ms)
      - duty_cycle (0-100)

    The optimizer uses both traditional evolution and AI suggestions.
    """

    def __init__(self):
        self.generation = 0
        self.history = []
        self.population_size = 5  # Reduced from 8 to 5 flashes per generation
        self.elite_fraction = 0.25
        
        # Initialize AI model (will be None if API key not available)
        try:
            self.ai_model = AIModelManager()
        except ValueError:
            print("Warning: No OpenAI API key found, running without AI assistance")
            self.ai_model = None

    def _random_candidate(self):
        return {
            "target_delay": random.randint(200, 2000),
            "duty_cycle": random.randint(10, 90)
        }

    def generate_population(self):
        self.generation += 1
        # On first generation, return a diverse population
        if not self.history:
            return [self._random_candidate() for _ in range(self.population_size)]

        # Otherwise, pick elites and mutate
        sorted_hist = sorted(self.history, key=lambda r: r["error"])[: max(1, int(self.population_size * self.elite_fraction))]
        elites = [h["params"] for h in sorted_hist]
        population = []
        # keep elites
        population.extend(elites)
        
        # Try to get AI suggestions
        if self.ai_model and self.history:
            try:
                best_result = min(self.history, key=lambda r: r["error"])
                ai_suggestion = self.ai_model.optimize_parameters(
                    self.history[-10:],  # Use last 10 results
                    best_result["error"]
                )
                if ai_suggestion:
                    population.append(ai_suggestion)
            except Exception as e:
                print(f"AI suggestion failed: {e}")
        
        # fill rest with mutations
        while len(population) < self.population_size:
            base = random.choice(elites)
            child = self.mutate(base)
            population.append(child)
            
        return population

    def mutate(self, params):
        td = params["target_delay"]
        dc = params["duty_cycle"]
        # mutate with gaussian noise
        td = int(max(50, td + random.gauss(0, td * 0.15)))
        dc = int(min(95, max(5, dc + int(random.gauss(0, 8)))))
        return {"target_delay": td, "duty_cycle": dc}

    def add_result(self, params, measured_delay):
        # error = absolute difference between requested and measured period
        error = abs(params["target_delay"] - measured_delay)
        self.history.append({"params": params, "measured": measured_delay, "error": error, "generation": self.generation})
        # keep history manageable
        if len(self.history) > 200:
            self.history = self.history[-200:]

    def best(self):
        if not self.history:
            return None
        return min(self.history, key=lambda r: r["error"])