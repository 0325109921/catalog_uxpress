class Cat_Prod:
    def __init__ (self, catalogo, producto, precio:float):
        self._catalogo = catalogo
        self._producto = producto
        self._precio = precio

    @staticmethod
    def encabezado():
        return f"| {'ID catalogo':<12} | {'SKU producto':<20} | {'Precio catalogo ($)':<19} |"

    def __str__ (self):
        return f"| {self._catalogo:<12} | {self._producto:<20} | ${self._precio:<18.2f} |"