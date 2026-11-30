class Direccion:
    def __init__(self, numDireccion: int, calle: str, numero: str, colonia: str, cliente, nombreCliente: str = None) -> None:
        self._numDireccion=numDireccion
        self._calle=calle
        self._numero=numero
        self._colonia=colonia
        self._cliente=cliente
        self._nombreCliente=nombreCliente

    @staticmethod
    def encabezado():
        return f"| {'ID direccion':<12} | {'Calle':<30} | {'Numero domicilio':<16} | {'Colonia':<30} | {'ID cliente':<11} | {'Nombre del cliente':<30} |"

    def __str__(self):
        nombre = self._nombreCliente if self._nombreCliente else "-"
        return f"| {self._numDireccion:<12} | {self._calle:<30} | {self._numero:<16} | {self._colonia:<30} | {self._cliente:<11} | {nombre:<30} |"
