class Tel_Vendedor:
    def __init__(self, vendedor: int, numero: int, numTel: str, nombreVendedor: str = None):
            self._vendedor = vendedor
            self._numero = numero
            self._numTel = numTel
            self._nombreVendedor = nombreVendedor
    
    @staticmethod
    def encabezado():
        return f"| {'ID vendedor':<12} | {'Nombre del vendedor':<30} | {'Numero de contacto':<18} | {'Numero telefonico':<20} |"

    def __str__ (self):
        nombre = self._nombreVendedor if self._nombreVendedor else "-"
        return f"| {self._vendedor:<12} | {nombre:<30} | {self._numero:<18} | {self._numTel:<20} |"