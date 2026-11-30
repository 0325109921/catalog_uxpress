from clases.ped_prod import Ped_Prod

class Ped_ProdDAO:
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

    def agregar(
        self, ped_prod: Ped_Prod, commit=True, *, vendedor, sucursal,
    ):
        scope, parametros_scope = self._scope_sql(vendedor, sucursal)
        consulta = f"""
            INSERT INTO ped_prod
                (pedido, catalogo, producto, cantidad, precioUnitario, importe)
            SELECT p.numPedido, p.catalogo, cp.producto, %s, cp.precio,
                   %s * cp.precio
            FROM pedido AS p
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            INNER JOIN cat_prod AS cp
                ON cp.catalogo = p.catalogo AND cp.producto = %s
            WHERE p.numPedido = %s
              AND p.catalogo = %s
              AND p.estadoPedido IN ('PEND', 'REG')
              AND NOT EXISTS (
                  SELECT 1 FROM pago AS pg WHERE pg.pedido = p.numPedido
              )
        """
        consulta += scope
        parametros = [
            ped_prod._cantidad, ped_prod._cantidad, ped_prod._producto,
            ped_prod._pedido, ped_prod._catalogo, *parametros_scope,
        ]
        self._cursor.execute(consulta, tuple(parametros))
        if self._cursor.rowcount == 0:
            return False
        if commit:
            self._conexion.commit()
        return True

    def consultar_todas(self):
        consulta = """
            SELECT pp.pedido, pp.catalogo, pp.producto, pp.cantidad,
                   pp.precioUnitario, pp.importe, p.nombre
            FROM ped_prod AS pp
            INNER JOIN producto AS p ON p.SKU = pp.producto
        """
        self._cursor.execute(consulta)
        return[Ped_Prod(*fila) for fila in self._cursor.fetchall()]
    
    def consultar_por_pedido(self, pedido):
        consulta = """
            SELECT pp.pedido, pp.catalogo, pp.producto, pp.cantidad,
                   pp.precioUnitario, pp.importe, p.nombre
            FROM ped_prod AS pp
            INNER JOIN producto AS p ON p.SKU = pp.producto
            WHERE pp.pedido = %s
            ORDER BY pp.producto
        """
        self._cursor.execute(consulta, (pedido,))
        return[Ped_Prod(*fila) for fila in self._cursor.fetchall()]

    def actualizar_cantidad(
        self, pedido, catalogo, producto, cantidad, *, vendedor, sucursal,
    ):
        scope, parametros_scope = self._scope_sql(vendedor, sucursal)
        consulta = f"""
            UPDATE ped_prod AS pp
            INNER JOIN pedido AS p ON p.numPedido = pp.pedido
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            SET pp.cantidad = %s, pp.importe = %s * pp.precioUnitario
            WHERE pp.pedido = %s AND pp.catalogo = %s AND pp.producto = %s
              AND p.estadoPedido IN ('PEND', 'REG')
              AND NOT EXISTS (
                  SELECT 1 FROM pago AS pg WHERE pg.pedido = p.numPedido
              )
        """ + scope
        self._cursor.execute(
            consulta,
            (cantidad, cantidad, pedido, catalogo, producto, *parametros_scope),
        )
        self._conexion.commit()
        return self._cursor.rowcount > 0

    def actualizar_precio_unitario(
        self, pedido, catalogo, producto, precioUnitario,
        *, vendedor, sucursal,
    ):
        scope, parametros_scope = self._scope_sql(vendedor, sucursal)
        consulta = f"""
            UPDATE ped_prod AS pp
            INNER JOIN pedido AS p ON p.numPedido = pp.pedido
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            INNER JOIN cat_prod AS cp
                ON cp.catalogo = p.catalogo AND cp.producto = pp.producto
            SET pp.precioUnitario = cp.precio,
                pp.importe = pp.cantidad * cp.precio
            WHERE pp.pedido = %s AND pp.catalogo = %s AND pp.producto = %s
              AND cp.precio = %s
              AND p.estadoPedido IN ('PEND', 'REG')
              AND NOT EXISTS (
                  SELECT 1 FROM pago AS pg WHERE pg.pedido = p.numPedido
              )
        """ + scope
        self._cursor.execute(
            consulta,
            (pedido, catalogo, producto, precioUnitario, *parametros_scope),
        )
        self._conexion.commit()
        return self._cursor.rowcount > 0

    def actualizar_importe(
        self, pedido, catalogo, producto, importe=None,
        *, vendedor, sucursal,
    ):
        scope, parametros_scope = self._scope_sql(vendedor, sucursal)
        consulta = f"""
            UPDATE ped_prod AS pp
            INNER JOIN pedido AS p ON p.numPedido = pp.pedido
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            SET pp.importe = pp.cantidad * pp.precioUnitario
            WHERE pp.pedido = %s AND pp.catalogo = %s AND pp.producto = %s
              AND p.estadoPedido IN ('PEND', 'REG')
              AND NOT EXISTS (
                  SELECT 1 FROM pago AS pg WHERE pg.pedido = p.numPedido
              )
        """ + scope
        self._cursor.execute(
            consulta, (pedido, catalogo, producto, *parametros_scope),
        )
        self._conexion.commit()
        return self._cursor.rowcount > 0
        
    def eliminar(self, pedido, catalogo, producto, *, vendedor, sucursal):
        scope, parametros_scope = self._scope_sql(vendedor, sucursal)
        consulta = f"""
            DELETE pp
            FROM ped_prod AS pp
            INNER JOIN pedido AS p ON p.numPedido = pp.pedido
            INNER JOIN vendedor AS v ON v.numEmpleado = p.vendedor
            WHERE pp.pedido = %s AND pp.catalogo = %s AND pp.producto = %s
              AND p.estadoPedido IN ('PEND', 'REG')
              AND NOT EXISTS (
                  SELECT 1 FROM pago AS pg WHERE pg.pedido = p.numPedido
              )
        """ + scope
        self._cursor.execute(
            consulta, (pedido, catalogo, producto, *parametros_scope),
        )
        self._conexion.commit()
        return self._cursor.rowcount > 0
    
    