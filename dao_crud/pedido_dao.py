from clases.pedido import Pedido


class PedidoDAO:
    def __init__(self, conexion):
        self._conexion = conexion
        self._cursor = conexion.cursor()

    @staticmethod
    def _scope_sql(alias, vendedor=None, sucursal=None):
        clausulas = []
        parametros = []
        if vendedor is not None:
            clausulas.append(f"{alias}.vendedor = %s")
            parametros.append(vendedor)
        if sucursal is not None:
            clausulas.append("v.sucursal = %s")
            parametros.append(sucursal)
        return "".join(f" AND {clausula}" for clausula in clausulas), parametros

    def agregar(self, pedido: Pedido, commit=True, *, actor_vendedor, sucursal):
        # La sucursal del catálogo debe coincidir con la del vendedor responsable.
        consulta = """
            INSERT INTO pedido
                (fecha, cantArticulos, subtotal, IVA, total, catalogo, vendedor,
                 estadoPedido, entrega, cliente)
            SELECT %s, %s, %s, %s, %s, c.numCatalogo, v.numEmpleado,
                   'PEND', %s, %s
            FROM catalogo AS c
            INNER JOIN vendedor AS v ON v.numEmpleado = %s
            WHERE c.numCatalogo = %s
              AND c.sucursal = v.sucursal
              AND c.vigenciaInicio <= CURDATE()
              AND (c.vigenciaFin IS NULL OR c.vigenciaFin >= CURDATE())
        """
        parametros = [
            pedido._fecha, pedido._cantArticulos, pedido._subtotal, pedido._IVA,
            pedido._total, pedido._entrega, pedido._cliente,
            pedido._vendedor, pedido._catalogo,
        ]
        if actor_vendedor is not None:
            consulta += " AND v.numEmpleado = %s"
            parametros.append(actor_vendedor)
        if sucursal is not None:
            consulta += " AND v.sucursal = %s"
            parametros.append(sucursal)
        self._cursor.execute(consulta, tuple(parametros))
        if self._cursor.rowcount == 0:
            raise ValueError(
                "No se pudo registrar el pedido: el vendedor o catálogo no "
                "corresponde a tu sucursal."
            )
        if commit:
            self._conexion.commit()
        pedido._numPedido = self._cursor.lastrowid
        return pedido._numPedido

    def consultar_todas(self, sucursal=None):
        """ Si se indica 'sucursal' solo devuelve los pedidos atendidos por vendedores de esa sucursal """
        consulta = """
            SELECT p.numPedido, p.fecha, p.cantArticulos, p.subtotal, p.IVA, p.total,
                   p.catalogo, p.vendedor, p.estadoPedido, p.entrega, p.cliente,
                   CONCAT_WS(
                       ' ',
                       SUBSTRING_INDEX(TRIM(v.nombrePila), ' ', 1),
                       SUBSTRING_INDEX(TRIM(v.primerApell), ' ', 1)
                   ),
                   ep.descripcion,
                   CASE
                       WHEN p.entrega IS NULL THEN 'Sin asignar'
                       ELSE CONCAT('Asignada #', p.entrega)
                   END,
                   CONCAT_WS(
                       ' ',
                       SUBSTRING_INDEX(TRIM(cl.nombrePila), ' ', 1),
                       SUBSTRING_INDEX(TRIM(cl.primerApell), ' ', 1)
                   )
            FROM pedido AS p
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            INNER JOIN estado_pedido AS ep ON ep.codigo = p.estadoPedido
            INNER JOIN cliente AS cl ON cl.numCliente = p.cliente
        """
        parametros = ()
        if sucursal is not None:
            consulta += " WHERE v.sucursal = %s"
            parametros = (sucursal,)
        self._cursor.execute(consulta + " ORDER BY p.numPedido", parametros)
        return[Pedido(*fila) for fila in self._cursor.fetchall()]

    def pertenece_a_sucursal(self, numPedido, sucursal):
        consulta = "SELECT COUNT(*) FROM pedido AS p INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor WHERE p.numPedido = %s AND v.sucursal = %s"
        self._cursor.execute(consulta, (numPedido, sucursal))
        return self._cursor.fetchall()[0][0] > 0

    def pertenece_a_vendedor(self, numPedido, vendedor):
        consulta = """
            SELECT COUNT(*)
            FROM pedido AS p
            WHERE p.numPedido = %s AND p.vendedor = %s
        """
        self._cursor.execute(consulta, (numPedido, vendedor))
        return self._cursor.fetchone()[0] > 0

    def puede_editar_productos(self, numPedido, *, vendedor, sucursal):
        scope, parametros_scope = self._scope_sql("p", vendedor, sucursal)
        consulta = f"""
            SELECT p.estadoPedido,
                   EXISTS(
                       SELECT 1 FROM pago AS pg WHERE pg.pedido = p.numPedido
                   )
            FROM pedido AS p
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            WHERE p.numPedido = %s{scope}
        """
        self._cursor.execute(consulta, (numPedido, *parametros_scope))
        fila = self._cursor.fetchone()
        if fila is None:
            return False
        from utils.flujo_pedidos import puede_editar_productos

        return puede_editar_productos(fila[0], bool(fila[1]))

    def actualizar_totales(
        self, numPedido, cantArticulos, subtotal, IVA, total,
        commit=True, *, vendedor, sucursal,
    ):
        scope, parametros_scope = self._scope_sql("p", vendedor, sucursal)
        consulta = """
            UPDATE pedido AS p
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            SET p.cantArticulos = %s, p.subtotal = %s, p.IVA = %s, p.total = %s
            WHERE p.numPedido = %s
              AND p.estadoPedido IN ('PEND', 'REG')
              AND NOT EXISTS (
                  SELECT 1 FROM pago AS pg WHERE pg.pedido = p.numPedido
              )
        """
        consulta += scope
        self._cursor.execute(
            consulta,
            (cantArticulos, subtotal, IVA, total, numPedido, *parametros_scope),
        )
        if commit:
            self._conexion.commit()
        return self._cursor.rowcount > 0

    def actualizar_fecha(self, numPedido, fecha, *, vendedor, sucursal):
        scope, parametros_scope = self._scope_sql("p", vendedor, sucursal)
        consulta = """
            UPDATE pedido AS p
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            SET p.fecha = %s
            WHERE p.numPedido = %s
              AND p.estadoPedido IN ('PEND', 'REG')
              AND NOT EXISTS (
                  SELECT 1 FROM pago AS pg WHERE pg.pedido = p.numPedido
              )
        """ + scope
        self._cursor.execute(consulta, (fecha, numPedido, *parametros_scope))
        self._conexion.commit()
        return self._cursor.rowcount > 0

    def actualizar_estado_pedido(
        self, numPedido, estadoPedido, *, vendedor, sucursal,
    ):
        scope, parametros_scope = self._scope_sql("p", vendedor, sucursal)
        consulta = f"""
            UPDATE pedido AS p
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            SET p.estadoPedido = %s
            WHERE p.numPedido = %s
              AND EXISTS (
                  SELECT 1 FROM estado_pedido AS ep WHERE ep.codigo = %s
              )
              AND (
                  (p.estadoPedido = 'PEND' AND %s IN ('REG', 'PAG', 'LIS', 'CAN'))
                  OR (p.estadoPedido = 'REG' AND %s IN ('PEND', 'PAG', 'LIS', 'CAN'))
                  OR (p.estadoPedido = 'PAG' AND %s IN ('LIS', 'CAN'))
                  OR (p.estadoPedido = 'LIS' AND %s IN ('ENV', 'CAN'))
                  OR (p.estadoPedido = 'ENV' AND %s = 'ENT')
              )
              AND (
                  %s <> 'PAG'
                  OR COALESCE(
                      (SELECT SUM(pg.monto) FROM pago AS pg
                       WHERE pg.pedido = p.numPedido), 0
                  ) = p.total
              )
              AND (
                  %s NOT IN ('ENV', 'ENT')
                  OR p.entrega IS NOT NULL
              )
        """
        consulta += scope
        parametros = [
            estadoPedido, numPedido, estadoPedido,
            estadoPedido, estadoPedido, estadoPedido, estadoPedido,
            estadoPedido, estadoPedido, estadoPedido,
            *parametros_scope,
        ]
        self._cursor.execute(consulta, tuple(parametros))
        self._conexion.commit()
        return self._cursor.rowcount > 0

    def consultar_codigo_estado(self, numPedido, vendedor=None, sucursal=None):
        scope, parametros_scope = self._scope_sql("p", vendedor, sucursal)
        consulta = f"""
            SELECT p.estadoPedido
            FROM pedido AS p
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            WHERE p.numPedido = %s{scope}
        """
        self._cursor.execute(
            consulta, (numPedido, *parametros_scope),
        )
        fila = self._cursor.fetchone()
        return fila[0] if fila else None

    def consultar_estado(self, numPedido, vendedor=None, sucursal=None):
        scope, parametros_scope = self._scope_sql("p", vendedor, sucursal)
        consulta = f"""
            SELECT ep.descripcion
            FROM pedido AS p
            INNER JOIN estado_pedido AS ep ON ep.codigo = p.estadoPedido
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            WHERE p.numPedido = %s{scope}
        """
        self._cursor.execute(consulta, (numPedido, *parametros_scope))
        fila = self._cursor.fetchone()
        return fila[0] if fila else None

    def tiene_entrega(self, numPedido, vendedor=None, sucursal=None):
        scope, parametros_scope = self._scope_sql("p", vendedor, sucursal)
        consulta = f"""
            SELECT p.entrega IS NOT NULL
            FROM pedido AS p
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            WHERE p.numPedido = %s{scope}
        """
        self._cursor.execute(
            consulta, (numPedido, *parametros_scope),
        )
        fila = self._cursor.fetchone()
        return bool(fila and fila[0])

    def actualizar_entrega(
        self, numPedido, entrega, *, vendedor, sucursal,
    ):
        scope, parametros_scope = self._scope_sql("p", vendedor, sucursal)
        consulta = """
            UPDATE pedido AS p
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            INNER JOIN entrega AS e ON e.codigo = %s
            INNER JOIN direccion AS d
                ON d.numDireccion = e.direccion AND d.cliente = p.cliente
            LEFT JOIN pedido AS p_asignado
                ON p_asignado.entrega = e.codigo
               AND p_asignado.numPedido <> p.numPedido
            SET p.entrega = e.codigo
            WHERE p.numPedido = %s
              AND p.entrega IS NULL
              AND p.estadoPedido = 'LIS'
              AND e.sucursal = v.sucursal
              AND e.estadoEntrega = 'PEN'
              AND p_asignado.numPedido IS NULL
        """
        consulta += scope
        self._cursor.execute(
            consulta, (entrega, numPedido, *parametros_scope),
        )
        self._conexion.commit()
        return self._cursor.rowcount > 0

    def eliminar(self, numPedido, es_admin=False):
        if not es_admin:
            return False
        consulta = "DELETE FROM pedido WHERE numPedido = %s"
        self._cursor.execute(consulta, (numPedido,))
        self._conexion.commit()
        return self._cursor.rowcount > 0