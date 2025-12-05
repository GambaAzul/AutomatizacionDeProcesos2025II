from typing import List, Dict, Optional, Literal
from pydantic import BaseModel, Field


class SolicitudCursoEntrada(BaseModel):
    """Entrada del Macroproceso 1: prompt del cliente y número de usuarios."""
    prompt_cliente: str = Field(..., description="Descripción libre de la necesidad de capacitación")
    numero_usuarios: int = Field(1, ge=1, description="Número estimado de participantes")


class PropuestaModulo(BaseModel):
    """Módulo del curso propuesto en el Macroproceso 1."""
    nombre_modulo: str
    lecciones: List[str]


class PropuestaCursoSalida(BaseModel):
    """
    Salida principal del Macroproceso 1.

    id_curso: identificador interno que servirá para enlazar con los demás macroprocesos.
    """
    id_curso: str
    curso_propuesto: str
    modulos: List[PropuestaModulo]
    precio_total: float
    moneda: str
    requiere_clarificacion: bool
    preguntas_clarificacion: List[str]
    entidades_detectadas: Dict[str, List[str]]
    precio_desglose: List[str]



class PreguntaEvaluacion(BaseModel):
    """Pregunta generada para evaluación de una lección."""
    tipo: Literal["multiple", "vf"] = Field(..., description="Tipo de pregunta: multiple o vf (verdadero/falso)")
    pregunta: str
    opciones: List[str] = Field(default_factory=list, description="Opciones para preguntas de opción múltiple")
    respuesta_correcta: str


class LeccionDetallada(BaseModel):
    """Lección enriquecida con objetivos, contenido y preguntas de evaluación."""
    nombre_leccion: str
    objetivos: List[str]
    contenido_markdown: str
    preguntas: List[PreguntaEvaluacion]


class ModuloDetallado(BaseModel):
    """Módulo fabricado con todas sus lecciones detalladas."""
    nombre_modulo: str
    lecciones: List[LeccionDetallada]


class CursoFabricado(BaseModel):
    """Resultado del Macroproceso 2: curso completamente fabricado."""
    id_curso: str
    curso_propuesto: str
    modulos: List[ModuloDetallado]



class AlumnoEntrada(BaseModel):
    """Datos mínimos de un alumno para asignación de curso."""
    nombre: str
    email: str


class AsignacionCursoEntrada(BaseModel):
    """Entrada para asignar un curso a un grupo de alumnos."""
    id_curso: str
    alumnos: List[AlumnoEntrada]


class EventoProgresoEntrada(BaseModel):
    """
    Evento de progreso para gamificación.

    tipo_evento:
        - leccion_completada
        - evaluacion_aprobada
        - curso_completado
    """
    id_curso: str
    email: str
    tipo_evento: Literal["leccion_completada", "evaluacion_aprobada", "curso_completado"]
    nota: Optional[float] = Field(default=None, description="Nota final si el evento es curso_completado")
    puntos_extra: int = Field(default=0, description="Puntos adicionales opcionales")


class EstadoAlumno(BaseModel):
    """Estado actual de un alumno dentro de un curso."""
    nombre: str
    email: str
    puntos: int
    nivel: Literal["Bronce", "Plata", "Oro"]
    certificado_emitido: bool
    nota_final: Optional[float]


class EstadoCursoSalida(BaseModel):
    """Resumen del estado de gamificación de un curso."""
    id_curso: str
    nombre_curso: str
    alumnos: List[EstadoAlumno]


class PatronesYBrechasSalida(BaseModel):
    """Salida del análisis inteligente de patrones y brechas de contenido."""
    resumen_general: str
    patrones_exitosos: List[str]
    brechas_contenido: List[str]
    recomendaciones: List[str]


class DashboardSalida(BaseModel):
    """Dashboard resumido del Macroproceso 4."""
    total_cursos_propuestos: int
    total_cursos_aprobados: int
    ingresos_estimados: float
    cursos_con_contenido: int
    cursos_con_asignaciones: int
    cursos_con_progreso: int
    analisis_inteligente: Optional[PatronesYBrechasSalida] = None