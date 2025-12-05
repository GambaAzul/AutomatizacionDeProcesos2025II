import json
from pathlib import Path
from typing import Any, Dict, List, Optional


BASE_DATOS = Path(__file__).parent / "datos"
RUTA_PROPUESTAS = BASE_DATOS / "propuestas"
RUTA_CONTENIDOS = BASE_DATOS / "contenidos"
RUTA_ASIGNACIONES = BASE_DATOS / "asignaciones"
RUTA_PROGRESO = BASE_DATOS / "progreso"


def _asegurar_directorios() -> None:
    """Crea los directorios base si no existen."""
    for ruta in [BASE_DATOS, RUTA_PROPUESTAS, RUTA_CONTENIDOS, RUTA_ASIGNACIONES, RUTA_PROGRESO]:
        ruta.mkdir(parents=True, exist_ok=True)


def _guardar_json(ruta_archivo: Path, datos: Any) -> None:
    """Guarda un diccionario en un archivo JSON con codificación UTF-8."""
    _asegurar_directorios()
    with ruta_archivo.open("w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)


def _cargar_json(ruta_archivo: Path) -> Optional[Any]:
    """Carga un archivo JSON si existe; si no, devuelve None."""
    if not ruta_archivo.exists():
        return None
    with ruta_archivo.open("r", encoding="utf-8") as f:
        return json.load(f)



def guardar_propuesta_curso(id_curso: str, registro: Dict[str, Any]) -> None:
    """
    Guarda la propuesta de curso.

    Se espera que 'registro' sea algo como:
    {
        "id_curso": ...,
        "propuesta": {...},   # PropuestaCursoSalida en dict
        "aprobada": False,
        "precio_total": ...,
        "moneda": "PEN"
    }
    """
    ruta = RUTA_PROPUESTAS / f"{id_curso}.json"
    _guardar_json(ruta, registro)


def cargar_propuesta_curso(id_curso: str) -> Optional[Dict[str, Any]]:
    """Carga una propuesta de curso por id_curso."""
    ruta = RUTA_PROPUESTAS / f"{id_curso}.json"
    return _cargar_json(ruta)


def marcar_propuesta_aprobada(id_curso: str) -> None:
    """Marca una propuesta como aprobada en el archivo de propuesta."""
    datos = cargar_propuesta_curso(id_curso)
    if not datos:
        return
    datos["aprobada"] = True
    guardar_propuesta_curso(id_curso, datos)


def listar_propuestas() -> List[Dict[str, Any]]:
    """Devuelve una lista de todas las propuestas guardadas."""
    _asegurar_directorios()
    propuestas: List[Dict[str, Any]] = []
    for archivo in RUTA_PROPUESTAS.glob("*.json"):
        datos = _cargar_json(archivo)
        if datos:
            propuestas.append(datos)
    return propuestas



def guardar_contenido_curso(id_curso: str, contenido: Dict[str, Any]) -> None:
    """Guarda el contenido fabricado de un curso."""
    ruta = RUTA_CONTENIDOS / f"{id_curso}.json"
    _guardar_json(ruta, contenido)


def cargar_contenido_curso(id_curso: str) -> Optional[Dict[str, Any]]:
    """Carga el contenido fabricado de un curso si existe."""
    ruta = RUTA_CONTENIDOS / f"{id_curso}.json"
    return _cargar_json(ruta)


def listar_cursos_con_contenido() -> List[str]:
    """Devuelve una lista de id_curso que ya tienen contenido fabricado."""
    _asegurar_directorios()
    return [archivo.stem for archivo in RUTA_CONTENIDOS.glob("*.json")]


def guardar_asignaciones(id_curso: str, datos_asignaciones: Dict[str, Any]) -> None:
    """
    Guarda las asignaciones de un curso.

    Estructura sugerida:
    {
        "id_curso": ...,
        "nombre_curso": ...,
        "alumnos": [
            {
                "nombre": ...,
                "email": ...,
                "puntos": 0,
                "nivel": "Bronce",
                "certificado_emitido": False,
                "nota_final": null,
                "eventos": [...]
            }
        ]
    }
    """
    ruta = RUTA_ASIGNACIONES / f"{id_curso}.json"
    _guardar_json(ruta, datos_asignaciones)


def cargar_asignaciones(id_curso: str) -> Optional[Dict[str, Any]]:
    """Carga las asignaciones de un curso."""
    ruta = RUTA_ASIGNACIONES / f"{id_curso}.json"
    return _cargar_json(ruta)


def listar_cursos_con_asignaciones() -> List[str]:
    """Devuelve los id_curso que ya tienen alumnos asignados."""
    _asegurar_directorios()
    return [archivo.stem for archivo in RUTA_ASIGNACIONES.glob("*.json")]


def registrar_evento_progreso(id_curso: str, evento: Dict[str, Any]) -> None:
    """
    Registra un evento de progreso en un archivo por curso.

    Estructura:
    {
        "eventos": [ {...}, {...} ]
    }
    """
    ruta = RUTA_PROGRESO / f"{id_curso}.json"
    datos = _cargar_json(ruta)
    if not datos:
        datos = {"eventos": []}
    datos["eventos"].append(evento)
    _guardar_json(ruta, datos)


def cargar_eventos_progreso(id_curso: str) -> Dict[str, Any]:
    """Devuelve los eventos de progreso de un curso; si no hay, devuelve estructura vacía."""
    ruta = RUTA_PROGRESO / f"{id_curso}.json"
    datos = _cargar_json(ruta)
    if not datos:
        datos = {"eventos": []}
    return datos


def listar_cursos_con_progreso() -> List[str]:
    """Devuelve los id_curso que ya tienen registros de progreso."""
    _asegurar_directorios()
    return [archivo.stem for archivo in RUTA_PROGRESO.glob("*.json")]