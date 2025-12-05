let idCursoActual = null;                // Se actualiza cuando el Macro 1 genera una propuesta
let ultimaRespuestaMacro1 = null;       // Aqui se guarda la propuesta cruda
let ultimaRespuestaMacro2 = null;       // Aqui se guarda la fabricación cruda
let numeroParticipantesActual = null;   // Numero estimado de participantes del Macro 1


function seleccionar(id) {
    return document.getElementById(id);
}

function actualizarEstado(idElemento, mensaje, tipo = "info") {
    const elemento = seleccionar(idElemento);
    if (!elemento) return;

    elemento.textContent = mensaje;
    elemento.classList.remove("ok", "error");

    if (tipo === "ok") {
        elemento.classList.add("ok");
    } else if (tipo === "error") {
        elemento.classList.add("error");
    }
}

function mostrarJsonFormateado(idElemento, datos) {
    const elemento = seleccionar(idElemento);
    if (!elemento) return;
    elemento.textContent = JSON.stringify(datos, null, 2);
}

async function llamarApi(url, opciones = {}) {
    const respuesta = await fetch(url, opciones);
    if (!respuesta.ok) {
        const texto = await respuesta.text();
        throw new Error(`Error ${respuesta.status}: ${texto}`);
    }
    return respuesta.json();
}


async function generarPropuesta() {
    const descripcion = seleccionar("descripcionNecesidad").value.trim();
    const participantes = parseInt(seleccionar("numeroParticipantes").value, 10);

    if (!descripcion) {
        actualizarEstado("estadoMacro1", "Por favor ingresa una descripción de la necesidad de capacitación.", "error");
        return;
    }

    if (isNaN(participantes) || participantes <= 0) {
        actualizarEstado("estadoMacro1", "Por favor ingresa un número válido de participantes.", "error");
        return;
    }

    numeroParticipantesActual = participantes;

    actualizarEstado("estadoMacro1", "Generando propuesta con IA, por favor espera...", "info");

    try {
        const cuerpo = {
            prompt_cliente: descripcion,
            numero_usuarios: participantes
        };

        const datos = await llamarApi("/macro1/propuesta", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(cuerpo)
        });

        ultimaRespuestaMacro1 = datos;

        idCursoActual = datos.id_curso || datos.id || null;

        if (idCursoActual) {
            const textoId = seleccionar("idCursoActualTexto");
            const etiqueta = seleccionar("idCursoActualEtiqueta");
            if (textoId) textoId.textContent = idCursoActual;
            if (etiqueta) etiqueta.style.display = "block";
        }

        renderizarPropuestaEnPreview(datos);

        actualizarEstado("estadoMacro1", "Propuesta generada correctamente.", "ok");
        actualizarEstado("estadoMacro2", "Curso listo para fabricar su contenido en el Macro 2.", "info");
        actualizarEstado("estadoMacro3Asignacion", "Una vez fabricado el contenido puedes asignar el curso en el Macro 3.", "info");
    } catch (error) {
        console.error(error);
        actualizarEstado("estadoMacro1", "Ocurrió un error al generar la propuesta. Revisa la consola o el backend.", "error");
    }
}

function renderizarPropuestaEnPreview(datos) {
    const contenedor = seleccionar("previewPropuesta");
    if (!contenedor) return;

    contenedor.innerHTML = "";

    const titulo = datos.curso_propuesto ||
        datos.titulo_curso ||
        datos.nombre_curso ||
        datos.titulo ||
        "Curso generado con IA";

    const cotizacionTotal = (typeof datos.precio_total === "number")
        ? `S/ ${datos.precio_total.toFixed(2)} ${datos.moneda || "PEN"}`
        : (datos.cotizacion || datos.costo_estimado || datos.costo_total || null);

    const encabezado = document.createElement("div");
    encabezado.innerHTML = `<h2>${titulo}</h2>`;
    contenedor.appendChild(encabezado);

    const listaModulos = datos.modulos || datos.syllabus || [];

    if (Array.isArray(listaModulos) && listaModulos.length > 0) {
        listaModulos.forEach((modulo, indice) => {
            const nombreModulo =
                modulo.nombre_modulo ||
                modulo.titulo_modulo ||
                modulo.nombre ||
                `Módulo ${indice + 1}`;

            const bloqueModulo = document.createElement("div");
            const numeroModulo = indice + 1;

            bloqueModulo.innerHTML = `<h3>Módulo ${numeroModulo}: ${nombreModulo}</h3>`;

            const lecciones = modulo.lecciones || modulo.temas || [];
            if (Array.isArray(lecciones) && lecciones.length > 0) {
                const ul = document.createElement("ul");
                lecciones.forEach((leccion) => {
                    const li = document.createElement("li");
                    li.textContent = typeof leccion === "string"
                        ? leccion
                        : (leccion.titulo || JSON.stringify(leccion));
                    ul.appendChild(li);
                });
                bloqueModulo.appendChild(ul);
            }

            contenedor.appendChild(bloqueModulo);
        });
    }

    if (cotizacionTotal) {
        const bloqueCosto = document.createElement("div");
        bloqueCosto.className = "preview-resumen";
        let html = `<strong>Cotización estimada:</strong> ${cotizacionTotal}`;

        if (Array.isArray(datos.precio_desglose) && datos.precio_desglose.length > 0) {
            html += "<br><br><strong>Desglose estimado:</strong><br>";
            html += datos.precio_desglose.join("<br>");
        }

        bloqueCosto.innerHTML = html;
        contenedor.appendChild(bloqueCosto);
    }

    const entidades = datos.entidades_detectadas || datos.entidades;
    if (entidades && typeof entidades === "object") {
        const bloqueEntidades = document.createElement("div");
        bloqueEntidades.style.marginTop = "10px";
        bloqueEntidades.innerHTML = `<strong>Entidades detectadas:</strong>`;
        const ul = document.createElement("ul");
        for (const clave in entidades) {
            if (Object.prototype.hasOwnProperty.call(entidades, clave)) {
                const li = document.createElement("li");
                const valor = entidades[clave];
                if (Array.isArray(valor)) {
                    li.textContent = `${clave}: ${valor.join(", ")}`;
                } else {
                    li.textContent = `${clave}: ${valor}`;
                }
                ul.appendChild(li);
            }
        }
        bloqueEntidades.appendChild(ul);
        contenedor.appendChild(bloqueEntidades);
    }

    const bloqueJson = document.createElement("pre");
    bloqueJson.className = "bloque-json";
    bloqueJson.textContent = JSON.stringify(datos, null, 2);
    contenedor.appendChild(bloqueJson);
}

function limpiarFormularioMacro1() {
    seleccionar("descripcionNecesidad").value = "";
    seleccionar("numeroParticipantes").value = 20;
    numeroParticipantesActual = null;
    idCursoActual = null;

    actualizarEstado("estadoMacro1", "Esperando descripción del cliente.", "info");
    const preview = seleccionar("previewPropuesta");
    if (preview) {
        preview.innerHTML =
            `<p class="texto-estado">
                Aún no se ha generado ninguna propuesta. Completa la descripción y haz clic en
                <strong>“Generar propuesta con IA”</strong>.
            </p>`;
    }
}


async function fabricarContenidoCurso() { // Macroproceso 2
    if (!idCursoActual) {
        actualizarEstado("estadoMacro2", "Primero genera una propuesta en el Macro 1 para obtener un id_curso.", "error");
        return;
    }

    actualizarEstado("estadoMacro2", "Fabricando contenido del curso en el backend...", "info");

    try {
        const url = `/macro2/fabricar/${encodeURIComponent(idCursoActual)}`;
        const datos = await llamarApi(url, { method: "POST" });

        ultimaRespuestaMacro2 = datos;

        const contenedor = seleccionar("resultadoMacro2");
        const cantidadModulos = (datos.modulos || []).length;
        const recursos = datos.recursos_generados || [];
        const objetivos = datos.objetivos_generales || [];

        let html = "";
        html += `<strong>Curso fabricado:</strong> ${datos.curso_propuesto || "Sin título"}<br>`;
        html += `<strong>Módulos generados:</strong> ${cantidadModulos}<br>`;
        html += `<strong>Objetivos generales:</strong> ${objetivos.length} objetivos<br>`;
        html += `<strong>Recursos generados:</strong> ${recursos.length} elementos<br>`;

        if (recursos.length > 0) {
            html += `<br><strong>Ejemplos de recursos:</strong><br>`;
            const ejemplos = recursos.slice(0, 3);
            html += ejemplos.map((r) => `- ${r}`).join("<br>");
        }

        contenedor.innerHTML = html;

        actualizarEstado("estadoMacro2", "Contenido del curso fabricado correctamente.", "ok");
    } catch (error) {
        console.error(error);
        actualizarEstado("estadoMacro2", "Error al fabricar el contenido del curso.", "error");
    }
}

function verFabricacionJson() {
    if (!ultimaRespuestaMacro2) {
        seleccionar("resultadoMacro2").innerHTML =
            "Aún no se ha fabricado ningún curso. Usa el botón “Fabricar contenido”.";
        return;
    }
    mostrarJsonFormateado("resultadoMacro2", ultimaRespuestaMacro2);
}


async function asignarCursoAAlumnosDemo() {
    if (!idCursoActual) {
        actualizarEstado(
            "estadoMacro3Asignacion",
            "Primero genera una propuesta en el Macro 1 y fabrica el contenido en el Macro 2.",
            "error"
        );
        return;
    }

    const inputAlumnos = seleccionar("numeroAlumnosAsignar");
    if (!inputAlumnos) {
        actualizarEstado(
            "estadoMacro3Asignacion",
            "No se encontró el campo de número de alumnos en la interfaz.",
            "error"
        );
        return;
    }

    const cantidad = parseInt(inputAlumnos.value, 10);

    if (isNaN(cantidad) || cantidad <= 0) {
        actualizarEstado(
            "estadoMacro3Asignacion",
            "Ingresa un número válido de alumnos para la simulación.",
            "error"
        );
        return;
    }

    let maximo = null;
    if (ultimaRespuestaMacro1 && typeof ultimaRespuestaMacro1.numero_usuarios === "number") {
        maximo = ultimaRespuestaMacro1.numero_usuarios;
    } else {
        const inputParticipantes = seleccionar("numeroParticipantes");
        if (inputParticipantes) {
            const tmp = parseInt(inputParticipantes.value, 10);
            if (!isNaN(tmp) && tmp > 0) {
                maximo = tmp;
            }
        }
    }

    if (maximo && cantidad > maximo) {
        actualizarEstado(
            "estadoMacro3Asignacion",
            `Ingresa un número válido de alumnos para la simulación (máximo ${maximo}).`,
            "error"
        );
        return;
    }

    const alumnos = [];
    for (let i = 1; i <= cantidad; i++) {
        alumnos.push({
            nombre: `Alumno ${i}`,
            correo: `alumno${i}@empresa.com`
        });
    }

    const cuerpo = {
        id_curso: idCursoActual,
        alumnos: alumnos
    };

    try {
        const datos = await llamarApi("/macro3/asignar", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(cuerpo)
        });

        const mensajeRespuesta =
            datos.mensaje ||
            `Curso asignado a ${datos.alumnos_asignados ?? alumnos.length} alumno(s) de ejemplo.`;

        actualizarEstado("estadoMacro3Asignacion", mensajeRespuesta, "ok");
    } catch (error) {
        console.error(error);
        actualizarEstado(
            "estadoMacro3Asignacion",
            "Error al asignar el curso a los alumnos de ejemplo.",
            "error"
        );
    }
}

async function registrarEventosDemo() {
    if (!idCursoActual) {
        actualizarEstado(
            "estadoMacro3Eventos",
            "Primero genera una propuesta en el Macro 1 y fabrica el contenido en el Macro 2.",
            "error"
        );
        return;
    }

    const checkboxes = Array.from(
        document.querySelectorAll("#macro3 input[type='checkbox']")
    );

    if (checkboxes.length < 3) {
        actualizarEstado(
            "estadoMacro3Eventos",
            "No se encontraron casillas de eventos de aprendizaje en la interfaz.",
            "error"
        );
        return;
    }

    const [
        cbInicioCurso,                // 0  Registrar inicio del curso
        cb25,                         // 1  25%
        cb50,                         // 2  50%
        cb75,                         // 3  75%
        cbLeccionClave,              // 4  Lección clave
        cbPagoMatricula,             // 5  Pago fallido matrícula
        cbPagoRenovacion,            // 6  Pago fallido renovación
        cbTicketAcceso,              // 7  Ticket acceso
        cbTicketContenido,           // 8  Ticket contenido
        cbDerivacionSegundoNivel,    // 9  Soporte L2
        cbFinConNota,                // 10 Fin con nota
        cbFinSobresaliente,          // 11 Fin sobresaliente
        cbRetomoCurso,               // 12 Retomó curso
        cbSesionEnVivo,              // 13 Sesión en vivo
        cbFinSinNota                 // 14 Fin sin nota
    ] = checkboxes;

    const inputAlumnos = seleccionar("numeroAlumnosAsignar");
    const inputsNumericosMacro3 = Array.from(
        document.querySelectorAll("#macro3 input[type='number']")
    );
    const inputNota = inputsNumericosMacro3.find((inp) => inp !== inputAlumnos);

    let notaFinal = null;
    if (inputNota && inputNota.value.trim() !== "") {
        const valorNota = parseFloat(inputNota.value);
        if (!isNaN(valorNota) && valorNota >= 0 && valorNota <= 20) {
            notaFinal = valorNota;
        }
    }

    const eventos = [];

    if (cbInicioCurso && cbInicioCurso.checked) {
        eventos.push({
            id_curso: idCursoActual,
            tipo_evento: "inicio_curso",
            nota_final: null
        });
    }

    if (cbPagoMatricula && cbPagoMatricula.checked) {
        eventos.push({
            id_curso: idCursoActual,
            tipo_evento: "pago_fallido",
            nota_final: null
        });
    }

    if (cbPagoRenovacion && cbPagoRenovacion.checked) {
        eventos.push({
            id_curso: idCursoActual,
            tipo_evento: "pago_fallido",
            nota_final: null
        });
    }

    const hayFinConNota =
        (cbFinConNota && cbFinConNota.checked) ||
        (cbFinSobresaliente && cbFinSobresaliente.checked);

    if (hayFinConNota) {
        eventos.push({
            id_curso: idCursoActual,
            tipo_evento: "fin_curso",
            nota_final: notaFinal
        });
    }

    if (cbFinSinNota && cbFinSinNota.checked) {
        eventos.push({
            id_curso: idCursoActual,
            tipo_evento: "fin_curso",
            nota_final: null
        });
    }

    if (eventos.length === 0) {
        actualizarEstado(
            "estadoMacro3Eventos",
            "Marca al menos un evento clave (inicio, pago fallido o finalización) para registrar.",
            "error"
        );
        return;
    }

    try {
        for (const evento of eventos) {
            await llamarApi("/macro3/evento", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(evento)
            });
        }

        actualizarEstado(
            "estadoMacro3Eventos",
            "Eventos de aprendizaje registrados correctamente.",
            "ok"
        );
    } catch (error) {
        console.error(error);
        actualizarEstado(
            "estadoMacro3Eventos",
            "Error al registrar los eventos de aprendizaje.",
            "error"
        );
    }
}

async function consultarEstadoCurso() {
    if (!idCursoActual) {
        seleccionar("resultadoMacro3Estado").innerHTML =
            "Primero genera una propuesta en el Macro 1, fabrica el contenido en el Macro 2 y asigna el curso en el Macro 3.";
        return;
    }

    try {
        const url = `/macro3/estado/${encodeURIComponent(idCursoActual)}`;
        const datos = await llamarApi(url);

        let html = "";
        html += `<strong>Curso:</strong> ${datos.curso_propuesto || idCursoActual}<br>`;
        html += `<strong>Inscritos:</strong> ${datos.alumnos_inscritos ?? 0}<br>`;
        html += `<strong>Completados:</strong> ${datos.alumnos_finalizados ?? 0}<br>`;
        html += `<strong>Abandonos (aprox):</strong> ${datos.abandonos_aprox ?? 0}<br>`;
        html += `<strong>Tasa de completitud:</strong> ${datos.tasa_completitud ?? 0}<br>`;
        html += `<strong>Calificación promedio:</strong> ${datos.calificacion_promedio ?? 0}<br>`;
        html += `<strong>Eventos registrados:</strong> ${datos.eventos_registrados ?? 0}<br>`;

        seleccionar("resultadoMacro3Estado").innerHTML = html;
    } catch (error) {
        console.error(error);
        seleccionar("resultadoMacro3Estado").innerHTML =
            "Error al consultar el estado del curso. Revisa la consola o el backend.";
    }
}


async function actualizarDashboard() { // Macroproceso 4
    actualizarEstado("estadoMacro4", "Consultando dashboard en el backend...", "info");

    try {
        const datos = await llamarApi("/macro4/dashboard");

        const resumen = seleccionar("dashboardResumen");
        let html = "";

        if (datos.resumen_general) {
            html += `<strong>Resumen general:</strong> ${datos.resumen_general}<br><br>`;
        }

        if (datos.salud_sistema) {
            html += `<strong>Salud del sistema:</strong><br>`;
            html += `Cursos fabricados: ${datos.salud_sistema.cursos_fabricados ?? 0}<br>`;
            html += `Cursos online: ${datos.salud_sistema.cursos_online ?? 0}<br>`;
            html += `Pipelines fallidos: ${datos.salud_sistema.pipelines_fallidos ?? 0}<br><br>`;
        }

        if (datos.widgets_negocio) {
            html += `<strong>Métricas de negocio:</strong><br>`;
            html += `Ingresos estimados del mes: S/ ${datos.widgets_negocio.ingresos_mes_estimados ?? 0}<br>`;
            html += `Nuevos clientes: ${datos.widgets_negocio.nuevos_clientes ?? 0}<br>`;
            html += `Tasa de conversión del configurador: ${datos.widgets_negocio.tasa_conversion_configurador ?? 0}%<br><br>`;
        }

        if (datos.alertas) {
            html += `<strong>Alertas:</strong><br>`;
            html += `Pagos fallidos: ${datos.alertas.pagos_fallidos ?? 0}<br>`;
            html += `Tickets de soporte abiertos: ${datos.alertas.tickets_soporte_abiertos ?? 0}<br>`;
            html += `Cursos con brechas de contenido: ${datos.alertas.brechas_contenido ?? 0}<br><br>`;
        }

        if (Array.isArray(datos.patrones_exitosos) && datos.patrones_exitosos.length > 0) {
            html += `<strong>Patrones exitosos detectados:</strong><br>`;
            datos.patrones_exitosos.forEach((p) => {
                html += `- ${p}<br>`;
            });
            html += "<br>";
        }

        if (Array.isArray(datos.brechas_contenido) && datos.brechas_contenido.length > 0) {
            html += `<strong>Brechas de contenido:</strong><br>`;
            datos.brechas_contenido.forEach((b) => {
                html += `- ${b}<br>`;
            });
            html += "<br>";
        }

        if (Array.isArray(datos.recomendaciones) && datos.recomendaciones.length > 0) {
            html += `<strong>Recomendaciones:</strong><br>`;
            datos.recomendaciones.forEach((r) => {
                html += `- ${r}<br>`;
            });
        }

        resumen.innerHTML = html || "Sin datos relevantes en el dashboard.";

        mostrarJsonFormateado("dashboardJson", datos);
        actualizarEstado("estadoMacro4", "Dashboard actualizado correctamente.", "ok");
    } catch (error) {
        console.error(error);
        actualizarEstado("estadoMacro4", "Error al obtener el dashboard del Macro 4.", "error");
    }
}

function inicializarTabsMacro() { // Pestañas visuales (macro 1–4)
    const botones = document.querySelectorAll(".tab-macro");
    botones.forEach((boton) => {
        boton.addEventListener("click", () => {
            const macroSeleccionado = boton.dataset.macro;

            botones.forEach((b) => b.classList.remove("activo"));
            boton.classList.add("activo");

            const seccion = seleccionar(`macro${macroSeleccionado}`);
            if (seccion) {
                seccion.scrollIntoView({ behavior: "smooth", block: "start" });
            }
        });
    });
}


document.addEventListener("DOMContentLoaded", () => { // Inicialización de eventos
    const btnGenerar = seleccionar("btnGenerarPropuesta");     // Macro 1
    if (btnGenerar) btnGenerar.addEventListener("click", generarPropuesta);

    const btnLimpiar = seleccionar("btnLimpiarFormulario");
    if (btnLimpiar) btnLimpiar.addEventListener("click", limpiarFormularioMacro1);

    const btnFabricar = seleccionar("btnFabricarContenido"); // Macro 2
    if (btnFabricar) btnFabricar.addEventListener("click", fabricarContenidoCurso);

    const btnVerJson = seleccionar("btnVerFabricacionBruta");
    if (btnVerJson) btnVerJson.addEventListener("click", verFabricacionJson);

    const btnAsignar = // Macro 3
        seleccionar("btnAsignarCurso") ||
        seleccionar("btnAsignarAlumnos");
    if (btnAsignar) btnAsignar.addEventListener("click", asignarCursoAAlumnosDemo);

    const btnRegistrarEventos =
        seleccionar("btnRegistrarEventosSeleccionados") ||
        seleccionar("btnRegistrarEventosDemo");
    if (btnRegistrarEventos) btnRegistrarEventos.addEventListener("click", registrarEventosDemo); // Fallo persistente que tuve: antes llamaba a registrarEventosSeleccionados (no existe esa clase)

    const btnEstadoCurso = seleccionar("btnConsultarEstadoCurso");
    if (btnEstadoCurso) btnEstadoCurso.addEventListener("click", consultarEstadoCurso);

    const btnDashboard = seleccionar("btnActualizarDashboard"); // Macro 4
    if (btnDashboard) btnDashboard.addEventListener("click", actualizarDashboard);

    inicializarTabsMacro(); // Tabs visuales
});