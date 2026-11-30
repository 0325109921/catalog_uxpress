class Vendedor:
    def __init__ (self, numEmpleado:int, nombrePila:str, primerApell:str, segundoApell:str, dirCalle:str, dirNumero:str, dirColonia:str, sucursal, activo:bool = True) -> None:
        self._numEmpleado = numEmpleado
        self._nombrePila = nombrePila
        self._primerApell = primerApell
        self._segundoApell = segundoApell
        self._dirCalle = dirCalle
        self._dirNumero = dirNumero
        self._dirColonia = dirColonia
        self._activo = activo
        self._sucursal = sucursal

    @staticmethod
    def encabezado() -> str:
        return f"| {'ID empleado':<12} | {'Nombre':<10} | {'Primer apellido':<15} | {'Segundo apellido':<16} | {'Calle':<15} | {'Numero domicilio':<16} | {'Colonia':<20} | {'Estatus laboral':<15} | {'Codigo sucursal':<16} |"

    def __str__(self) -> str:
        segundo = self._segundoApell if self._segundoApell else "" # segundoApell puede ser NULL
        if self._activo == 1:
            activo = "Activo"
        else:
            activo="No activo"
        return f"| {self._numEmpleado:<12} | {self._nombrePila:<10} | {self._primerApell:<15} | {segundo:<16} | {self._dirCalle:<15} | {self._dirNumero:<16} | {self._dirColonia:<20} | {activo:<15} | {self._sucursal:<16} |"
