class Tel_Repartidor:
    def __init__(self, repartidor: int, numero: int, numTel: str, nombreRepartidor: str = None):
            self._repartidor = repartidor
            self._numero = numero
            self._numTel = numTel
            self._nombreRepartidor = nombreRepartidor
    
    @staticmethod
    def encabezado():
        return f"| {'ID repartidor':<14} | {'Nombre del repartidor':<30} | {'Numero de contacto':<18} | {'Numero telefonico':<20} |"

    def __str__ (self):
        nombre = self._nombreRepartidor if self._nombreRepartidor else "-"
        return f"| {self._repartidor:<14} | {nombre:<30} | {self._numero:<18} | {self._numTel:<20} |"