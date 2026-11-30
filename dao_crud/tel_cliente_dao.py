from clases.tel_cliente import Tel_Cliente

class Tel_ClienteDAO:
    def __init__(self,conexion):
        self._conexion = conexion
        self._cursor = conexion.cursor()

    def agregar(self, tel_cliente: Tel_Cliente, commit=True):
        consulta = "INSERT INTO tel_cliente(cliente, numero, numTel) VALUES (%s,%s,%s)"
        self._cursor.execute(consulta, (tel_cliente._cliente, tel_cliente._numero, tel_cliente._numTel))
        if commit:
            self._conexion.commit()

    def consultar_todas(self):
        consulta = """
            SELECT tc.cliente, tc.numero, tc.numTel,
                   CONCAT_WS(' ', c.nombrePila, c.primerApell, c.segundoApell)
            FROM tel_cliente AS tc
            INNER JOIN cliente AS c ON c.numCliente = tc.cliente
            ORDER BY tc.cliente, tc.numero
        """
        self._cursor.execute(consulta)
        return[Tel_Cliente(*fila) for fila in self._cursor.fetchall()]
    
    def actualizar_num_tel(self, cliente, numero, numTel):
        consulta = "UPDATE tel_cliente SET numTel = %s WHERE cliente = %s AND numero = %s"
        self._cursor.execute(consulta, (numTel, cliente, numero))
        self._conexion.commit()

    def eliminar(self, cliente, numero):
        consulta = "DELETE FROM tel_cliente WHERE cliente = %s AND numero = %s"
        self._cursor.execute(consulta, (cliente, numero,))
        self._conexion.commit()
