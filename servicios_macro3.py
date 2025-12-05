from typing import Dict, Any, List

from modelos import (
    AsignacionCursoEntrada,
    EventoProgresoEntrada,
    EstadoCursoSalida,
    EstadoAlumno,
)
import almacenamiento


def _calcular_nivel(puntos: int) -> str:
    """Calcula el nivel gamificado según los puntos acumulados."""
    if puntos >= 120:
        return "Oro"
    if puntos >= 60:
        return "Plata"
    return "Bronce"


def asignar_curso_a_alumnos(entrada: AsignacionCursoEntrada) -> EstadoCursoSalida:
    """
    Asigna un curso a un grupo de alumnos.

    Carga la propuesta original para obtener el nombre del curso,
    inicializa los puntos y guarda todo en almacenamiento.
    """

    registro_propuesta = almacenamiento.cargar_propuesta_curso(entrada.id_curso)
    if not registro_propuesta:
        raise ValueError(f"No existe propuesta para el curso con id '{entrada.id_curso}'.")

    propuesta = registro_propuesta.get("propuesta", {})
    nombre_curso = propuesta.get("curso_propuesto", "Curso sin nombre")

    alumnos_estado: List[Dict[str, Any]] = []
    for alumno in entrada.alumnos:
        alumnos_estado.append(
            {
                "nombre": alumno.nombre,
                "email": alumno.email,
                "puntos": 0,
                "nivel": "Bronce",
                "certificado_emitido": False,
                "nota_final": None,
                "eventos": [],
            }
        )

    datos_asignaciones: Dict[str, Any] = {
        "id_curso": entrada.id_curso,
        "nombre_curso": nombre_curso,
        "alumnos": alumnos_estado,
    }

    almacenamiento.guardar_asignaciones(entrada.id_curso, datos_asignaciones)

    alumnos_salida = [
        EstadoAlumno(
            nombre=a["nombre"],
            email=a["email"],
            puntos=a["puntos"],
            nivel=a["nivel"],
            certificado_emitido=a["certificado_emitido"],
            nota_final=a["nota_final"],
        )
        for a in alumnos_estado
    ]

    return EstadoCursoSalida(
        id_curso=entrada.id_curso,
        nombre_curso=nombre_curso,
        alumnos=alumnos_salida,
    )


def registrar_evento_progreso(entrada: EventoProgresoEntrada) -> EstadoCursoSalida:
    """
    Registra un evento de progreso (lección completada, evaluación aprobada, curso completado)
    y actualiza los puntos, nivel y certificado del alumno.
    """

    datos_asignaciones = almacenamiento.cargar_asignaciones(entrada.id_curso)
    if not datos_asignaciones:
        raise ValueError(f"No hay asignaciones registradas para el curso '{entrada.id_curso}'.")

    alumnos = datos_asignaciones.get("alumnos", [])
    alumno_encontrado = None

    for alumno in alumnos:
        if alumno.get("email") == entrada.email:
            alumno_encontrado = alumno
            break

    if not alumno_encontrado:
        raise ValueError(f"El alumno con email '{entrada.email}' no está asignado a este curso.")

    puntos_delta = 0

    if entrada.tipo_evento == "leccion_completada":
        puntos_delta = 10
    elif entrada.tipo_evento == "evaluacion_aprobada":
        puntos_delta = 30
    elif entrada.tipo_evento == "curso_completado":
        puntos_delta = 50
        if entrada.nota is not None and entrada.nota >= 14.0:
            alumno_encontrado["certificado_emitido"] = True
            alumno_encontrado["nota_final"] = entrada.nota

    puntos_delta += entrada.puntos_extra

    alumno_encontrado["puntos"] = alumno_encontrado.get("puntos", 0) + puntos_delta
    alumno_encontrado["nivel"] = _calcular_nivel(alumno_encontrado["puntos"])

    alumno_encontrado.setdefault("eventos", []).append(
        {
            "tipo_evento": entrada.tipo_evento,
            "puntos_delta": puntos_delta,
            "nota": entrada.nota,
        }
    )

    almacenamiento.guardar_asignaciones(entrada.id_curso, datos_asignaciones)

    almacenamiento.registrar_evento_progreso(
        entrada.id_curso,
        {
            "email": entrada.email,
            "tipo_evento": entrada.tipo_evento,
            "puntos_delta": puntos_delta,
            "nota": entrada.nota,
        },
    )

    alumnos_salida = [
        EstadoAlumno(
            nombre=a["nombre"],
            email=a["email"],
            puntos=a.get("puntos", 0),
            nivel=a.get("nivel", "Bronce"),
            certificado_emitido=a.get("certificado_emitido", False),
            nota_final=a.get("nota_final"),
        )
        for a in alumnos
    ]

    return EstadoCursoSalida(
        id_curso=datos_asignaciones.get("id_curso", entrada.id_curso),
        nombre_curso=datos_asignaciones.get("nombre_curso", "Curso sin nombre"),
        alumnos=alumnos_salida,
    )


def obtener_estado_curso(id_curso: str) -> EstadoCursoSalida:
    """
    Devuelve el estado completo de gamificación de un curso:
    lista de alumnos, puntos, nivel y certificados.
    """

    datos_asignaciones = almacenamiento.cargar_asignaciones(id_curso)
    if not datos_asignaciones:
        raise ValueError(f"No hay asignaciones registradas para el curso '{id_curso}'.")

    alumnos = datos_asignaciones.get("alumnos", [])
    alumnos_salida = [
        EstadoAlumno(
            nombre=a["nombre"],
            email=a["email"],
            puntos=a.get("puntos", 0),
            nivel=a.get("nivel", "Bronce"),
            certificado_emitido=a.get("certificado_emitido", False),
            nota_final=a.get("nota_final"),
        )
        for a in alumnos
    ]

    return EstadoCursoSalida(
        id_curso=datos_asignaciones.get("id_curso", id_curso),
        nombre_curso=datos_asignaciones.get("nombre_curso", "Curso sin nombre"),
        alumnos=alumnos_salida,
    )