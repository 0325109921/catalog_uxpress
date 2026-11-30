class Ped_Prod:
    def __init__(
        self,
        pedido,
        catalogo,
        producto,
        cantidad: int,
        precioUnitario: float,
        importe: float,
        nombreProducto=None,
    ):
        self._pedido = pedido
        self._catalogo = catalogo
        self._producto = producto
        self._cantidad = cantidad
        self._precioUnitario = precioUnitario
        self._importe = importe
        self._nombreProducto = nombreProducto

    @staticmethod
    def encabezado():
        return (
            f"| {'SKU producto':<16} | {'Nombre del producto':<35} | "
            f"{'Cantidad':<8} | {'Precio unitario ($)':<19} | "
            f"{'Importe partida ($)':<20} |"
        )

    def __str__ (self):
        nombre = self._nombreProducto or "-"
        return (
            f"| {self._producto:<16} | {nombre:<35} | {self._cantidad:<8} | "
            f"${self._precioUnitario:<18.2f} | ${self._importe:<19.2f} |"
        )