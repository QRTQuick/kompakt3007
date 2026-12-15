class RightWing:
    def __init__(self, model="Standard", engine_type="Turbofan", weight=0.0):
        self.model = model
        self.engine_type = engine_type
        self.weight = weight
        self.engine_power = 0.0

    def get_model(self):
        return self.model

    def get_engine_type(self):
        return self.engine_type

    def get_weight(self):
        return self.weight

    def set_engine_power(self, power):
        if not 0 <= power <= 100:
            raise ValueError("engine power must be between 0 and 100 percent")
        self.engine_power = power