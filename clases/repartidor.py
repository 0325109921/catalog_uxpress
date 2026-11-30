class Repartidor:
    def __init__(self, numRepartidor:int, nombrePila:str, primerApell:str, segundoApell:str, dirCalle:str, dirNumero:str, dirColonia:str, activo:bool = True) -> None:
        self._numRepartidor = numRepartidor
        self._nombrePila = nombrePila
        self._primerApell = primerApell
        self._segundoApell = segundoApell
        self._dirCalle = dirCalle
        self._dirNumero = dirNumero
        self._dirColonia = dirColonia
        self._activo = activo

    @staticmethod
    def encabezado()->str:
        return f"| {'ID repartidor':<14} | {'Nombre':<40} | {'Primer apellido':<30} | {'Segundo apellido':<30} | {'Calle':<30} | {'Numero domicilio':<30} | {'Colonia':<30} | {'Estatus laboral':<15} |"

    def __str__(self)->str:
        segundo = self._segundoApell if self._segundoApell else "" # segundoApell puede ser NULL

        if self._activo == 1:
            activo = "Activo"
        else:
            activo = "No activo"

        return f"| {self._numRepartidor:<14} | {self._nombrePila:<40} | {self._primerApell:<30} | {segundo:<30} | {self._dirCalle:<30} | {self._dirNumero:<30} | {self._dirColonia:<30} | {activo:<15} |"
