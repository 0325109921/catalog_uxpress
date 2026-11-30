class Tel_Cliente:
    def __init__(self, cliente: int, numero: int, numTel: str, nombreCliente: str = None):
        self._cliente = cliente
        self._numero = numero
        self._numTel = numTel
        self._nombreCliente = nombreCliente

    @staticmethod
    def encabezado():
        return f"| {'ID cliente':<12} | {'Nombre del cliente':<30} | {'Numero de contacto':<18} | {'Numero telefonico':<20} |"

    def __str__ (self):
        nombre = self._nombreCliente if self._nombreCliente else "-"
        return f"| {self._cliente:<12} | {nombre:<30} | {self._numero:<18} | {self._numTel:<20} |"