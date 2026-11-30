class Pago:
    def __init__ (self, numTransaccion:int, concepto:str, fecha:str, monto:float, numeroPago:int, saldo:float, pedido, cliente) -> None:
        self._numTransaccion = numTransaccion
        self._concepto = concepto
        self._fecha = fecha
        self._monto = monto
        self._numeroPago = numeroPago
        self._saldo = saldo
        self._pedido = pedido
        self._cliente = cliente

    @staticmethod
    def encabezado():
        return f"| {'ID transaccion':<14} | {'Concepto':<100} | {'Fecha y hora del pago':<23} | {'Monto pagado ($)':<16} | {'Num. parcialidad':<16} | {'Saldo restante ($)':<19} | {'ID pedido':<10} | {'ID cliente':<10} |"

    def __str__ (self):
        return f"| {self._numTransaccion:<14} | {self._concepto:<100} | {str(self._fecha):<23} | {self._monto:<16.2f} | {self._numeroPago:<16} | {self._saldo:<19.2f} | {self._pedido:<10} | {self._cliente:<10} |"