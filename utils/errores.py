def mensaje_error_bd(error) -> str:
    codigo = getattr(error, "errno", None)
    mensajes = {
        1044: "La base de datos no permite realizar esta operación.",
        1045: "No se pudo iniciar sesión en la base de datos con la configuración actual.",
        1048: "Falta completar un dato obligatorio.",
        1049: "La base de datos configurada no existe.",
        1054: "La base de datos no reconoce un campo necesario. Contacta al administrador.",
        1062: "Ya existe un registro con esos datos; no se permiten duplicados.",
        1064: "No se pudo ejecutar la operación por un problema en la consulta. Contacta al administrador.",
        1146: "No se encontró una tabla necesaria en la base de datos. Contacta al administrador.",
        1205: "La base de datos está ocupada. Intenta la operación nuevamente.",
        1213: "La operación tuvo un conflicto con otra transacción. Intenta nuevamente.",
        1264: "Uno de los valores está fuera del rango permitido.",
        1292: "Una fecha o un valor tiene un formato no válido.",
        1364: "Falta un valor requerido para completar la operación.",
        1406: "Uno de los textos supera la longitud permitida.",
        1451: "No se puede eliminar el registro porque está relacionado con otros datos.",
        1452: "No se puede guardar porque uno de los registros relacionados no existe.",
        2002: "No fue posible conectar con la base de datos.",
        2003: "No fue posible conectar con la base de datos.",
        2013: "Se perdió la conexión con la base de datos.",
    }
    detalle = mensajes.get(
        codigo,
        "No se pudo completar la operación. Verifica los datos o contacta al administrador.",
    )
    codigo_texto = codigo if codigo is not None else "desconocido"
    return f"Error de base de datos (código {codigo_texto}): {detalle}"
