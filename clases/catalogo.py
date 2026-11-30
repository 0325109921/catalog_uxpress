class Catalogo:
    def __init__ (self, numCatalogo:int, nombre:str, vigenciaInicio:str, vigenciaFin:str, sucursal)->None:
        self._numCatalogo = numCatalogo
        self._nombre = nombre
        self._vigenciaInicio = vigenciaInicio
        self._vigenciaFin = vigenciaFin
        self._sucursal = sucursal

    @staticmethod
    def encabezado():
        return f"| {'ID catalogo':<12} | {'Nombre catalogo':<30} | {'Vigente desde':<14} | {'Vigente hasta':<14} | {'Codigo sucursal':<16} |"

    def __str__(self):
        fin = str(self._vigenciaFin) if self._vigenciaFin else "Sin fin" # vigenciaFin puede ser NULL
        return f"| {self._numCatalogo:<12} | {self._nombre:<30} | {str(self._vigenciaInicio):<14} | {fin:<14} | {self._sucursal:<16} |"