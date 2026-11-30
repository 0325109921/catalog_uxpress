""" Funciones de utilidad al momento de imprimir en consola"""
import os

_usuario_sesion = None


def establecer_contexto_sesion(usuario):
    global _usuario_sesion
    _usuario_sesion = usuario


def s():
    """ Imprime una linea vacia en consola.
        Usalo para separar textos """
    print("")

def l(n):
    """ Imprime una linea de '=' de una longitud de n carcateres """
    print("=" * n)

def sls(n):
    """ Imprime una linea vacia, una linea de '=' de una longitud de n carcateres y una linea vacia.
        Usalo para separar temas en un texto. """
    s()
    l(n)
    s()

def ms():
    """ Crea un espacio que al presionar enter avanza a la siguiente seccion """
    esperar = input("Presione para continuar...")

def encabezado(columnas):
    """ Imprime la fila de titulos de una tabla y una linea de '-' del mismo largo debajo.
        Recibe el texto que devuelve el metodo encabezado() de cada clase. """
    l(len(columnas))
    print(columnas)
    l(len(columnas))

def imprimir_tabla(columnas, filas, vacio = "No hay registros."):
    """ Imprime el encabezado y despues cada fila. Si no hay filas muestra el mensaje 'vacio'. """

    if not filas:
        l(len(columnas))
        print(vacio)
        l(len(columnas))
        return

    encabezado(columnas)
    for fila in filas:
        print(fila)
    l(len(columnas))

    
def limpiar_consola():
    """Borra lo que se haya impreso antes en la consola.
       Utilizalo para separar partes en un menu y asi limitar la vision de los datos"""
    os.system("cls" if os.name == "nt" else "clear")
    if _usuario_sesion is not None:
        tipo = {
            "ADMIN": "Administrador",
            "VENDEDOR": "Vendedor",
        }.get(_usuario_sesion.rol, _usuario_sesion.rol)
        sucursal = "Todas" if _usuario_sesion.es_admin() else (_usuario_sesion.sucursal or "Sin asignar")
        contexto = (
            f"Usuario: {_usuario_sesion.nombreUsuario} | "
            f"Tipo: {tipo} | Sucursal: {sucursal}"
        )
        print(contexto)
        print("-" * len(contexto))

""" Para utilizar limpirar_consola() de manera efectiva se debe colocar al principio de un submenu
    y utilizar ms() al final para permitir al usuario ver los resultados de sus acciones"""