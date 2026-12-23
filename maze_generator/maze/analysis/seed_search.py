"""Select the best rated seed without depending on Blender."""


class SeedSearch:
    def __init__(self, weight):
        if not -1 <= weight <= 1:
            raise ValueError("Weight must be between -1 and 1")
        self.weight = weight
        self.best_seed = None
        self.best_rating = None
        self.best_score = None

    def consider(self, seed, rating):
        if not rating.ratable:
            return
        score = (1 - self.weight) * rating.fun + (1 + self.weight) * rating.difficulty
        if self.best_score is None or score > self.best_score or (
            score == self.best_score and seed < self.best_seed
        ):
            self.best_seed = seed
            self.best_rating = rating
            self.best_score = score
