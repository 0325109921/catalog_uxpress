class Entrega:
    def __init__ (self, codigo:int, fechaEntrega:str, entregaConfirmada:bool, estadoEntrega:str, sucursal:str, repartidor:int, direccion:int) -> None:
        self._codigo = codigo
        self._fechaEntrega = fechaEntrega
        self._entregaConfirmada = entregaConfirmada
        self._estadoEntrega = estadoEntrega
        self._sucursal = sucursal
        self._repartidor = repartidor
        self._direccion = direccion

    @staticmethod
    def encabezado() -> str:
        return f"| {'ID entrega':<12} | {'Fecha programada de entrega':<28} | {'Confirmacion de entrega':<23} | {'Estado de entrega':<18} | {'Sucursal':<8} | {'ID repartidor':<14} | {'ID direccion':<12} |"

    def __str__(self) -> str:

        if self._entregaConfirmada == 1:
            entrega = "Entrega confirmada"
        else:
            entrega = "Entrega no confirmada"

        repartidor = self._repartidor if self._repartidor is not None else "-" # repartidor puede ser NULL

        return f"| {self._codigo:<12} | {str(self._fechaEntrega):<28} | {entrega:<23} | {self._estadoEntrega:<18} | {self._sucursal:<8} | {repartidor:<14} | {self._direccion:<12} |"