from datetime import datetime # libreria para trabajar con fechas y horas
from decimal import Decimal, InvalidOperation
"""
El objetivo de este archivo es servir como escudo entre el teclado del usuario
y la base de datos: si alguien escribe letras donde va un número o una fecha inventada, 
el programa no se cae con un error

"""

def pedir_texto(mensaje: str, obligatorio: bool = True) -> str:
    while True:
        valor = input(mensaje).strip() # el .strip quita espacios accidentales al principio o al final
        if valor or not obligatorio:
            return valor
        print("Este campo no puede quedar vacio. Intenta de nuevo")


def pedir_entero(mensaje: str) -> int:
    while True:
        try:
            return int(input(mensaje).strip())
        except ValueError:
            print("Entrada invalida. Ingresa un numero entero")

def pedir_entero_positivo(mensaje: str) -> int:
    while True:
        valor = pedir_entero(mensaje)
        if valor > 0:
            return valor
        print("El valor debe ser un entero mayor que cero.")


def pedir_telefono(mensaje: str) -> str:
    while True:
        telefono = pedir_texto(mensaje)
        if len(telefono) == 10 and telefono.isascii() and telefono.isdigit():
            return telefono
        print("El telefono debe contener exactamente 10 digitos numericos (0-9).")


def pedir_flotante(mensaje: str) -> float:
    while True:
        try:
            return float(input(mensaje).strip())
        except ValueError:
            print("Entrada invalida. Ingresa un numero decimal (ejemplo: 15.67)")

def pedir_monto_positivo(mensaje: str) -> Decimal:
    while True:
        try:
            valor = Decimal(input(mensaje).strip())
            if not valor.is_finite() or valor <= 0:
                print("El monto debe ser mayor que cero.")
                continue
            monto = valor.quantize(Decimal("0.01"))
            if monto != valor:
                print("El monto puede tener como maximo dos decimales.")
                continue
            return monto
        except InvalidOperation:
            print("Entrada invalida. Ingresa un monto decimal (ejemplo: 15.67)")


def pedir_fecha(mensaje: str = "Fecha (AAAA-MM-DD): ") -> str: # es el formato de mysql estandar para las fechas (YYYY-MM-DD)
    while True:
        valor = input(mensaje).strip()
        try:
            datetime.strptime(valor, "%Y-%m-%d")
            return valor
        except ValueError:
            print("Formato inválido. Usa AAAA-MM-DD (ejemplo: 1997-07-10)")


def confirmar_accion(mensaje: str = "¿Confirmar operacion? (s/n): ") -> bool:
    while True:
        resp = input(mensaje).strip().lower() # el .lower ayuda convierte la respuesta eb minusculas
        if resp in ("s", "si", "sí"):
            return True
        if resp in ("n", "no"):
            return False
        print("Responde 's' para si o 'n' para no")