from clases.pago import Pago
from decimal import Decimal

class PagoDAO:
    def __init__(self, conexion):
        self._conexion = conexion
        self._cursor = conexion.cursor()

    @staticmethod
    def _scope_sql(vendedor=None, sucursal=None):
        clausulas = []
        parametros = []
        if vendedor is not None:
            clausulas.append("p.vendedor = %s")
            parametros.append(vendedor)
        if sucursal is not None:
            clausulas.append("v.sucursal = %s")
            parametros.append(sucursal)
        return "".join(f" AND {clausula}" for clausula in clausulas), parametros

    def agregar(self, pago: Pago, *, vendedor, sucursal):
        scope, parametros_scope = self._scope_sql(vendedor, sucursal)
        consulta = f"""
            SELECT p.total, p.cliente, p.estadoPedido
            FROM pedido AS p
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            WHERE p.numPedido = %s{scope}
            FOR UPDATE
        """
        self._cursor.execute(consulta, (pago._pedido, *parametros_scope))
        pedido = self._cursor.fetchone()
        if pedido is None:
            raise ValueError("El pedido no existe o no tienes permiso para modificarlo.")
        total, cliente, estado = pedido
        if estado == "CAN":
            raise ValueError("No se pueden registrar pagos para pedidos cancelados.")

        self._cursor.execute(
            "SELECT COALESCE(SUM(monto), 0), COALESCE(MAX(numeroPago), 0) "
            "FROM pago WHERE pedido = %s",
            (pago._pedido,),
        )
        pagado, ultimo_pago = self._cursor.fetchone()
        saldo = Decimal(str(total)) - Decimal(str(pagado))
        monto = Decimal(str(pago._monto))
        if monto <= 0 or monto > saldo:
            raise ValueError("El monto debe ser positivo y no exceder el saldo pendiente.")

        pago._numeroPago = int(ultimo_pago) + 1
        pago._saldo = saldo - monto
        pago._cliente = cliente
        consulta = """
            INSERT INTO pago
                (concepto, fecha, monto, numeroPago, saldo, pedido, cliente)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        self._cursor.execute(
            consulta,
            (
                pago._concepto, pago._fecha, pago._monto, pago._numeroPago,
                pago._saldo, pago._pedido, pago._cliente,
            ),
        )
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

    def resumen_pedido(self, numPedido, *, vendedor, sucursal):
        scope, parametros_scope = self._scope_sql(vendedor, sucursal)
        consulta = f"""
            SELECT p.total, p.cliente, COALESCE(SUM(pg.monto), 0),
                   COALESCE(MAX(pg.numeroPago), 0)
            FROM pedido AS p
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            LEFT JOIN pago AS pg ON pg.pedido = p.numPedido
            WHERE p.numPedido = %s{scope}
            GROUP BY p.numPedido, p.total, p.cliente
        """
        self._cursor.execute(consulta, (numPedido, *parametros_scope))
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

    def actualizar_concepto(
        self, numTransaccion, concepto, *, vendedor, sucursal,
    ):
        scope, parametros_scope = self._scope_sql(vendedor, sucursal)
        consulta = f"""
            UPDATE pago AS pg
            INNER JOIN pedido AS p ON p.numPedido = pg.pedido
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            SET pg.concepto = %s
            WHERE pg.numTransaccion = %s
        """ + scope
        self._cursor.execute(
            consulta, (concepto, numTransaccion, *parametros_scope),
        )
        self._conexion.commit()
        return self._cursor.rowcount > 0

    def eliminar(self, numTransaccion, es_admin=False):
        if not es_admin:
            return False
        self._cursor.execute(
            """
            SELECT pg.pedido, p.estadoPedido
            FROM pago AS pg
            INNER JOIN pedido AS p ON p.numPedido = pg.pedido
            WHERE pg.numTransaccion = %s
            """,
            (numTransaccion,),
        )
        fila = self._cursor.fetchone()
        if fila is None:
            return False

        pedido, estado = fila
        if estado not in {"PEND", "REG"}:
            return False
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