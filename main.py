import os
import uuid
import math
import io
import csv
from typing import List, Dict, Any, Optional, Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

# IA con Gemini vía LangChain
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser


load_dotenv()

modelo_llm = ChatGoogleGenerativeAI(
    model=os.getenv("GEMINI_MODEL_NAME", "gemini-2.5-flash-lite"),
    temperature=0.2,
)
parser_json = JsonOutputParser()


class SolicitudCursoEntrada(BaseModel):
    prompt_cliente: str
    numero_usuarios: int = 1


class PropuestaModulo(BaseModel):
    nombre_modulo: str
    lecciones: List[str]


class PropuestaCursoSalida(BaseModel):
    id_curso: str
    curso_propuesto: str
    modulos: List[PropuestaModulo]
    precio_total: float
    moneda: str
    requiere_clarificacion: bool
    preguntas_clarificacion: List[str]
    entidades_detectadas: Dict[str, List[str]]
    precio_desglose: List[str]
    estado: str


class CursoFabricado(BaseModel):
    id_curso: str
    curso_propuesto: str
    modulos: List[PropuestaModulo]
    estado: str
    objetivos_generales: List[str]
    recursos_generados: List[str]


class AlumnoEntrada(BaseModel):
    nombre: str
    correo: str


class AsignacionCursoEntrada(BaseModel):
    id_curso: str
    alumnos: List[AlumnoEntrada]


class EventoCurso(BaseModel):
    id_curso: str
    tipo_evento: Literal[
        "inicio_curso",
        "fin_curso",
        "leccion_completada",
        "pago_fallido",
        "soporte_l2",
    ]
    nota_final: Optional[float] = None


class EstadoCurso(BaseModel):
    id_curso: str
    curso_propuesto: str
    alumnos_inscritos: int
    alumnos_finalizados: int
    tasa_completitud: float
    calificacion_promedio: float
    eventos_registrados: int


class Macro4SaludSistema(BaseModel):
    cursos_online: int
    cursos_fabricados: int
    pipelines_fallidos: int


class Macro4WidgetNegocio(BaseModel):
    ingresos_mes_estimados: float
    nuevos_clientes: int
    tasa_conversion_configurador: float


class Macro4Alertas(BaseModel):
    pagos_fallidos: int
    tickets_soporte_abiertos: int
    brechas_contenido: int


class Macro4Dashboard(BaseModel):
    resumen_general: str
    salud_sistema: Macro4SaludSistema
    widgets_negocio: Macro4WidgetNegocio
    alertas: Macro4Alertas
    patrones_exitosos: List[str]
    brechas_contenido: List[str]
    recomendaciones: List[str]



CURSOS_PROPUESTOS: Dict[str, PropuestaCursoSalida] = {}
CURSOS_FABRICADOS: Dict[str, CursoFabricado] = {}
ASIGNACIONES: List[AsignacionCursoEntrada] = []
EVENTOS: List[EventoCurso] = []

ALUMNOS_POR_CURSO: Dict[str, List[AlumnoEntrada]] = {}
ESTADISTICAS_CURSO: Dict[str, Dict[str, Any]] = {}


biblioteca_habilidades = {
    "ventas": {
        "habilidades_blandas": ["comunicación", "negociación", "empatía"],
        "habilidades_tecnicas": ["crm", "prospectar clientes", "manejo de objeciones"],
    },
    "soporte": {
        "habilidades_blandas": ["escucha activa", "orientación al cliente"],
        "habilidades_tecnicas": ["mesa de ayuda", "tickets", "herramientas de soporte"],
    },
    "lms": {
        "habilidades_blandas": [],
        "habilidades_tecnicas": ["uso de lms", "gestión de cursos en lms"],
    },
}


def mapear_habilidades(entidades: Dict[str, Any]) -> Dict[str, List[str]]:
    audiencia = entidades.get("audiencia", []) or []
    hab_blandas = entidades.get("habilidades_blandas", []) or []
    hab_tecnicas = entidades.get("habilidades_tecnicas", []) or []
    competencias = entidades.get("competencias", []) or []

    texto_completo = " ".join(
        audiencia + hab_blandas + hab_tecnicas + competencias
    ).lower()

    for palabra, categorias in biblioteca_habilidades.items():
        if palabra in texto_completo:
            for hb in categorias.get("habilidades_blandas", []):
                if hb not in hab_blandas:
                    hab_blandas.append(hb)
            for ht in categorias.get("habilidades_tecnicas", []):
                if ht not in hab_tecnicas:
                    hab_tecnicas.append(ht)

    return {
        "audiencia": audiencia,
        "habilidades_blandas": hab_blandas,
        "habilidades_tecnicas": hab_tecnicas,
        "competencias": competencias,
    }



prompt_entidades = ChatPromptTemplate.from_template(
    """
Eres un asistente para un centro de capacitación empresarial.

Analiza la siguiente descripción del cliente y extrae:

- audiencia (¿a quién va dirigido el curso?)
- habilidades_blandas (máx 8)
- habilidades_tecnicas (máx 12)
- competencias (si aplica)

Responde únicamente en JSON válido, usando este formato EXACTO:

{{
  "audiencia": [...],
  "habilidades_blandas": [...],
  "habilidades_tecnicas": [...],
  "competencias": [...]
}}

Descripción del cliente:
```{texto_cliente}```
"""
)
cadena_entidades = prompt_entidades | modelo_llm | parser_json


prompt_clarificacion = ChatPromptTemplate.from_template(
    """
Eres un consultor de capacitación. Con base en la descripción y las entidades detectadas,
decide si hace falta pedir aclaraciones.

Devuelve JSON con este formato:

{{
  "requiere_clarificacion": true/false,
  "preguntas_clarificacion": ["...", "..."]
}}

Reglas:
- Marca requiere_clarificacion como true si faltan datos clave (audiencia, nivel, herramientas, duración deseada, modalidad, etc.).
- Si todo está razonablemente claro, pon false y deja preguntas_clarificacion como lista vacía.

Descripción del cliente:
```{texto_cliente}```

Entidades detectadas (JSON):
```{entidades_detectadas}```
"""
)
cadena_clarificacion = prompt_clarificacion | modelo_llm | parser_json


prompt_syllabus = ChatPromptTemplate.from_template(
    """
Eres un diseñador instruccional senior de un centro de capacitación corporativo.

Con base en la descripción del cliente, las entidades detectadas y las aclaraciones,
arma un borrador de syllabus para un curso.

Responde SOLO en JSON válido con este formato EXACTO:

{{
  "curso_propuesto": "título enfocado al contexto del cliente",
  "modulos": [
    {{
      "nombre_modulo": "Módulo 1: ...",
      "lecciones": [
        "Lección 1.1: ...",
        "Lección 1.2: ..."
      ]
    }}
  ]
}}

Descripción del cliente:
```{texto_cliente}```

Entidades detectadas (JSON):
```{entidades_detectadas}```

¿Requiere clarificación?: {requiere_clarificacion}

Preguntas de clarificación:
```{preguntas_clarificacion}```
"""
)
cadena_syllabus = prompt_syllabus | modelo_llm | parser_json



def calcular_precio(
    modulos: List[Dict[str, Any]], numero_usuarios: int
) -> (float, List[str]):
    """Calcula el precio con más variabilidad según número de usuarios."""
    cantidad_modulos = len(modulos)
    cantidad_lecciones = sum(len(m.get("lecciones", [])) for m in modulos)

    if numero_usuarios <= 8: # Factor por tamaño de grupo
        factor_tamano = 0.9
    elif numero_usuarios <= 15:
        factor_tamano = 1.0
    elif numero_usuarios <= 30:
        factor_tamano = 1.15
    elif numero_usuarios <= 60:
        factor_tamano = 1.3
    else:
        factor_tamano = 1.45

    precio_base_modulos = cantidad_modulos * 380.0 * factor_tamano
    precio_base_lecciones = cantidad_lecciones * 65.0 * factor_tamano

    if numero_usuarios <= 10: # Precio por usuario escalonado
        precio_usuarios = numero_usuarios * 22.0
    elif numero_usuarios <= 25:
        precio_usuarios = numero_usuarios * 19.0
    elif numero_usuarios <= 50:
        precio_usuarios = numero_usuarios * 16.0
    else:
        precio_usuarios = numero_usuarios * 13.0

    precio_total = precio_base_modulos + precio_base_lecciones + precio_usuarios

    desglose = [
        f"S/ {precio_base_modulos:.2f} por diseño de {cantidad_modulos} módulo(s) de contenido.",
        f"S/ {precio_base_lecciones:.2f} por preparación de {cantidad_lecciones} lección(es) prácticas y teóricas.",
        f"S/ {precio_usuarios:.2f} por licencia y materiales para {numero_usuarios} participante(s).",
    ]

    return round(precio_total, 2), desglose


def generar_id_curso() -> str:
    return uuid.uuid4().hex[:8]



app = FastAPI(
    title="Centro de Capacitación Ultra-Automatizado",
    description="API de prueba para los Macroprocesos 1-4",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="frontend"), name="static")


@app.get("/")
def servir_frontend():
    return FileResponse("frontend/index.html")


@app.get("/dashboard")
def servir_dashboard():
    return FileResponse("frontend/dashboard.html")



@app.post("/macro1/propuesta", response_model=PropuestaCursoSalida) # Macrp1
def generar_propuesta_curso(datos: SolicitudCursoEntrada) -> PropuestaCursoSalida:
    try:
        entidades = cadena_entidades.invoke({"texto_cliente": datos.prompt_cliente})
        entidades = mapear_habilidades(entidades)

        resultado_clarificacion = cadena_clarificacion.invoke(
            {
                "texto_cliente": datos.prompt_cliente,
                "entidades_detectadas": entidades,
            }
        )
        requiere_clarificacion = bool(
            resultado_clarificacion.get("requiere_clarificacion", False)
        )
        preguntas_clarificacion = resultado_clarificacion.get(
            "preguntas_clarificacion", []
        )

        syllabus = cadena_syllabus.invoke(
            {
                "texto_cliente": datos.prompt_cliente,
                "entidades_detectadas": entidades,
                "requiere_clarificacion": requiere_clarificacion,
                "preguntas_clarificacion": "\n".join(preguntas_clarificacion),
            }
        )

        precio_total, desglose = calcular_precio(
            syllabus.get("modulos", []), datos.numero_usuarios
        )

        id_curso = generar_id_curso()

        propuesta = PropuestaCursoSalida(
            id_curso=id_curso,
            curso_propuesto=syllabus.get("curso_propuesto", "Curso propuesto"),
            modulos=[
                PropuestaModulo(
                    nombre_modulo=m.get("nombre_modulo", ""),
                    lecciones=m.get("lecciones", []),
                )
                for m in syllabus.get("modulos", [])
            ],
            precio_total=precio_total,
            moneda="PEN",
            requiere_clarificacion=requiere_clarificacion,
            preguntas_clarificacion=preguntas_clarificacion,
            entidades_detectadas=entidades,
            precio_desglose=desglose,
            estado="propuesto",
        )

        CURSOS_PROPUESTOS[id_curso] = propuesta
        ESTADISTICAS_CURSO[id_curso] = {
            "alumnos_inscritos": 0,
            "alumnos_finalizados": 0,
            "calificacion_acumulada": 0.0,
            "evaluaciones": 0,
        }

        return propuesta

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error al generar propuesta: {str(e)}"
        )



@app.post("/macro2/fabricar/{id_curso}", response_model=CursoFabricado) # Macro 2
def fabricar_curso(id_curso: str) -> CursoFabricado:
    if id_curso not in CURSOS_PROPUESTOS:
        raise HTTPException(status_code=404, detail="Curso no encontrado")

    propuesta = CURSOS_PROPUESTOS[id_curso]
    propuesta.estado = "fabricado"

    objetivos = [
        "Que los participantes dominen los conceptos clave del programa.",
        "Que puedan aplicar lo aprendido en casos reales de su empresa.",
    ]
    recursos = [
        "Guías en PDF generadas automáticamente.",
        "Slides de apoyo para cada módulo.",
        "Banco de preguntas para evaluaciones rápidas.",
    ]

    curso_fabricado = CursoFabricado(
        id_curso=id_curso,
        curso_propuesto=propuesta.curso_propuesto,
        modulos=propuesta.modulos,
        estado="fabricado",
        objetivos_generales=objetivos,
        recursos_generados=recursos,
    )

    CURSOS_FABRICADOS[id_curso] = curso_fabricado
    return curso_fabricado



@app.post("/macro3/asignar") # Macro 3
def asignar_curso_usuarios(datos: AsignacionCursoEntrada):
    if datos.id_curso not in CURSOS_FABRICADOS:
        raise HTTPException(status_code=404, detail="Curso no fabricado")

    ASIGNACIONES.append(datos)

    lista_alumnos = ALUMNOS_POR_CURSO.get(datos.id_curso, [])
    lista_alumnos.extend(datos.alumnos)
    ALUMNOS_POR_CURSO[datos.id_curso] = lista_alumnos

    stats = ESTADISTICAS_CURSO.get(datos.id_curso, {})
    stats.setdefault("alumnos_inscritos", 0)
    stats["alumnos_inscritos"] += len(datos.alumnos)
    ESTADISTICAS_CURSO[datos.id_curso] = stats

    curso = CURSOS_FABRICADOS[datos.id_curso]
    curso.estado = "online"
    CURSOS_FABRICADOS[datos.id_curso] = curso

    return {
        "mensaje": "Curso asignado correctamente",
        "id_curso": datos.id_curso,
        "alumnos_asignados": len(datos.alumnos),
    }


@app.post("/macro3/evento")
def registrar_evento(evento: EventoCurso):
    if evento.id_curso not in CURSOS_FABRICADOS:
        raise HTTPException(status_code=404, detail="Curso no fabricado")

    EVENTOS.append(evento)

    stats = ESTADISTICAS_CURSO.get(evento.id_curso, {})
    stats.setdefault("alumnos_inscritos", 0)
    stats.setdefault("alumnos_finalizados", 0)
    stats.setdefault("calificacion_acumulada", 0.0)
    stats.setdefault("evaluaciones", 0)

    if evento.tipo_evento == "fin_curso":
        stats["alumnos_finalizados"] += 1
        if evento.nota_final is not None:
            stats["calificacion_acumulada"] += float(evento.nota_final)
            stats["evaluaciones"] += 1

    ESTADISTICAS_CURSO[evento.id_curso] = stats

    return {"mensaje": "Evento registrado", "evento": evento}


@app.get("/macro3/estado/{id_curso}", response_model=EstadoCurso)
def obtener_estado_curso(id_curso: str) -> EstadoCurso:
    if id_curso not in CURSOS_FABRICADOS:
        raise HTTPException(status_code=404, detail="Curso no fabricado")

    stats = ESTADISTICAS_CURSO.get(id_curso, {})
    alumnos_inscritos = stats.get("alumnos_inscritos", 0)
    alumnos_finalizados = stats.get("alumnos_finalizados", 0)
    evaluaciones = stats.get("evaluaciones", 0)
    calif_acum = stats.get("calificacion_acumulada", 0.0)

    tasa_completitud = (
        round(alumnos_finalizados / alumnos_inscritos, 2)
        if alumnos_inscritos > 0
        else 0.0
    )
    calificacion_prom = (
        round(calif_acum / evaluaciones, 2) if evaluaciones > 0 else 0.0
    )

    curso = CURSOS_FABRICADOS[id_curso]

    return EstadoCurso(
        id_curso=id_curso,
        curso_propuesto=curso.curso_propuesto,
        alumnos_inscritos=alumnos_inscritos,
        alumnos_finalizados=alumnos_finalizados,
        tasa_completitud=tasa_completitud,
        calificacion_promedio=calificacion_prom,
        eventos_registrados=len([e for e in EVENTOS if e.id_curso == id_curso]),
    )



@app.get("/macro4/dashboard", response_model=Macro4Dashboard) # Macro 4
def obtener_dashboard() -> Macro4Dashboard:
    cursos_fabricados = len(CURSOS_FABRICADOS)
    cursos_online = sum(1 for c in CURSOS_FABRICADOS.values() if c.estado == "online")
    pipelines_fallidos = 0

    salud = Macro4SaludSistema(
        cursos_online=cursos_online,
        cursos_fabricados=cursos_fabricados,
        pipelines_fallidos=pipelines_fallidos,
    )

    propuestas_total = len(CURSOS_PROPUESTOS)
    cursos_contenido = len(CURSOS_FABRICADOS)

    if propuestas_total > 0:
        tasa_conversion = round((cursos_contenido / propuestas_total) * 100, 2)
    else:
        tasa_conversion = 0.0

    ingresos_estimados = 0.0
    nuevos_clientes = 0

    for curso_id, stats in ESTADISTICAS_CURSO.items():
        alumnos = stats.get("alumnos_inscritos", 0)
        ingresos_estimados += alumnos * 100.0
        if alumnos > 0:
            nuevos_clientes += 1

    widgets = Macro4WidgetNegocio(
        ingresos_mes_estimados=round(ingresos_estimados, 2),
        nuevos_clientes=nuevos_clientes,
        tasa_conversion_configurador=tasa_conversion,
    )

    pagos_fallidos = sum(1 for e in EVENTOS if e.tipo_evento == "pago_fallido")
    tickets_soporte = sum(1 for e in EVENTOS if e.tipo_evento == "soporte_l2")

    brechas = 0
    brechas_detalle: List[str] = []
    patrones_exitosos: List[str] = []

    for curso_id, stats in ESTADISTICAS_CURSO.items():
        alumnos_inscritos = stats.get("alumnos_inscritos", 0)
        alumnos_finalizados = stats.get("alumnos_finalizados", 0)
        evaluaciones = stats.get("evaluaciones", 0)
        calif_acum = stats.get("calificacion_acumulada", 0.0)

        calif_prom = calif_acum / evaluaciones if evaluaciones > 0 else 0.0
        tasa_comp = (
            alumnos_finalizados / alumnos_inscritos
            if alumnos_inscritos > 0
            else 0.0
        )

        curso = CURSOS_FABRICADOS.get(curso_id)

        if curso and calif_prom >= 16 and tasa_comp >= 0.7:
            patrones_exitosos.append(
                f"Curso '{curso.curso_propuesto}' con buena retención "
                f"(tasa de completitud ~{tasa_comp:.0%}) y nota promedio {calif_prom:.1f}."
            )
        elif curso and (calif_prom > 0 or tasa_comp > 0):
            brechas += 1
            brechas_detalle.append(
                f"Curso '{curso.curso_propuesto}' con nota promedio "
                f"{calif_prom:.1f} y tasa de completitud {tasa_comp:.0%}."
            )

    alertas = Macro4Alertas(
        pagos_fallidos=pagos_fallidos,
        tickets_soporte_abiertos=tickets_soporte,
        brechas_contenido=brechas,
    )

    recomendaciones: List[str] = []

    if cursos_online == 0:
        recomendaciones.append(
            "Publicar al menos un curso online y asignarlo a un grupo piloto de alumnos."
        )
    if brechas > 0:
        recomendaciones.append(
            "Revisar los cursos marcados con brechas de contenido y ajustar ejemplos, casos prácticos y evaluaciones."
        )
    if pagos_fallidos > 0:
        recomendaciones.append(
            "Revisar la integración con la pasarela de pagos y contactar a los clientes con pagos rechazados."
        )
    if not recomendaciones:
        recomendaciones.append(
            "El ecosistema de cursos se ve saludable. Mantener la estrategia actual y seguir monitoreando mensualmente."
        )

    resumen = (
        f"Actualmente hay {cursos_fabricados} curso(s) fabricado(s), "
        f"de los cuales {cursos_online} está(n) online. "
        f"Se estiman ingresos del mes por S/ {ingresos_estimados:.2f} "
        f"y una tasa de conversión del configurador de {tasa_conversion:.2f}%."
    )

    return Macro4Dashboard(
        resumen_general=resumen,
        salud_sistema=salud,
        widgets_negocio=widgets,
        alertas=alertas,
        patrones_exitosos=patrones_exitosos,
        brechas_contenido=brechas_detalle,
        recomendaciones=recomendaciones,
    )



@app.get("/reportes/historico/csv")
def exportar_historico_csv():
    """
    Exporta el resumen de todos los cursos y sus métricas en formato CSV.
    Lo puedes abrir directo en Excel.
    """
    salida = io.StringIO()
    writer = csv.writer(salida)

    writer.writerow(
        [
            "id_curso",
            "curso_propuesto",
            "estado",
            "alumnos_inscritos",
            "alumnos_finalizados",
            "tasa_completitud",
            "calificacion_promedio",
        ]
    )

    for id_curso, curso in CURSOS_PROPUESTOS.items():
        stats = ESTADISTICAS_CURSO.get(id_curso, {})
        alumnos_inscritos = stats.get("alumnos_inscritos", 0)
        alumnos_finalizados = stats.get("alumnos_finalizados", 0)
        evaluaciones = stats.get("evaluaciones", 0)
        calif_acum = stats.get("calificacion_acumulada", 0.0)

        tasa_completitud = (
            round(alumnos_finalizados / alumnos_inscritos, 2)
            if alumnos_inscritos > 0
            else 0.0
        )
        calificacion_prom = (
            round(calif_acum / evaluaciones, 2) if evaluaciones > 0 else 0.0
        )

        writer.writerow(
            [
                id_curso,
                curso.curso_propuesto,
                curso.estado,
                alumnos_inscritos,
                alumnos_finalizados,
                tasa_completitud,
                calificacion_prom,
            ]
        )

    salida.seek(0)
    return StreamingResponse(
        iter([salida.getvalue()]),
        media_type="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=historial_capacitaciones.csv"
        },
    )