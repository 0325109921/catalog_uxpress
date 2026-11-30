class Pedido:
    def __init__(
        self,
        numPedido: int,
        fecha: str,
        cantArticulos: int,
        subtotal: float,
        IVA: float,
        total: float,
        catalogo,
        vendedor,
        estadoPedido,
        entrega,
        cliente,
        nombreVendedor=None,
        descripcionEstado=None,
        etiquetaEntrega=None,
        nombreCliente=None,
    ) -> None:
        self._numPedido = numPedido
        self._fecha = fecha
        self._cantArticulos = cantArticulos
        self._subtotal = subtotal
        self._IVA = IVA
        self._total = total
        self._catalogo = catalogo
        self._vendedor = vendedor
        self._estadoPedido = estadoPedido
        self._entrega = entrega
        self._cliente = cliente
        self._nombreVendedor = nombreVendedor
        self._descripcionEstado = descripcionEstado
        self._etiquetaEntrega = etiquetaEntrega
        self._nombreCliente = nombreCliente

    @staticmethod
    def encabezado():
        return (
            f"| {'ID pedido':<10} | {'Fecha y hora':<19} | "
            f"{'Articulos':<9} | {'Subtotal ($)':<12} | {'IVA ($)':<8} | "
            f"{'Total ($)':<10} | {'ID catalogo':<12} | {'Vendedor':<20} | "
            f"{'Estado':<14} | {'Entrega':<15} | {'Cliente':<20} |"
        )

    def __str__ (self):
        vendedor = self._nombreVendedor or self._vendedor
        estado = self._descripcionEstado or self._estadoPedido
        entrega = self._etiquetaEntrega or (
            f"Asignada #{self._entrega}" if self._entrega is not None else "Sin asignar"
        )
        cliente = self._nombreCliente or self._cliente
        return (
            f"| {self._numPedido:<10} | {str(self._fecha):<19} | "
            f"{self._cantArticulos:<9} | ${self._subtotal:<11.2f} | "
            f"${self._IVA:<7.2f} | ${self._total:<9.2f} | {self._catalogo:<12} | "
            f"{vendedor:<20} | {estado:<14} | {entrega:<15} | {cliente:<20} |"
        )
