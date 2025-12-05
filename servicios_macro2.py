import os
from typing import Dict, Any, List

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from modelos import CursoFabricado, ModuloDetallado, LeccionDetallada, PreguntaEvaluacion
import almacenamiento


load_dotenv()

modelo_llm_fabricacion = ChatGoogleGenerativeAI(
    model=os.getenv("GEMINI_MODEL_NAME", "gemini-2.5-flash-lite"),
    temperature=0.3,
)

parser_json = JsonOutputParser()


prompt_fabricacion_modulo = ChatPromptTemplate.from_template(
    """
Eres un diseñador instruccional senior para cursos corporativos.

Recibes información de un curso y de uno de sus módulos:
- nombre del curso
- nombre del módulo
- lista de lecciones del módulo
- información resumida sobre la audiencia y competencias

Tu tarea es fabricar TODO el contenido base de ese módulo.

Para cada lección debes generar:
- 3 objetivos de aprendizaje claros y medibles
- un contenido principal en formato Markdown, bien estructurado
- 3 preguntas de opción múltiple
- 2 preguntas de verdadero/falso

Devuelve SOLO JSON válido, con esta estructura EXACTA:

{{
  "nombre_modulo": "Módulo X: ...",
  "lecciones": [
    {{
      "nombre_leccion": "Lección 1.1: ...",
      "objetivos": ["...", "...", "..."],
      "contenido_markdown": "texto en markdown...",
      "preguntas": [
        {{
          "tipo": "multiple",
          "pregunta": "texto de la pregunta",
          "opciones": ["opción A", "opción B", "opción C", "opción D"],
          "respuesta_correcta": "texto de la respuesta correcta"
        }},
        {{
          "tipo": "vf",
          "pregunta": "texto de la pregunta verdadero/falso",
          "opciones": ["Verdadero", "Falso"],
          "respuesta_correcta": "Verdadero"
        }}
      ]
    }}
  ]
}}

Información del curso (texto libre para contexto):
- Nombre del curso: {nombre_curso}
- Audiencia: {audiencia}
- Habilidades blandas: {habilidades_blandas}
- Habilidades técnicas: {habilidades_tecnicas}
- Competencias: {competencias}

Módulo a fabricar:
- Nombre del módulo: {nombre_modulo}
- Lecciones: {lecciones}
"""
)

cadena_fabricacion_modulo = prompt_fabricacion_modulo | modelo_llm_fabricacion | parser_json


def _fabricar_modulo(
    nombre_curso: str,
    modulo: Dict[str, Any],
    entidades: Dict[str, Any],
) -> ModuloDetallado:
    """Llama a Gemini para fabricar un módulo completo a partir de la propuesta inicial."""

    audiencia = entidades.get("audiencia", [])
    hab_blandas = entidades.get("habilidades_blandas", [])
    hab_tecnicas = entidades.get("habilidades_tecnicas", [])
    competencias = entidades.get("competencias", [])

    resultado = cadena_fabricacion_modulo.invoke(
        {
            "nombre_curso": nombre_curso,
            "nombre_modulo": modulo.get("nombre_modulo", ""),
            "lecciones": modulo.get("lecciones", []),
            "audiencia": audiencia,
            "habilidades_blandas": hab_blandas,
            "habilidades_tecnicas": hab_tecnicas,
            "competencias": competencias,
        }
    )

    lecciones_detalladas: List[LeccionDetallada] = []
    for leccion in resultado.get("lecciones", []):
        preguntas = [
            PreguntaEvaluacion(
                tipo=p.get("tipo", "multiple"),
                pregunta=p.get("pregunta", ""),
                opciones=p.get("opciones", []),
                respuesta_correcta=p.get("respuesta_correcta", ""),
            )
            for p in leccion.get("preguntas", [])
        ]

        lecciones_detalladas.append(
            LeccionDetallada(
                nombre_leccion=leccion.get("nombre_leccion", ""),
                objetivos=leccion.get("objetivos", []),
                contenido_markdown=leccion.get("contenido_markdown", ""),
                preguntas=preguntas,
            )
        )

    return ModuloDetallado(
        nombre_modulo=resultado.get("nombre_modulo", modulo.get("nombre_modulo", "")),
        lecciones=lecciones_detalladas,
    )


def fabricar_contenido_curso(id_curso: str) -> CursoFabricado:
    """
    Ejecuta el Macroproceso 2 completo para un curso:

    1) Lee la propuesta generada en el Macroproceso 1.
    2) Llama a Gemini módulo por módulo para fabricar objetivos, contenido y evaluaciones.
    3) Guarda el resultado en almacenamiento local.
    4) Devuelve la estructura completa del curso fabricado.
    """

    registro_propuesta = almacenamiento.cargar_propuesta_curso(id_curso)
    if not registro_propuesta:
        raise ValueError(f"No se encontró ninguna propuesta para el id_curso '{id_curso}'.")

    propuesta = registro_propuesta.get("propuesta", {})
    nombre_curso = propuesta.get("curso_propuesto", "")
    modulos = propuesta.get("modulos", [])
    entidades = propuesta.get("entidades_detectadas", {})

    modulos_detallados: List[ModuloDetallado] = []

    for modulo in modulos:
        modulo_detallado = _fabricar_modulo(nombre_curso, modulo, entidades)
        modulos_detallados.append(modulo_detallado)

    curso_fabricado = CursoFabricado(
        id_curso=id_curso,
        curso_propuesto=nombre_curso,
        modulos=modulos_detallados,
    )

    almacenamiento.guardar_contenido_curso(id_curso, curso_fabricado.dict())

    return curso_fabricado