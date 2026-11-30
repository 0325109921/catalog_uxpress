class Stock:
    def __init__ (self, sucursal:str, producto:str, cantStock:int, nombreProducto:str = None):
        self._sucursal=sucursal
        self._producto=producto
        self._cantStock=cantStock
        self._nombreProducto=nombreProducto # solo viene cuando el DAO hace JOIN con producto

    @staticmethod
    def encabezado():
        return f"| {'Sucursal':<10} | {'SKU producto':<12} | {'Nombre producto':<40} | {'Unidades disponibles':<20} |"

    def __str__ (self):
        nombre = self._nombreProducto if self._nombreProducto else ""
        return f"| {self._sucursal:<10} | {self._producto:<12} | {nombre:<40} | {self._cantStock:<20} |"
