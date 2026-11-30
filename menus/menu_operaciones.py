from datetime import datetime
from decimal import Decimal
from mysql.connector import Error
from clases.pedido import Pedido
from clases.ped_prod import Ped_Prod
from clases.pago import Pago
from clases.entrega import Entrega
from clases.estado_pedido import Estado_Pedido
from clases.estado_entrega import Estado_Entrega
from clases.cliente import Cliente
from clases.vendedor import Vendedor
from clases.sucursal import Sucursal
from clases.repartidor import Repartidor
from clases.direccion import Direccion
from dao_crud.pedido_dao import PedidoDAO
from dao_crud.ped_prod_dao import Ped_ProdDAO
from dao_crud.pago_dao import PagoDAO
from dao_crud.entrega_dao import EntregaDAO
from dao_crud.estado_pedido_dao import Estado_PedidoDAO
from dao_crud.estado_entrega_dao import Estado_EntregaDAO
from dao_crud.catalogo_dao import CatalogoDAO
from dao_crud.cliente_dao import ClienteDAO
from dao_crud.vendedor_dao import VendedorDAO
from dao_crud.sucursal_dao import SucursalDAO
from dao_crud.repartidor_dao import RepartidorDAO
from dao_crud.direccion_dao import DireccionDAO
from dao_crud.tel_cliente_dao import Tel_ClienteDAO
from menus.menu_catalogos import listar_catalogos
from menus.menu_personas import registrar_cliente_rapido
from utils.autenticacion import ServicioAutenticacion
from utils.impresion import s, l, ms, limpiar_consola, encabezado, imprimir_tabla
from utils.validaciones import (
    pedir_texto,
    pedir_entero,
    pedir_entero_positivo,
    pedir_monto_positivo,
    confirmar_accion,
)
from utils.errores import mensaje_error_bd


# ==========================================
# FUNCIONES AUXILIARES DE CALCULO
# ==========================================
def recalcular_totales_pedido(
    num_pedido: int,
    pedido_dao: PedidoDAO,
    ped_prod_dao: Ped_ProdDAO,
    commit=True,
    vendedor=None,
    sucursal=None,
):
    """
    Suma las partidas de ped_prod para ese pedido y actualiza cantArticulos, subtotal, IVA y total
    """
    partidas = ped_prod_dao.consultar_por_pedido(num_pedido)
    total_articulos = 0
    subtotal = Decimal("0.00")

    for item in partidas:
        if item._pedido == num_pedido:
            total_articulos += int(item._cantidad)
            subtotal += Decimal(str(item._importe))

    subtotal = subtotal.quantize(Decimal("0.01"))
    iva = (subtotal * Decimal("0.16")).quantize(Decimal("0.01"))
    total = subtotal + iva

    if not pedido_dao.actualizar_totales(
        num_pedido, total_articulos, subtotal, iva, total,
        commit, vendedor=vendedor, sucursal=sucursal,
    ):
        raise ValueError(
            "No se pudieron actualizar los totales: el pedido ya no admite "
            "cambios o no tienes permiso para modificarlo."
        )
    print(f"Totales actualizados -> Articulos: {total_articulos} | Subtotal: ${subtotal:.2f} | IVA: ${iva:.2f} | Total: ${total:.2f}")


def vendedor_responsable(auth):
    usuario = auth.usuario_actual
    return usuario.numEmpleado if usuario.es_vendedor() else None


def vendedor_puede_editar_pedido(auth, pedido_dao, num_pedido, sucursal):
    usuario = auth.usuario_actual
    if usuario.es_admin():
        return True
    return (
        pedido_dao.pertenece_a_vendedor(num_pedido, usuario.numEmpleado)
        and pedido_dao.pertenece_a_sucursal(num_pedido, sucursal)
    )


# ==========================================
# SECCION 1: PEDIDOS Y DETALLE DE PRODUCTOS
# ==========================================
def listar_pedidos(pedido_dao: PedidoDAO, sucursal=None):
    """ Si se indica 'sucursal' solo muestra los pedidos de esa sucursal (usado para el vendedor) """
    lista = pedido_dao.consultar_todas(sucursal)
    s()
    l(len(Pedido.encabezado()))
    print(" LISTADO DE PEDIDOS")
    l(len(Pedido.encabezado()))
    imprimir_tabla(Pedido.encabezado(), lista, "No hay pedidos registrados.")
    return lista


def agregar_productos_a_pedido(
    num_pedido: int,
    num_catalogo: int,
    pedido_dao: PedidoDAO,
    ped_prod_dao: Ped_ProdDAO,
    catalogo_dao: CatalogoDAO,
    commit=True,
    vendedor=None,
    sucursal=None,
):
    """
    Permite capturar uno o varios productos dentro de un pedido y recalcula sus totales
    """
    if not pedido_dao.puede_editar_productos(
        num_pedido, vendedor=vendedor, sucursal=sucursal,
    ):
        print(
            "Este pedido ya no admite cambios en sus productos. Solo se pueden "
            "modificar pedidos pendientes/registrados que aún no tengan pagos."
        )
        return 0

    agregados = 0
    while True:
        print(f"\nProductos disponibles en catalogo #{num_catalogo}:")
        productos = catalogo_dao.lista_productos(num_catalogo)
        if not productos:
            print("Este catalogo no tiene productos asignados.")
            break
        imprimir_tabla(CatalogoDAO.encabezado_productos(), productos)

        sku = pedir_texto("\nSKU del producto a agregar (ej. P001): ").upper()
        precio_unit = catalogo_dao.precio_producto(num_catalogo, sku) # el precio sale del catalogo, no se captura
        if precio_unit is None:
            print(f"El SKU {sku} no esta en el catalogo #{num_catalogo}. Intenta de nuevo.")
            continue
        print(f"Precio unitario del catalogo: ${precio_unit:.2f}")
        cantidad = pedir_entero_positivo("Cantidad: ")
        importe = round(cantidad * precio_unit, 2)

        agregado = ped_prod_dao.agregar(
            Ped_Prod(num_pedido, num_catalogo, sku, cantidad, precio_unit, importe),
            commit,
            vendedor=vendedor,
            sucursal=sucursal,
        )
        if not agregado:
            raise ValueError(
                "No se pudo agregar el producto: el pedido cambió de estado, "
                "tiene pagos o no tienes permiso para modificarlo."
            )
        agregados += 1
        print(f"Producto {sku} agregado (Importe: ${importe:.2f}).")

        if not confirmar_accion("Deseas agregar otro producto a este pedido? (s/n): "):
            break

    if agregados > 0:
        recalcular_totales_pedido(
            num_pedido, pedido_dao, ped_prod_dao, commit, vendedor, sucursal,
        )
    return agregados


def gestionar_pedidos(
    conexion,
    auth: ServicioAutenticacion,
    pedido_dao: PedidoDAO,
    ped_prod_dao: Ped_ProdDAO,
    catalogo_dao: CatalogoDAO,
    cliente_dao: ClienteDAO,
    direccion_dao: DireccionDAO,
    tel_cliente_dao: Tel_ClienteDAO,
    vendedor_dao: VendedorDAO,
    estado_pedido_dao: Estado_PedidoDAO,
    entrega_dao: EntregaDAO,
):
    user = auth.usuario_actual
    sucursal = auth.sucursal_permitida() # None para ADMIN, codigo de sucursal para VENDEDOR
    vendedor_actor = vendedor_responsable(auth)

    while True:
        limpiar_consola()
        l(55)
        print(" GESTION DE PEDIDOS")
        l(55)
        print("1. Listar pedidos")
        print("2. Ver detalle de productos por pedido")
        print("3. Registrar nuevo pedido")
        print("4. Agregar productos a un pedido existente")
        print("5. Actualizar estado o entrega de pedido")
        print("6. Eliminar pedido (solo ADMIN)")
        print("0. Volver")

        op = input("\nElige una opcion: ").strip()

        try:
            if op == "1":
                listar_pedidos(pedido_dao, sucursal)
                ms()
            elif op == "2":
                pedidos_disponibles = listar_pedidos(pedido_dao, sucursal)
                num_ped = pedir_entero("\nNumero de pedido a consultar: ")
                pedido_seleccionado = next(
                    (pedido for pedido in pedidos_disponibles if pedido._numPedido == num_ped),
                    None,
                )
                if pedido_seleccionado is None:
                    print("No se encontro el pedido en la lista disponible.")
                    ms()
                    continue
                s()
                print("RESUMEN DEL PEDIDO")
                imprimir_tabla(Pedido.encabezado(), [pedido_seleccionado])
                partidas = ped_prod_dao.consultar_por_pedido(num_ped)
                if not partidas:
                    print("Ese pedido no tiene productos registrados.")
                else:
                    imprimir_tabla(Ped_Prod.encabezado(), partidas)
                ms()
            elif op == "3":
                fecha_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                print("\nCatalogos disponibles:")
                catalogos_vigentes = listar_catalogos(
                    catalogo_dao, sucursal, solo_vigentes=True,
                )
                if not catalogos_vigentes:
                    if sucursal is None:
                        print("No hay catalogos vigentes disponibles en ninguna sucursal.")
                    else:
                        print(
                            f"No hay catalogos disponibles y vigentes para la "
                            f"sucursal {sucursal}."
                        )
                    ms()
                    continue
                num_cat = pedir_entero("Numero de catalogo: ")
                if not catalogo_dao.esta_vigente(num_cat, sucursal):
                    print(
                        "Catalogo no disponible o fuera de vigencia. "
                        "Selecciona un catalogo vigente."
                    )
                    ms()
                    continue

                if user.es_vendedor() and user.numEmpleado is not None:
                    num_vend = user.numEmpleado
                    print(f"Vendedor asignado automaticamente: Empleado #{num_vend}")
                else:
                    print("\nVendedores disponibles:")
                    imprimir_tabla(Vendedor.encabezado(), vendedor_dao.consultar_todas())
                    num_vend = pedir_entero("Numero de empleado vendedor: ")

                estado_ped = "PEND"
                entrega_id = None

                print("\nClientes disponibles:")
                imprimir_tabla(Cliente.encabezado(), cliente_dao.consultar_todas())
                print("1. Seleccionar cliente existente | 2. Registrar cliente nuevo")
                opcion_cliente = input("Elige una opcion: ").strip()
                if opcion_cliente == "1":
                    num_cli = pedir_entero("Numero de cliente: ")
                elif opcion_cliente == "2":
                    num_cli = registrar_cliente_rapido(
                        conexion,
                        cliente_dao,
                        direccion_dao,
                        tel_cliente_dao,
                    )
                else:
                    print("Opcion no valida; se cancelo el registro del pedido.")
                    ms()
                    continue

                # El pedido y sus partidas se confirman juntos al terminar la captura.
                nuevo_pedido = Pedido(
                    None, fecha_actual, 1, 0.0, 0.0, 0.0,
                    num_cat, num_vend, estado_ped, entrega_id, num_cli
                )
                if conexion.in_transaction:
                    conexion.commit()
                conexion.start_transaction()
                transaccion_finalizada = False
                try:
                    num_ped = pedido_dao.agregar(
                        nuevo_pedido,
                        commit=False,
                        actor_vendedor=vendedor_actor,
                        sucursal=sucursal,
                    )
                    print(f"\nCaptura los productos del pedido #{num_ped}:")
                    agregados = agregar_productos_a_pedido(
                        num_ped,
                        num_cat,
                        pedido_dao,
                        ped_prod_dao,
                        catalogo_dao,
                        commit=False,
                        vendedor=vendedor_actor,
                        sucursal=sucursal,
                    )
                    if agregados:
                        conexion.commit()
                        transaccion_finalizada = True
                        print(f"\nPedido #{num_ped} registrado correctamente.")
                        print("Estado del pedido: Pendiente.")
                        print("La entrega se puede asignar despues desde la gestion de pedidos.")
                    else:
                        conexion.rollback()
                        transaccion_finalizada = True
                        print("\nSe cancelo el pedido porque no se registraron productos.")
                finally:
                    if not transaccion_finalizada:
                        conexion.rollback()
                ms()
            elif op == "4":

                listar_pedidos(pedido_dao, sucursal)
                num_ped = pedir_entero("\nNumero de pedido: ")
                if not vendedor_puede_editar_pedido(
                    auth, pedido_dao, num_ped, sucursal,
                ):
                    print("Solo el vendedor responsable o un administrador puede modificar este pedido.")
                    ms()
                    continue

                listar_catalogos(catalogo_dao, sucursal)
                num_cat = pedir_entero("\nIngrese el numero de catalogo del pedido: ")
                if conexion.in_transaction:
                    conexion.commit()
                conexion.start_transaction()
                transaccion_finalizada = False
                try:
                    agregados = agregar_productos_a_pedido(
                        num_ped,
                        num_cat,
                        pedido_dao,
                        ped_prod_dao,
                        catalogo_dao,
                        commit=False,
                        vendedor=vendedor_actor,
                        sucursal=sucursal,
                    )
                    if agregados:
                        conexion.commit()
                    else:
                        conexion.rollback()
                    transaccion_finalizada = True
                finally:
                    if not transaccion_finalizada:
                        conexion.rollback()
                ms()
            elif op == "5":
                pedidos_disponibles = listar_pedidos(pedido_dao, sucursal)
                num_ped = pedir_entero("\nNumero de pedido a actualizar: ")
                pedido_seleccionado = next(
                    (pedido for pedido in pedidos_disponibles if pedido._numPedido == num_ped),
                    None,
                )
                if pedido_seleccionado is None:
                    print("No se encontro el pedido en la lista disponible.")
                    ms()
                    continue
                if not vendedor_puede_editar_pedido(
                    auth, pedido_dao, num_ped, sucursal,
                ):
                    print("Solo el vendedor responsable o un administrador puede modificar este pedido.")
                    ms()
                    continue
                print("\nRESUMEN DEL PEDIDO SELECCIONADO")
                imprimir_tabla(Pedido.encabezado(), [pedido_seleccionado])
                if pedido_seleccionado._estadoPedido in {"ENT", "CAN"}:
                    print(
                        "1. Estado (bloqueado: pedido finalizado) | "
                        "2. Entrega (bloqueada: pedido finalizado)"
                    )
                elif pedido_seleccionado._entrega is not None:
                    print("1. Estado del pedido | 2. Entrega (ya asignada)")
                else:
                    print("1. Estado del pedido | 2. Asignar entrega (requiere estado LIS)")
                campo = input("Elige una opcion: ").strip()
                if campo == "1":
                    if pedido_seleccionado._estadoPedido in {"ENT", "CAN"}:
                        print("El pedido ya fue entregado o cancelado; su estado no se puede modificar.")
                        ms()
                        continue
                    imprimir_tabla(Estado_Pedido.encabezado(), estado_pedido_dao.consultar_todas())
                    nuevo_est = pedir_texto("Nuevo codigo de estado: ").upper()
                    if nuevo_est == pedido_seleccionado._estadoPedido:
                        print("El pedido ya tiene ese estado.")
                    elif pedido_dao.actualizar_estado_pedido(
                        num_ped,
                        nuevo_est,
                        vendedor=vendedor_actor,
                        sucursal=sucursal,
                    ):
                        print("Estado del pedido actualizado.")
                    else:
                        print(
                            "No se pudo actualizar el estado. Revisa la secuencia "
                            "permitida, el saldo si seleccionaste PAG y la entrega "
                            "asignada para ENV/ENT."
                        )
                elif campo == "2":
                    if pedido_seleccionado._estadoPedido in {"ENT", "CAN"}:
                        print("El pedido ya fue entregado o cancelado; no se puede asignar una entrega.")
                        ms()
                        continue
                    if pedido_seleccionado._entrega is not None:
                        print(
                            "El pedido ya tiene una entrega asignada. "
                            "Actualiza esa entrega desde la gestion de entregas."
                        )
                        ms()
                        continue
                    if pedido_seleccionado._estadoPedido != "LIS":
                        print("Cambia primero el estado del pedido a LIS (Listo para entrega).")
                        ms()
                        continue
                    entregas_disponibles = entrega_dao.consultar_disponibles_para_pedido(
                        num_ped,
                        sucursal,
                        vendedor_actor,
                    )
                    if not entregas_disponibles:
                        print(
                            "No hay entregas pendientes disponibles para este cliente "
                            "en la sucursal."
                        )
                        ms()
                        continue
                    imprimir_tabla(
                        Entrega.encabezado_asignacion(),
                        entregas_disponibles,
                        "No hay entregas pendientes disponibles para este cliente.",
                    )
                    cod_ent = pedir_entero("ID de entrega a asignar: ")
                    codigos_disponibles = {entrega._codigo for entrega in entregas_disponibles}
                    if cod_ent not in codigos_disponibles:
                        print("Selecciona un ID de entrega de la lista.")
                        ms()
                        continue
                    if pedido_dao.actualizar_entrega(
                        num_ped,
                        cod_ent,
                        vendedor=vendedor_actor,
                        sucursal=sucursal,
                    ):
                        print("Entrega vinculada al pedido.")
                    else:
                        print(
                            "No se pudo asignar la entrega. Verifica si el pedido "
                            "ya tiene una o fue entregado."
                        )
                else:
                    print("Opcion no valida.")
                ms()
            elif op == "6":
                if not user.es_admin():
                    print("Solo un administrador puede eliminar pedidos.")
                    ms()
                    continue
                listar_pedidos(pedido_dao)
                num_ped = pedir_entero("\nNumero de pedido a eliminar: ")
                if confirmar_accion("Seguro que deseas eliminar este pedido? (s/n): "):
                    if pedido_dao.eliminar(num_ped, es_admin=True):
                        print("Pedido eliminado.")
                    else:
                        print("No se encontro el pedido.")
                ms()
            elif op == "0":
                break
            else:
                print("Opcion no valida.")
                ms()
        except Error as e:
            print(f"\n{mensaje_error_bd(e)}")
            ms()
        except ValueError as e:
            print(f"\n{e}")
            ms()


# ==========================================
# SECCION 2: PAGOS
# ==========================================
def listar_pagos(pago_dao: PagoDAO, sucursal=None):
    """ Si se indica 'sucursal' solo muestra los pagos de pedidos de esa sucursal (usado para el vendedor) """
    lista = pago_dao.consultar_todas(sucursal)
    s()
    l(80)
    print(" REGISTRO DE PAGOS")
    l(80)


    """if not lista:
        print("No hay pagos registrados.")
        return
    encabezado(Pago.encabezado())
    for pg in lista:
        print(pg)"""
    imprimir_tabla(Pago.encabezado(), lista, "No hay pagos registrados.")


def gestionar_pagos(
    auth: ServicioAutenticacion,
    pago_dao: PagoDAO,
    pedido_dao: PedidoDAO,
):
    sucursal = auth.sucursal_permitida() # None para ADMIN, codigo de sucursal para VENDEDOR
    vendedor_actor = vendedor_responsable(auth)

    while True:
        limpiar_consola()
        l(50)
        print(" GESTION DE PAGOS")
        l(50)
        print("1. Listar pagos")
        print("2. Registrar nuevo pago")
        print("3. Actualizar concepto de pago")
        print("4. Eliminar pago (solo ADMIN)")
        print("0. Volver")

        op = input("\nElige una opcion: ").strip()

        try:
            if op == "1":
                listar_pagos(pago_dao, sucursal)
                ms()

            elif op == "2":
                listar_pedidos(pedido_dao, sucursal)
                num_ped = pedir_entero("\nIngrese el numero de pedido: ")
                if not vendedor_puede_editar_pedido(
                    auth, pedido_dao, num_ped, sucursal,
                ):
                    print("Solo el vendedor responsable o un administrador puede modificar este pedido.")
                    ms()
                    continue

                resumen = pago_dao.resumen_pedido(
                    num_ped, vendedor=vendedor_actor, sucursal=sucursal,
                )
                if resumen is None:
                    print("No se encontro el pedido.")
                    ms()
                    continue
                total_pedido, cliente_pedido, pagado, ultimo_pago = resumen
                saldo_actual = Decimal(total_pedido) - Decimal(pagado)
                if saldo_actual <= 0:
                    print("El pedido ya esta completamente pagado.")
                    ms()
                    continue

                concepto = pedir_texto("Concepto (ej. Anticipo pedido 1): ")
                fecha_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                print(f"Saldo pendiente del pedido: ${saldo_actual:.2f}")
                monto = pedir_monto_positivo("Monto pagado: ")
                if monto > saldo_actual:
                    print("El monto excede el saldo pendiente del pedido.")
                    ms()
                    continue
                num_pago = int(ultimo_pago) + 1
                saldo = saldo_actual - monto

                num_trans = pago_dao.agregar(
                    Pago(
                        None,
                        concepto,
                        fecha_actual,
                        monto,
                        num_pago,
                        saldo,
                        num_ped,
                        cliente_pedido,
                    ),
                    vendedor=vendedor_actor,
                    sucursal=sucursal,
                )
                print(f"\nPago registrado correctamente con el numero de transaccion {num_trans}.")
                ms()


            elif op == "3":
                listar_pagos(pago_dao, sucursal)
                num_trans = pedir_entero("\nNumero de transaccion a modificar: ")
                if not pago_dao.actualizar_concepto(
                    num_trans,
                    pedir_texto("Nuevo concepto: "),
                    vendedor=vendedor_actor,
                    sucursal=sucursal,
                ):
                    print("No se encontro el pago o no tienes permiso para modificarlo.")
                else:
                    print("Concepto del pago actualizado.")
                ms()
            elif op == "4":
                if not auth.usuario_actual.es_admin():
                    print("Solo un administrador puede eliminar pagos.")
                    ms()
                    continue
                listar_pagos(pago_dao)
                num_trans = pedir_entero("\nNumero de transaccion a eliminar: ")
                if confirmar_accion("Seguro que deseas eliminar este pago? (s/n): "):
                    if pago_dao.eliminar(num_trans, es_admin=True):
                        print("Pago eliminado; se recalcularon los saldos y numeros de pago.")
                    else:
                        print(
                            "No se encontro el pago o pertenece a un pedido que "
                            "ya no admite cambios."
                        )
                ms()
            elif op == "0":
                break
            else:
                print("Opcion no valida.")
                ms()
        except (Error, ValueError) as e:
            if isinstance(e, Error):
                mensaje = mensaje_error_bd(e)
            else:
                mensaje = f"No se pudo completar la operacion del pago: {e}"
            print(f"\n{mensaje}")
            ms()


# ==========================================
# SECCION 3: ENTREGAS
# ==========================================
def listar_entregas(entrega_dao: EntregaDAO, sucursal=None):
    """ Si se indica 'sucursal' solo muestra las entregas de esa sucursal (usado para el vendedor) """
    lista = entrega_dao.consultar_todas(sucursal)
    s()
    l(80)
    print(" LISTADO DE ENTREGAS")
    l(80)


    """if not lista:
        print("No hay entregas registradas.")
        return
    encabezado(Entrega.encabezado())
    for ent in lista:
        print(ent)"""
    imprimir_tabla(Entrega.encabezado(), lista, "No hay entregas registradas.")


def gestionar_entregas(
    auth: ServicioAutenticacion,
    entrega_dao: EntregaDAO,
    estado_entrega_dao: Estado_EntregaDAO,
    sucursal_dao: SucursalDAO,
    repartidor_dao: RepartidorDAO,
    direccion_dao: DireccionDAO,
):
    sucursal = auth.sucursal_permitida() # None para ADMIN, codigo de sucursal para VENDEDOR
    vendedor_actor = vendedor_responsable(auth)

    while True:
        limpiar_consola()
        l(50)
        print(" GESTION DE ENTREGAS")
        l(50)
        print("1. Listar entregas")
        print("2. Registrar nueva entrega")
        print("3. Actualizar estado, confirmacion o repartidor")
        print("4. Eliminar entrega (solo ADMIN)")
        print("0. Volver")

        op = input("\nElige una opcion: ").strip()

        try:
            if op == "1":
                listar_entregas(entrega_dao, sucursal)
                ms()
            elif op == "2":
                fecha_ent = pedir_texto("Fecha programada de entrega (AAAA-MM-DD): ")
                confirmada = 1 if confirmar_accion("Entrega confirmada? (s/n): ") else 0

                print("\nEstados de entrega disponibles:")
                imprimir_tabla(Estado_Entrega.encabezado(), estado_entrega_dao.consultar_todas())
                estado_ent = pedir_texto("Codigo de estado de entrega (ej. PEN): ").upper()

                if sucursal is not None:
                    cod_suc = sucursal
                    print(f"\nSucursal asignada automaticamente: {cod_suc}")
                else:
                    print("\nSucursales disponibles:")
                    imprimir_tabla(Sucursal.encabezado(), sucursal_dao.consultar_todas())
                    cod_suc = pedir_texto("Codigo de sucursal: ").upper()

                print("\nRepartidores disponibles:")
                imprimir_tabla(Repartidor.encabezado(), repartidor_dao.consultar_todas())
                num_rep = pedir_entero("Numero de repartidor: ")

                print("\nDirecciones disponibles:")
                imprimir_tabla(Direccion.encabezado(), direccion_dao.consultar_todas())
                num_dir = pedir_entero("Numero de direccion: ")

                codigo = entrega_dao.agregar(
                    Entrega(None, fecha_ent, confirmada, estado_ent, cod_suc, num_rep, num_dir),
                    sucursal=sucursal,
                )
                print(f"\nEntrega registrada correctamente con el codigo {codigo}.")
                ms()
            elif op == "3":
                listar_entregas(entrega_dao, sucursal)
                codigo = pedir_entero("\nCodigo de entrega a actualizar: ")
                if not entrega_dao.puede_modificar(
                    codigo, sucursal=sucursal, vendedor=vendedor_actor,
                ):
                    print(
                        "Esa entrega no pertenece a tu sucursal o está vinculada "
                        "a un pedido de otro vendedor."
                    )
                    ms()
                    continue
                print("1. Estado de entrega | 2. Confirmacion | 3. Repartidor | 4. Fecha entrega")
                campo = input("Campo a modificar: ").strip()
                if campo == "1":
                    imprimir_tabla(Estado_Entrega.encabezado(), estado_entrega_dao.consultar_todas())
                    entrega_dao.actualizar_estado_entrega(
                        codigo,
                        pedir_texto("Nuevo codigo de estado: ").upper(),
                        sucursal=sucursal,
                        vendedor=vendedor_actor,
                    )
                elif campo == "2":
                    entrega_dao.actualizar_entrega_confirmada(
                        codigo,
                        1 if confirmar_accion("Entrega confirmada? (s/n): ") else 0,
                        sucursal=sucursal,
                        vendedor=vendedor_actor,
                    )
                elif campo == "3":
                    imprimir_tabla(Repartidor.encabezado(), repartidor_dao.consultar_todas())
                    entrega_dao.actualizar_repartidor(
                        codigo,
                        pedir_entero("Nuevo numero de repartidor: "),
                        sucursal=sucursal,
                        vendedor=vendedor_actor,
                    )
                elif campo == "4":
                    entrega_dao.actualizar_fecha_entrega(
                        codigo,
                        pedir_texto("Nueva fecha (AAAA-MM-DD): "),
                        sucursal=sucursal,
                        vendedor=vendedor_actor,
                    )
                else:
                    print("Opcion no valida.")
                    ms()
                    continue
                print("Entrega actualizada.")
                ms()
            elif op == "4":
                if not auth.usuario_actual.es_admin():
                    print("Solo un administrador puede eliminar entregas.")
                    ms()
                    continue
                listar_entregas(entrega_dao)
                codigo = pedir_entero("\nCodigo de entrega a eliminar: ")
                if confirmar_accion("Seguro que deseas eliminar esta entrega? (s/n): "):
                    if entrega_dao.eliminar(codigo, es_admin=True):
                        print("Entrega eliminada.")
                    else:
                        print("No se encontro la entrega.")
                ms()
            elif op == "0":
                break
            else:
                print("Opcion no valida.")
                ms()
        except Error as e:
            print(f"\n{mensaje_error_bd(e)}")
            ms()


# ==========================================
# SECCION 4: CATALOGO DE ESTADOS (SOLO ADMIN)
# ==========================================
def gestionar_estados(estado_pedido_dao: Estado_PedidoDAO, estado_entrega_dao: Estado_EntregaDAO):
    while True:
        limpiar_consola()
        l(55)
        print(" CATALOGOS DE ESTADOS (PEDIDOS Y ENTREGAS)")
        l(55)
        print("1. Listar estados de pedido")
        print("2. Agregar estado de pedido")
        print("3. Listar estados de entrega")
        print("4. Agregar estado de entrega")
        print("0. Volver")

        op = input("\nElige una opcion: ").strip()

        try:
            if op == "1":
                imprimir_tabla(Estado_Pedido.encabezado(), estado_pedido_dao.consultar_todas())
                ms()
            elif op == "2":
                cod = pedir_texto("Codigo (3 letras, ej. DEV): ").upper()
                desc = pedir_texto("Descripcion: ")
                estado_pedido_dao.agregar(Estado_Pedido(cod, desc))
                print("Estado de pedido agregado.")
                ms()
            elif op == "3":
                imprimir_tabla(Estado_Entrega.encabezado(), estado_entrega_dao.consultar_todas())
                ms()
            elif op == "4":
                cod = pedir_texto("Codigo (3 letras, ej. RET): ").upper()
                desc = pedir_texto("Descripcion: ")
                estado_entrega_dao.agregar(Estado_Entrega(cod, desc))
                print("Estado de entrega agregado.")
                ms()
            elif op == "0":
                break
            else:
                print("Opcion no valida.")
                ms()
        except Error as e:
            print(f"\n{mensaje_error_bd(e)}")
            ms()


# ==========================================
# MENU PRINCIPAL DEL MODULO
# ==========================================
def menu_operaciones(conexion, auth: ServicioAutenticacion):
    pedido_dao = PedidoDAO(conexion)
    ped_prod_dao = Ped_ProdDAO(conexion)
    pago_dao = PagoDAO(conexion)
    entrega_dao = EntregaDAO(conexion)
    estado_pedido_dao = Estado_PedidoDAO(conexion)
    estado_entrega_dao = Estado_EntregaDAO(conexion)
    catalogo_dao = CatalogoDAO(conexion)
    cliente_dao = ClienteDAO(conexion)
    vendedor_dao = VendedorDAO(conexion)
    sucursal_dao = SucursalDAO(conexion)
    repartidor_dao = RepartidorDAO(conexion)
    direccion_dao = DireccionDAO(conexion)
    tel_cliente_dao = Tel_ClienteDAO(conexion)

    es_admin = auth.usuario_actual.es_admin()

    while True:
        limpiar_consola()
        l(50)
        print(" MODULO: PEDIDOS, PAGOS Y ENTREGAS")
        l(50)
        print("1. Pedidos y Detalle de Productos")
        print("2. Pagos")
        print("3. Entregas")
        if es_admin:
            print("4. Configurar Estados de Pedido y Entrega")
        print("0. Volver al menu principal")

        op = input("\nElige una opcion: ").strip()
        if op == "1":
            gestionar_pedidos(
                conexion, auth, pedido_dao, ped_prod_dao, catalogo_dao,
                cliente_dao, direccion_dao, tel_cliente_dao,
                vendedor_dao, estado_pedido_dao, entrega_dao
            )
        elif op == "2":
            gestionar_pagos(auth, pago_dao, pedido_dao)
        elif op == "3":
            gestionar_entregas(
                auth, entrega_dao, estado_entrega_dao,
                sucursal_dao, repartidor_dao, direccion_dao
            )
        elif op == "4" and es_admin:
            gestionar_estados(estado_pedido_dao, estado_entrega_dao)
        elif op == "0":
            break
        else:
            print("Opcion no valida.")
            ms()