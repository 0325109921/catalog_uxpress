class Cliente:
    def __init__(
        self,
        numCliente: int,
        nombrePila: str,
        primerApell: str,
        segundoApell: str,
        coloniaPrincipal: str = None,
        telefonoPrincipal: str = None,
    ) -> None:
        self._numCliente=numCliente
        self._nombrePila=nombrePila
        self._primerApell=primerApell
        self._segundoApell=segundoApell
        self._coloniaPrincipal=coloniaPrincipal
        self._telefonoPrincipal=telefonoPrincipal

    @staticmethod
    def encabezado()->str:
        return (
            f"| {'ID cliente':<11} | {'Nombre completo':<35} | "
            f"{'Colonia principal':<25} | {'Telefono principal':<18} |"
        )

    def __str__(self)->str:
        nombre_completo = " ".join(
            parte for parte in (
                self._nombrePila,
                self._primerApell,
                self._segundoApell,
            ) if parte
        )
        colonia = self._coloniaPrincipal or "-"
        telefono = self._telefonoPrincipal or "-"
        return (
            f"| {self._numCliente:<11} | {nombre_completo:<35} | "
            f"{colonia:<25} | {telefono:<18} |"
        )
