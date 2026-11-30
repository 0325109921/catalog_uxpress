from clases.pago import Pago
from decimal import Decimal

class PagoDAO:
    def __init__(self, conexion):
        self._conexion = conexion
        self._cursor = conexion.cursor()

    def agregar(self, pago: Pago):
        # numTransaccion es AUTO_INCREMENT: no se inserta, la BD lo asigna y se recupera con lastrowid
        consulta = "INSERT INTO pago (concepto, fecha, monto, numeroPago, saldo, pedido, cliente) VALUES (%s,%s,%s,%s,%s,%s,%s)"
        self._cursor.execute(consulta, (pago._concepto, pago._fecha, pago._monto, pago._numeroPago, pago._saldo, pago._pedido, pago._cliente))
        self._conexion.commit()
        pago._numTransaccion = self._cursor.lastrowid
        return pago._numTransaccion

    def consultar_todas(self, sucursal=None):
        """ Si se indica 'sucursal' solo devuelve los pagos de pedidos atendidos por vendedores de esa sucursal """
        consulta = "SELECT pg.numTransaccion, pg.concepto, pg.fecha, pg.monto, pg.numeroPago, pg.saldo, pg.pedido, pg.cliente FROM pago AS pg"
        parametros = ()
        if sucursal is not None:
            consulta += " INNER JOIN pedido AS p ON p.numPedido = pg.pedido INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor WHERE v.sucursal = %s"
            parametros = (sucursal,)
        self._cursor.execute(consulta + " ORDER BY pg.numTransaccion", parametros)
        return[Pago(*fila) for fila in self._cursor.fetchall()]

    def pertenece_a_sucursal(self, numTransaccion, sucursal):
        consulta = "SELECT COUNT(*) FROM pago AS pg INNER JOIN pedido AS p ON p.numPedido = pg.pedido INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor WHERE pg.numTransaccion = %s AND v.sucursal = %s"
        self._cursor.execute(consulta, (numTransaccion, sucursal))
        return self._cursor.fetchall()[0][0] > 0

    def resumen_pedido(self, numPedido):
        consulta = (
            "SELECT p.total, p.cliente, COALESCE(SUM(pg.monto), 0), "
            "COALESCE(MAX(pg.numeroPago), 0) "
            "FROM pedido AS p "
            "LEFT JOIN pago AS pg ON pg.pedido = p.numPedido "
            "WHERE p.numPedido = %s "
            "GROUP BY p.numPedido, p.total, p.cliente"
        )
        self._cursor.execute(consulta, (numPedido,))
        return self._cursor.fetchone()

    def _recalcular_pagos_pedido(self, numPedido):
        self._cursor.execute(
            "SELECT total FROM pedido WHERE numPedido = %s",
            (numPedido,),
        )
        fila = self._cursor.fetchone()
        if fila is None:
            return
        saldo = Decimal(fila[0])

        self._cursor.execute(
            "SELECT numTransaccion, monto FROM pago "
            "WHERE pedido = %s ORDER BY fecha, numTransaccion",
            (numPedido,),
        )
        pagos = self._cursor.fetchall()
        for numero, (numTransaccion, monto) in enumerate(pagos, start=1):
            saldo -= Decimal(monto)
            if saldo < 0:
                raise ValueError(
                    f"Los pagos del pedido {numPedido} exceden el total del pedido."
                )
            self._cursor.execute(
                "UPDATE pago SET numeroPago = %s, saldo = %s "
                "WHERE numTransaccion = %s",
                (numero, saldo, numTransaccion),
            )

    def actualizar_concepto(self, numTransaccion, concepto):
        consulta = "UPDATE pago SET concepto = %s WHERE numTransaccion = %s"
        self._cursor.execute(consulta,(concepto, numTransaccion))
        self._conexion.commit()

    def eliminar(self, numTransaccion):
        self._cursor.execute(
            "SELECT pedido FROM pago WHERE numTransaccion = %s",
            (numTransaccion,),
        )
        fila = self._cursor.fetchone()
        if fila is None:
            return False

        pedido = fila[0]
        transaccion_finalizada = False
        try:
            self._cursor.execute(
                "DELETE FROM pago WHERE numTransaccion = %s",
                (numTransaccion,),
            )
            self._recalcular_pagos_pedido(pedido)
            self._conexion.commit()
            transaccion_finalizada = True
            return True
        finally:
            if not transaccion_finalizada:
                self._conexion.rollback()