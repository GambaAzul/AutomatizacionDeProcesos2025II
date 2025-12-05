import os
from typing import Dict, Any, List

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

import almacenamiento
from modelos import DashboardSalida, PatronesYBrechasSalida


load_dotenv()

modelo_llm_analisis = ChatGoogleGenerativeAI(
    model=os.getenv("GEMINI_MODEL_NAME", "gemini-2.5-flash-lite"),
    temperature=0.2,
)

parser_json = JsonOutputParser()

prompt_analisis = ChatPromptTemplate.from_template(
    """
Eres un analista de datos y consultor de mejora continua de un centro de capacitación.

Recibes un pequeño resumen con métricas del sistema de cursos automatizado:

Resumen numérico:
{resumen_numerico}

Cursos:
{resumen_cursos}

Eventos de progreso:
{resumen_eventos}

Con esa información, genera ideas de retroalimentación inteligente:

- "resumen_general": 2 a 4 frases sobre el estado del ecosistema.
- "patrones_exitosos": lista de frases cortas con patrones positivos detectados.
- "brechas_contenido": lista de frases cortas con brechas o problemas a mejorar.
- "recomendaciones": lista de acciones concretas que el equipo debería tomar.

Devuelve SOLO JSON válido con el siguiente formato EXACTO:

{
  "resumen_general": "...",
  "patrones_exitosos": ["...", "..."],
  "brechas_contenido": ["...", "..."],
  "recomendaciones": ["...", "..."]
}
"""
)

cadena_analisis = prompt_analisis | modelo_llm_analisis | parser_json


def generar_dashboard() -> DashboardSalida:
    """
    Construye el dashboard del Macroproceso 4 combinando:
    - Conteos de propuestas, contenidos, asignaciones y progreso.
    - Un análisis inteligente de patrones y brechas usando Gemini.
    """

    # Resumen básico de propuestas
    propuestas = almacenamiento.listar_propuestas()
    total_cursos_propuestos = len(propuestas)
    total_cursos_aprobados = sum(1 for p in propuestas if p.get("aprobada"))

    ingresos_estimados = 0.0
    for p in propuestas:
        if p.get("aprobada"):
            ingresos_estimados += float(p.get("precio_total", 0.0))

    cursos_con_contenido = len(almacenamiento.listar_cursos_con_contenido())
    cursos_con_asignaciones = len(almacenamiento.listar_cursos_con_asignaciones())
    cursos_con_progreso = len(almacenamiento.listar_cursos_con_progreso())

    resumen_numerico = {
        "total_cursos_propuestos": total_cursos_propuestos,
        "total_cursos_aprobados": total_cursos_aprobados,
        "ingresos_estimados": ingresos_estimados,
        "cursos_con_contenido": cursos_con_contenido,
        "cursos_con_asignaciones": cursos_con_asignaciones,
        "cursos_con_progreso": cursos_con_progreso,
    }

    resumen_cursos: List[Dict[str, Any]] = []
    for p in propuestas:
        resumen_cursos.append(
            {
                "id_curso": p.get("id_curso"),
                "aprobada": p.get("aprobada", False),
                "precio_total": p.get("precio_total", 0.0),
            }
        )

    resumen_eventos: List[Dict[str, Any]] = []
    for id_curso in almacenamiento.listar_cursos_con_progreso():
        eventos = almacenamiento.cargar_eventos_progreso(id_curso).get("eventos", [])
        resumen_eventos.append(
            {
                "id_curso": id_curso,
                "total_eventos": len(eventos),
            }
        )

    # Análisis inteligente con Gemini
    analisis_llm = cadena_analisis.invoke(
        {
            "resumen_numerico": resumen_numerico,
            "resumen_cursos": resumen_cursos,
            "resumen_eventos": resumen_eventos,
        }
    )

    analisis = PatronesYBrechasSalida(
        resumen_general=analisis_llm.get("resumen_general", ""),
        patrones_exitosos=analisis_llm.get("patrones_exitosos", []),
        brechas_contenido=analisis_llm.get("brechas_contenido", []),
        recomendaciones=analisis_llm.get("recomendaciones", []),
    )

    return DashboardSalida(
        total_cursos_propuestos=total_cursos_propuestos,
        total_cursos_aprobados=total_cursos_aprobados,
        ingresos_estimados=round(ingresos_estimados, 2),
        cursos_con_contenido=cursos_con_contenido,
        cursos_con_asignaciones=cursos_con_asignaciones,
        cursos_con_progreso=cursos_con_progreso,
        analisis_inteligente=analisis,
    )