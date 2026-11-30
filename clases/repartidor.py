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
        return (
            f"| {'ID repartidor':<14} | {'Nombre completo':<28} | "
            f"{'Calle':<20} | {'Numero domicilio':<16} | "
            f"{'Colonia':<20} | {'Estatus laboral':<15} |"
        )

    def __str__(self)->str:
        nombre = " ".join(
            parte for parte in (
                self._nombrePila,
                self._primerApell,
                self._segundoApell,
            ) if parte
        )
        activo = "Activo" if self._activo == 1 else "No activo"
        return (
            f"| {self._numRepartidor:<14} | {nombre:<28} | "
            f"{self._dirCalle:<20} | {self._dirNumero:<16} | "
            f"{self._dirColonia:<20} | {activo:<15} |"
        )
