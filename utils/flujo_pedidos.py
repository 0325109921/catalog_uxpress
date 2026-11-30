ESTADOS_EDITABLES_PRODUCTOS = frozenset({"PEND", "REG"})
ESTADOS_TERMINALES_PEDIDO = frozenset({"ENT", "CAN"})


def puede_editar_productos(estado, tiene_pagos):
    return estado in ESTADOS_EDITABLES_PRODUCTOS and not tiene_pagos


def transicion_pedido_permitida(
    estado_actual,
    estado_nuevo,
    tiene_entrega,
    total_pagado,
    total_pedido,
):
    if estado_actual == estado_nuevo or estado_actual in ESTADOS_TERMINALES_PEDIDO:
        return False

    transiciones = {
        "PEND": {"REG", "PAG", "LIS", "CAN"},
        "REG": {"PEND", "PAG", "LIS", "CAN"},
        "PAG": {"LIS", "CAN"},
        "LIS": {"ENV", "CAN"},
        "ENV": {"ENT"},
    }
    if estado_nuevo not in transiciones.get(estado_actual, set()):
        return False
    if estado_nuevo == "PAG" and total_pagado != total_pedido:
        return False
    if estado_nuevo in {"ENV", "ENT"} and not tiene_entrega:
        return False
    return True
