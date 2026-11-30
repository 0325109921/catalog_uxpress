from clases.entrega import Entrega

class EntregaDAO:
    def __init__(self, conexion):
        self._conexion = conexion
        self._cursor = conexion.cursor()

    def agregar(self, entrega: Entrega, *, sucursal):
        if sucursal is not None and entrega._sucursal != sucursal:
            raise ValueError("No puedes registrar entregas en otra sucursal.")
        # codigo es AUTO_INCREMENT: no se inserta, la BD lo asigna y se recupera con lastrowid
        consulta = "INSERT INTO entrega (fechaEntrega, entregaConfirmada, estadoEntrega, sucursal, repartidor, direccion) VALUES (%s,%s,%s,%s,%s,%s)"
        self._cursor.execute(consulta, (entrega._fechaEntrega, entrega._entregaConfirmada, entrega._estadoEntrega, entrega._sucursal, entrega._repartidor, entrega._direccion))
        self._conexion.commit()
        entrega._codigo = self._cursor.lastrowid
        return entrega._codigo

    def consultar_todas(self, sucursal=None):
        consulta = "SELECT codigo, fechaEntrega, entregaConfirmada, estadoEntrega, sucursal, repartidor, direccion FROM entrega"
        parametros = ()
        if sucursal is not None:      # filtra por sucursal cuando se indica una
            consulta += " WHERE sucursal = %s"
            parametros = (sucursal,)
        self._cursor.execute(consulta + " ORDER BY codigo", parametros)
        return[Entrega(*fila) for fila in self._cursor.fetchall()]

    def pertenece_a_sucursal(self, codigo, sucursal):
        self._cursor.execute("SELECT COUNT(*) FROM entrega WHERE codigo = %s AND sucursal = %s", (codigo, sucursal))
        return self._cursor.fetchall()[0][0] > 0

    def consultar_disponibles_para_pedido(
        self, numPedido, sucursal=None, vendedor=None,
    ):
        filtro_vendedor = ""
        parametros = [numPedido]
        if vendedor is not None:
            filtro_vendedor = " AND v.numEmpleado = %s"
            parametros.append(vendedor)
        filtro_sucursal = ""
        if sucursal is not None:
            filtro_sucursal = " AND e.sucursal = %s"
            parametros.append(sucursal)
        consulta = f"""
            SELECT e.codigo, e.fechaEntrega, e.entregaConfirmada, e.estadoEntrega,
                   e.sucursal, e.repartidor, e.direccion, ee.descripcion,
                   CONCAT_WS(
                       ' ',
                       SUBSTRING_INDEX(TRIM(c.nombrePila), ' ', 1),
                       SUBSTRING_INDEX(TRIM(c.primerApell), ' ', 1)
                   ),
                   d.colonia
            FROM entrega AS e
            INNER JOIN estado_entrega AS ee ON ee.codigo = e.estadoEntrega
            INNER JOIN direccion AS d ON d.numDireccion = e.direccion
            INNER JOIN cliente AS c ON c.numCliente = d.cliente
            WHERE e.estadoEntrega = 'PEN'
              AND NOT EXISTS (
                  SELECT 1 FROM pedido AS p WHERE p.entrega = e.codigo
              )
              AND EXISTS (
                  SELECT 1 FROM pedido AS pedido_cliente
                  INNER JOIN vendedor AS v
                      ON v.numEmpleado = pedido_cliente.vendedor
                  WHERE pedido_cliente.numPedido = %s
                    AND pedido_cliente.cliente = d.cliente
                    AND pedido_cliente.estadoPedido = 'LIS'
                    AND pedido_cliente.entrega IS NULL
                    AND e.sucursal = v.sucursal
                    {filtro_vendedor}
              )
        """ + filtro_sucursal
        self._cursor.execute(consulta + " ORDER BY e.fechaEntrega, e.codigo", tuple(parametros))
        return [Entrega(*fila) for fila in self._cursor.fetchall()]

    @staticmethod
    def _scope_sql(sucursal=None, vendedor=None):
        clausulas = []
        parametros = []
        if sucursal is not None:
            clausulas.append("e.sucursal = %s")
            parametros.append(sucursal)
        if vendedor is not None:
            clausulas.append(
                """
                (
                    NOT EXISTS (
                        SELECT 1 FROM pedido AS p_sin_vinculo
                        WHERE p_sin_vinculo.entrega = e.codigo
                    )
                    OR EXISTS (
                        SELECT 1
                        FROM pedido AS p_vinculado
                        INNER JOIN vendedor AS v_vinculado
                            ON v_vinculado.numEmpleado = p_vinculado.vendedor
                        WHERE p_vinculado.entrega = e.codigo
                          AND p_vinculado.vendedor = %s
                          AND v_vinculado.sucursal = %s
                    )
                )
                """
            )
            parametros.extend((vendedor, sucursal))
        if not clausulas:
            return "", []
        return "".join(f" AND {clausula}" for clausula in clausulas), parametros

    def puede_modificar(self, codigo, *, sucursal, vendedor):
        scope, parametros_scope = self._scope_sql(sucursal, vendedor)
        consulta = f"""
            SELECT COUNT(*)
            FROM entrega AS e
            WHERE e.codigo = %s{scope}
        """
        self._cursor.execute(consulta, (codigo, *parametros_scope))
        return self._cursor.fetchone()[0] > 0

    def actualizar_fecha_entrega(
        self, codigo, fechaEntrega, *, sucursal, vendedor,
    ):
        scope, parametros_scope = self._scope_sql(sucursal, vendedor)
        consulta = "UPDATE entrega AS e SET e.fechaEntrega = %s WHERE e.codigo = %s" + scope
        self._cursor.execute(consulta, (fechaEntrega, codigo, *parametros_scope))
        self._conexion.commit()
        return self._cursor.rowcount > 0

    def actualizar_entrega_confirmada(
        self, codigo, entregaConfirmada, *, sucursal, vendedor,
    ):
        scope, parametros_scope = self._scope_sql(sucursal, vendedor)
        consulta = "UPDATE entrega AS e SET e.entregaConfirmada = %s WHERE e.codigo = %s" + scope
        self._cursor.execute(
            consulta, (entregaConfirmada, codigo, *parametros_scope),
        )
        self._conexion.commit()
        return self._cursor.rowcount > 0

    def actualizar_estado_entrega(
        self, codigo, estadoEntrega, *, sucursal, vendedor,
    ):
        scope, parametros_scope = self._scope_sql(sucursal, vendedor)
        consulta = "UPDATE entrega AS e SET e.estadoEntrega = %s WHERE e.codigo = %s" + scope
        self._cursor.execute(
            consulta, (estadoEntrega, codigo, *parametros_scope),
        )
        self._conexion.commit()
        return self._cursor.rowcount > 0

    def actualizar_sucursal(
        self, codigo, nueva_sucursal, *, sucursal, vendedor,
    ):
        if sucursal is not None and nueva_sucursal != sucursal:
            return False
        scope, parametros_scope = self._scope_sql(sucursal, vendedor)
        consulta = """
            UPDATE entrega AS e
            LEFT JOIN pedido AS p ON p.entrega = e.codigo
            LEFT JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            SET e.sucursal = %s
            WHERE e.codigo = %s
              AND (p.numPedido IS NULL OR v.sucursal = %s)
        """
        consulta += scope
        self._cursor.execute(
            consulta,
            (nueva_sucursal, codigo, nueva_sucursal, *parametros_scope),
        )
        self._conexion.commit()
        return self._cursor.rowcount > 0

    def actualizar_repartidor(
        self, codigo, repartidor, *, sucursal, vendedor,
    ):
        scope, parametros_scope = self._scope_sql(sucursal, vendedor)
        consulta = "UPDATE entrega AS e SET e.repartidor = %s WHERE e.codigo = %s" + scope
        self._cursor.execute(
            consulta, (repartidor, codigo, *parametros_scope),
        )
        self._conexion.commit()
        return self._cursor.rowcount > 0

    def actualizar_direccion(
        self, codigo, direccion, *, sucursal, vendedor,
    ):
        scope, parametros_scope = self._scope_sql(sucursal, vendedor)
        consulta = """
            UPDATE entrega AS e
            INNER JOIN direccion AS d ON d.numDireccion = %s
            LEFT JOIN pedido AS p ON p.entrega = e.codigo
            SET e.direccion = d.numDireccion
            WHERE e.codigo = %s
              AND (p.numPedido IS NULL OR p.cliente = d.cliente)
        """
        consulta += scope
        self._cursor.execute(
            consulta, (direccion, codigo, *parametros_scope),
        )
        self._conexion.commit()
        return self._cursor.rowcount > 0

    def eliminar(self, codigo, es_admin=False):
        if not es_admin:
            return False
        consulta = """
            DELETE e FROM entrega AS e
            WHERE e.codigo = %s
              AND NOT EXISTS (
                  SELECT 1 FROM pedido AS p WHERE p.entrega = e.codigo
              )
        """
        self._cursor.execute(consulta, (codigo,))
        self._conexion.commit()
        return self._cursor.rowcount > 0