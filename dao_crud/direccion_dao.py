from clases.direccion import Direccion

class DireccionDAO:
    def __init__(self, conexion):
        self._conexion = conexion
        self._cursor = conexion.cursor()

    def agregar(self, direccion: Direccion, commit=True):
        # numDireccion es AUTO_INCREMENT: no se inserta, la BD lo asigna y se recupera con lastrowid
        consulta = "INSERT INTO direccion (calle, numero, colonia, cliente) VALUES (%s,%s,%s,%s)"
        self._cursor.execute(consulta, (direccion._calle, direccion._numero, direccion._colonia, direccion._cliente))
        if commit:
            self._conexion.commit()
        direccion._numDireccion = self._cursor.lastrowid
        return direccion._numDireccion

    def consultar_todas(self):
        consulta = """
            SELECT d.numDireccion, d.calle, d.numero, d.colonia, d.cliente,
                   CONCAT_WS(' ', c.nombrePila, c.primerApell, c.segundoApell)
            FROM direccion AS d
            LEFT JOIN cliente AS c ON c.numCliente = d.cliente
            ORDER BY d.numDireccion
        """
        self._cursor.execute(consulta)
        return[Direccion(*fila) for fila in self._cursor.fetchall()]
    
    def actualizar_calle(self, numDireccion, calle):
        consulta = "UPDATE direccion SET calle = %s WHERE numDireccion = %s"
        self._cursor.execute(consulta,(calle, numDireccion))
        self._conexion.commit()

    def actualizar_numero(self, numDireccion, numero):
        consulta = "UPDATE direccion SET numero = %s WHERE numDireccion = %s"
        self._cursor.execute(consulta,(numero, numDireccion))
        self._conexion.commit()

    def actualizar_colonia(self, numDireccion, colonia):
        consulta = "UPDATE direccion SET colonia = %s WHERE numDireccion = %s"
        self._cursor.execute(consulta,(colonia, numDireccion))
        self._conexion.commit()

    """
    cliente no tiene metodo actualizar porque Una dirección 
    registrada le pertenece a un cliente especifico: no se transfiere la casa de un cliente a otro.
    """
        
    def eliminar(self, numDireccion):
        consulta = "DELETE FROM direccion WHERE numDireccion = %s"
        self._cursor.execute(consulta, (numDireccion,))
        self._conexion.commit()