class Estado_Entrega:
    def __init__ (self, codigo:str, descripcion:str) -> None:
        self._codigo = codigo
        self._descripcion = descripcion

    @staticmethod
    def encabezado()->str:
        return f"| {'Codigo del estado':<18} | {'Descripcion del estado':<50} |"

    def __str__(self)->str:
        return f"| {self._codigo:<18} | {self._descripcion:<50} |"
