class Producto:
    def __init__ (self, SKU:str, nombre: str, descripcion:str) -> None:
        self._SKU = SKU
        self._nombre = nombre
        self._descripcion = descripcion

    @staticmethod
    def encabezado()->str:
        return f"| {'SKU producto':<12} | {'Nombre producto':<40} | {'Descripcion producto':<60} |"

    def __str__(self)->str:
        return f"| {self._SKU:<12} | {self._nombre:<40} | {self._descripcion:<60} |"