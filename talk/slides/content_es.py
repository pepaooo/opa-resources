"""Spanish version of content.py. Same slides, layouts, code, diagrams, quizzes and demos; only text differs.

tests/test_content_es.py checks the two decks stay structurally identical.
"""

from .model import Code, Quiz, Slide, quiz

SN = "talk/slides/snippets/"
SALARY_FILES = (SN + "salary.rego", SN + "salary_data.json")

S = Slide

# Demo titles and talking points; commands still come from talk/demo-script.md.
DEMOS = {
    2: ("Decidir a partir de un token (lab 04)",
        "Esto es lo que nos entrega el IdP. OPA lo verifica y después decide. Cambia la acción a "
        "payments:approve y la respuesta es false.",
        "los claims y después true."),
    3: ("La misma política, dos proveedores (lab 05)",
        "La misma persona, dos tokens muy distintos y la misma respuesta. Solo labs/lib/identity.rego "
        "conoce la diferencia. Cambiar de IdP toca un solo archivo.",
        "dos objetos de claims distintos y después true true."),
    5: ("Agente de IA, el confused deputy (lab 07)",
        "El agente podría leer clientes, pero dave no, así que a través del agente tampoco puede. Las "
        "herramientas de alto riesgo necesitan que apruebe otra persona. En el lab la aprobación es solo un "
        "nombre; en producción sería un token de aprobación firmado o una consulta al sistema de workflow.",
        "denegado con 'user dave is not allowed customers:read'; después permitido."),
    7: ("Arquitectura en vivo (Compose)",
        "La app no sabe qué es un agente ni un rol. Cambió la política, cambió el comportamiento, sin "
        "redesplegar nada. Cada decisión queda registrada. Si OPA se cae, nadie entra.",
        None),
    8: ("Política como código",
        "Cada regla que vieron tiene tests, incluidos los ataques. GitHub los corre en cada cambio, así que "
        "las reglas de acceso pasan por code review.",
        "todos los tests en PASS."),
}

SLIDES: tuple[Slide, ...] = (
    S("title", "Open Policy Agent: autorización como código",
      bullets=("Dónde encaja OPA junto a Okta y OpenText, y cómo leer sus políticas",)),
    S("bullets", "Agenda", bullets=(
        "El problema: la autorización está dispersa",
        "Qué es OPA",
        "Leer Rego: lo suficiente para leer una política",
        "Demos de IAM: tokens, dos proveedores de identidad",
        "Autorización para IA: agentes y RAG",
        "Política como código y auditoría",
        "Preguntas",
    ), notes="60 minutos. Las demos son en vivo; si algo falla, las grabaciones están en talk/recorded/."),

    # ---------------------------------------------------------------- 0:02
    S("diagram", "El problema: la autorización está dispersa", diagram="three_pains",
      bullets=("La identidad está centralizada en Okta y OpenText. Las reglas de acceso no.",),
      notes="Tres dolores que el equipo ya conoce: cada app interpreta los grupos a su manera, nadie puede "
            "responder '¿quién puede aprobar pagos?' sin leer código, y cambiar una regla implica un release "
            "de cada app. Las siguientes diapositivas muestran de dónde viene esto."),
    S("bullets", "Autenticación vs autorización", bullets=(
        "Autenticación: ¿quién eres?",
        "  Okta, OpenText / NetIQ: SSO, MFA, identidades, grupos, tokens",
        "Autorización: ¿qué puedes hacer, aquí y ahora?",
        "  Normalmente se decide dentro de cada aplicación, en código propio",
        "Las herramientas de IAM alimentan la autorización. La decisión final suele quedar fuera de nuestra vista.",
    )),
    S("diagram", "El panorama de la autorización", diagram="authz_landscape",
      bullets=("Varios motores hacen este trabajo. Cambia cómo se escriben las reglas.",),
      notes="Reconstruido a partir de 'AuthZEN: the OpenID Connect of Authorization' (Gazitt, Brossard, "
            "Farahmand; Gartner IAM Summit Londres 2025).\n"
            "Política como código (ABAC): las reglas se escriben en un lenguaje y deciden a partir de "
            "atributos. OPA es el tema de hoy; Cerbos es de la misma familia, con políticas en YAML pensadas "
            "para autorización en aplicaciones.\n"
            "Política como datos (ReBAC): el acceso se guarda como relaciones (alice es editora del doc 1), al "
            "estilo del paper Zanzibar de Google (USENIX ATC 2019). OpenFGA es el motor open source detrás de "
            "Okta Fine Grained Authorization.\n"
            "Estándares: XACML (OASIS, 1.0 en 2003) nos dio PEP/PDP; ALFA es una sintaxis legible para XACML; "
            "AuthZEN estandariza la pregunta, no el lenguaje de políticas."),
    S("diagram", "Ya desacoplamos la autenticación", diagram="idp_decoupled",
      bullets=("OAuth da un token, OIDC dice quién eres, un JWT no necesita consultas.",
               "Ninguno dice qué puedes hacer en esta app. Esa parte la hace OPA."),
      notes="Historia tomada de la charla de Anders Eknert 'Zero Trust API Authorization with OPA' (Nordic "
            "APIs, 2023): hace 25 años sacamos el login de cada app y lo llevamos a un proveedor de identidad. "
            "OPA hace el mismo movimiento con la autorización. Okta es el primer paso de esta historia."),
    S("code", "La autorización hoy: escondida en cada app",
      bullets=("Nombres de grupo fijos en el código, números mágicos, una copia por app",),
      code=(Code(SN + "scattered_authz.py.txt"),),
      notes="Pregunta: ¿quién puede aprobar pagos y dónde se decide? Normalmente: en muchos lugares, en "
            "código que nunca revisamos. Inconsistente, difícil de auditar, lento y riesgoso de cambiar."),
    S("diagram", "Dónde están nuestras herramientas", diagram="idp_opa",
      bullets=("El proveedor de identidad prueba quién eres. OPA decide qué puedes hacer.",)),
    S("diagram", "Aplicar aquí, decidir allá", diagram="xacml_roles",
      bullets=("Estos cuatro roles vienen de XACML, el estándar XML anterior para políticas de acceso. "
               "OPA cumple los mismos roles.",),
      notes="Estas cuatro palabras aparecen en todos los diagramas que siguen. Mensaje para IAM: la lógica de "
            "autorización también es asunto de IAM.\n"
            "Si alguien pregunta '¿por qué no revisar solo en el API gateway?': revisar en el gateway es "
            "rápido, pero las llamadas entre servicios detrás de él quedan sin revisar. Zero trust significa "
            "que cada servicio pregunta, y OPA mantiene un único conjunto de reglas en vez de una copia en cada "
            "servicio (charla de Eknert, 2023)."),

    # ---------------------------------------------------------------- 0:08
    S("section", "Qué es OPA", bullets=("Un motor de políticas de propósito general",)),
    S("diagram", "OPA: entra JSON, sale una decisión", diagram="pep_pdp",
      bullets=("El servicio envía una pregunta en JSON. OPA responde en JSON.",)),
    S("bullets", "Cualquier JSON de entrada y de salida", bullets=(
        "Ejemplos de entrada",
        '  "alice"   ["v1", "users", "bob"]   {"kind": "Pod", ...}',
        "Ejemplos de salida",
        '  true   "request rejected"   {"allow": false, "reasons": [...]}',
        "Preguntas que responde",
        "  ¿Puede el usuario X hacer Y sobre el recurso Z?  ¿Qué registros puede ver bob?",
        "  ¿Qué reglas rompe este deployment?",
    ), notes="Del deck original de OPA: el servicio puede ser una app propia, un API gateway, un message "
             "broker, el API server de Kubernetes o un pipeline de CI/CD."),
    S("code", "Una decisión es una llamada HTTP",
      bullets=("package slides.salary + regla allow = la URL. La respuesta va en result.",),
      code=(Code(SN + "decision_http.txt"),),
      notes="Es la política de salarios que leeremos más adelante, consultada por la API REST de OPA. Un test "
            "corre exactamente este input en OPA y verifica que la respuesta sea true.\n"
            "Si alguien pregunta por AuthZEN: la OpenID AuthZEN Authorization API (Final Specification, enero "
            "2026) estandariza esta pregunta como POST /access/v1/evaluation con subject, action, resource y "
            "context, y responde {\"decision\": true}. El núcleo de OPA mantiene su propia API /v1/data; los "
            "motores basados en OPA pasan las pruebas de interoperabilidad de AuthZEN con un adaptador "
            "delgado, igual que Cerbos, OpenFGA y Okta. Como OIDC para el login, permite cambiar de motor sin "
            "tocar las apps.\n"
            "Fuentes: https://openid.net/specs/authorization-api-1_0.html y "
            "https://openid.net/authorization-api-1-0-final-specification-approved/"),
    S("diagram", "Todo lo que no sea true es un deny", diagram="fail_closed",
      bullets=("403: OPA dijo que no. 503: nadie decidió. En ambos casos no se entregan los datos.",),
      notes="Un HTTP 200 de OPA no es un allow: hay que leer result. Nuestra app de demo (demo/app/app.py) "
            "hace exactamente eso, y en la demo 7 detenemos OPA para mostrar el 503. Undefined llega como {} "
            "sin result."),
    S("diagram", "Dónde se ejecuta", diagram="deployments",
      bullets=("Política y datos están en memoria: las decisiones suelen tardar mucho menos de un milisegundo.",),
      notes="Se elige por latencia, disponibilidad y quién lo opera. Sidecar es la opción habitual: no hay "
            "salto de red y sigue funcionando si un servicio central se cae. No hay llamadas externas durante "
            "la evaluación, salvo que una política use http.send explícitamente."),
    S("diagram", "Distribuir la política y observar su uso", diagram="bundles_logs",
      bullets=("El tráfico de gestión y el de decisión van separados: un servidor de bundles lento nunca "
               "bloquea una decisión.",),
      notes="Bundles: OPA consulta periódicamente un servidor de bundles para obtener política y datos, y sigue "
            "decidiendo con el último bundle válido. El estado y los logs de decisión reportan qué se cargó y "
            "qué se decidió."),
    S("bullets", "OPA hoy", bullets=(
        "Open source (Apache 2.0); proyecto graduado de la CNCF desde febrero de 2021",
        "OPA 1.0, diciembre de 2024: la sintaxis moderna de Rego que verán hoy",
        "Agosto de 2025: los creadores de OPA y muchos mantenedores se unieron a Apple",
        "  OPA sigue siendo un proyecto de la CNCF con gobernanza abierta",
        "Se usa en APIs, Kubernetes, CI/CD, Terraform y filtrado de datos",
    ), notes="Fuentes, por si alguien pregunta:\n"
             "Graduación en la CNCF, 4 feb 2021: https://www.cncf.io/announcements/2021/02/04/"
             "cloud-native-computing-foundation-announces-open-policy-agent-graduation/\n"
             "OPA v1.0.0, publicado el 20 dic 2024: https://github.com/open-policy-agent/opa/releases/tag/v1.0.0\n"
             "Mantenedores se unen a Apple, 20 ago 2025: https://openpolicyagent.org/blog/"
             "note-from-teemu-tim-and-torin-to-the-open-policy-agent-community-2dbbfe494371\n"
             "El deck de referencia que encontramos en internet era de 2018: CNCF Sandbox, sintaxis antigua."),
    S("section", "Leer Rego", bullets=("Objetivo: leer una política y predecir su respuesta",)),
    S("code", "Anatomía de una política",
      bullets=("package: un nombre · default: la respuesta si ninguna regla aplica · allow if { }: una regla",),
      code=(Code(SN + "anatomy.rego#anatomy"),),
      notes="Léanla en voz alta: allow es false, salvo que todas las líneas dentro de las llaves sean true."),
    S("bullets", "Undefined no es false", bullets=(
        "Si ninguna regla aplica y no hay default, el resultado es undefined",
        "default allow := false convierte 'nada aplicó' en un no explícito",
        "La app debe tratar todo lo que no sea true como deny: fallar cerrado",
    )),
    S("code", "Dentro de una regla, las líneas son AND",
      bullets=("Todas las líneas deben ser true para que la regla aplique",),
      code=(Code(SN + "salary.rego#salary-own"),)),
    S("code", "Reglas con el mismo nombre son OR",
      bullets=("Basta con que una regla aplique",),
      code=(Code(SN + "andor.rego"),),
      notes="El admin necesita MFA; el auditor no. Pregunta: ¿un admin sin MFA? (false)"),
    S("bullets", "input vs data", bullets=(
        "input: la solicitud, enviada con cada pregunta",
        "  quién pregunta, qué acción, qué recurso, contexto (hora, dispositivo)",
        "data: lo que OPA ya sabe",
        "  roles, organigrama, dueños de recursos, a menudo exportados del IGA",
        "  se carga con bundles y se actualiza en segundo plano",
    )),
    S("code", "some … in: buscar en una colección",
      bullets=("¿Hay algún empleado cuya lista de jefes contenga a quien pregunta?",),
      code=(Code(SN + "salary.rego#salary-is-manager"),),
      notes="some employee, managers in data.managers recorre el mapa: clave y valor en cada paso. "
            "Con una sola variable, some x in obj da los valores (las listas de jefes), no los nombres."),
    S("code", "Ejemplo: leer tu propio salario",
      bullets=("\"Los empleados pueden leer su propio salario…\"",),
      code=(Code(SN + "salary.rego#salary-own"),),
      notes="Es el ejemplo del deck clásico de OPA, reescrito con la sintaxis de OPA 1.x."),
    S("code", "Ejemplo: …y el de su equipo",
      bullets=("data.managers = {\"bob\": [\"alice\", \"fred\"], \"alice\": [\"fred\"]}",),
      code=(Code(SN + "salary.rego#salary-managers"),)),
    *quiz(Quiz("¿Puede alice leer el salario de bob?", Code(SN + "salary.rego#salary-managers"),
               "data.slides.salary.allow", SALARY_FILES,
               {"method": "GET", "path": ["salary", "bob"], "user": "alice"}, expect=True),
          "Ejemplo: te toca a ti",
          notes="alice está en la lista de jefes de bob, así que aplica la regla 2. bob leyendo el suyo: true "
                "(regla 1). dave: false, no es bob ni uno de sus jefes."),
    S("two_code", "Sintaxis antigua que aún verás en internet", old_syntax=True,
      bullets=("Qué cambió en OPA 1.0:", "Las reglas necesitan if (y contains para conjuntos)",
               "Palabras como in y every no necesitan import",
               "Estilo moderno (las formas antiguas siguen funcionando):", ":= y == en vez de =",
               "x in list en vez de list[_]"),
      code=(Code(SN + "old_syntax.rego.txt#old-managers", "Antes de OPA 1.0 (blogs de 2018)"),
            Code(SN + "salary.rego#salary-managers", "OPA 1.x (hoy)"))),
    *quiz(Quiz("dave es ingeniero: puede trabajar con repos y tickets.\n"
               "Pide aprobar un pago. ¿Qué dice OPA?",
               Code("labs/02-rbac/policy.rego#rbac-allow"), "data.lab02.rbac.allow",
               ("labs/lib", "labs/02-rbac/policy.rego"),
               {"user": "dave", "action": "payments:approve"}, expect=False),
          "Quiz 1: RBAC", notes="dave es ingeniero; payments:approve pertenece a payments-approver."),
    *quiz(Quiz("dave es contratista. Son las 19:00. ¿Está en horario laboral?",
               Code("labs/03-abac/policy.rego#abac-hours"), "data.lab03.abac.within_working_hours",
               ("labs/lib", "labs/03-abac/policy.rego"),
               {"user": "dave", "context": {"hour": 19}}, expect="undefined"),
          "Quiz 2: ABAC",
          notes="Undefined, no false: ninguna regla aplica y no hay default. Aun así allow termina en false, "
                "porque allow sí tiene default."),
    S("table", "Resumen", bullets=(
        "Ves | Significa",
        "package payments | el nombre de la política, y su ruta en la URL",
        "default allow := false | la respuesta cuando ninguna regla aplica",
        "allow if { a; b } | allow es true cuando a Y b son true",
        "allow if {a}  allow if {b} | dos reglas: allow es true si aplica una (OR)",
        "input.user | parte de la solicitud que se consulta",
        "data.managers | lo que OPA ya sabe: roles, organigrama",
        "some x in list | prueba cada x de la lista",
        "no match, no default | undefined: la app debe tratarlo como deny",
    ), notes="Déjala visible durante las demos si la gente quiere una referencia."),

    # ---------------------------------------------------------------- 0:35
    S("section", "Demos de IAM", bullets=("Del token a la decisión",)),
    S("diagram", "La confianza empieza antes de llamar a OPA", diagram="trust_inputs",
      bullets=("Verifica firma, expiración, emisor y audiencia, en el gateway o en OPA.",
               "Toma el usuario del token verificado, nunca de un header ni del body."),
      notes="Esto es exactamente el lab 04 (siguiente diapositiva, demo 2): la app reenvía el token tal cual "
            "y la acción; la política verifica firma, expiración, emisor y audiencia (tokens.verify) y luego "
            "traduce los grupos del token a permisos con data.org. La alternativa es verificar en el gateway y "
            "enviar claims; entonces OPA debe confiar en el gateway. En ambos casos: el input es una "
            "afirmación, no un hecho. Pregunta también: ¿qué tan rápido llegan a OPA las bajas y los cambios "
            "de grupo?"),
    S("code", "Decidir a partir de un token firmado",
      bullets=("Verifica firma, expiración, emisor y audiencia; después revisa los grupos",),
      code=(Code("labs/04-jwt-claims/policy.rego#jwt-allow"),), demo=2),
    S("bullets", "La misma política, dos IdPs", bullets=(
        "Los tokens estilo Okta y estilo NetIQ traen los grupos en claims distintos",
        "Un archivo (labs/lib/identity.rego) convierte ambos en la misma identidad",
        "Todas las políticas usan esa identidad, así que las decisiones son idénticas",
        "Mensaje para IAM: cambiar de proveedor de identidad sin reescribir reglas",
    ), demo=3),

    # ---------------------------------------------------------------- 0:43
    S("section", "Autorización para IA", bullets=("Los agentes son un nuevo tipo de identidad",)),
    S("diagram", "Los agentes de IA actúan en nombre de personas", diagram="agent_delegation",
      bullets=("Riesgo: confused deputy, el agente hace por ti lo que tú no puedes.",
               "Patrón habitual: las llamadas pasan por un gateway que consulta a OPA."),
      notes="Corresponde al lab 07 y a la demo 5. El agente nunca llama directamente a la herramienta. Su "
            "llamada lleva el token del usuario (o uno delegado) y la identidad del agente (X-Agent-Id en "
            "nuestra app de demo). El gateway, a menudo un servidor MCP o un API gateway, consulta a OPA, y OPA "
            "permite solo lo que pueden hacer tanto el agente como el usuario. Las herramientas de alto riesgo, "
            "como payments.create_transfer, además requieren la aprobación de otra persona. Siguiente "
            "diapositiva: esa regla."),
    S("code", "Derechos efectivos = agente ∩ usuario",
      bullets=("Simplificado del lab 07: el agente nunca suma derechos",),
      code=(Code(SN + "agent.rego#agent-effective"),), demo=5),
    S("bullets", "RAG: filtrar lo que la IA puede recuperar", bullets=(
        "El asistente solo puede usar documentos que el usuario tiene permitido ver",
        "OPA revisa cada documento recuperado contra el usuario (lab 08)",
        "La evaluación parcial puede convertir la política en un filtro de búsqueda",
    )),
    S("bullets", "En vivo: la app no tiene código de autorización", bullets=(
        "Edita la política: cambia el comportamiento, sin redesplegar nada",
        "Detén OPA: la app falla cerrado",
        "Mensaje para IAM: un solo motor de políticas para personas, servicios y agentes de IA",
    ), demo=7),

    # ---------------------------------------------------------------- 0:52
    S("section", "Política como código y auditoría", bullets=("Revisable, probada, auditable",)),
    S("bullets", "Reglas de acceso probadas como código", bullets=(
        "Cada política de este repo tiene tests, incluidos ataques",
        "  tokens expirados, alterados y de emisores no confiables",
        "CI los corre en cada cambio; los cambios pasan por code review",
    ), demo=8),
    S("bullets", "Cada decisión queda registrada", bullets=(
        "Logs de decisión: input, resultado, versión de la política, ID de decisión",
        "Envíalos al SIEM: a quién se le permitió qué, y por qué",
        "Enmascara tokens y secretos antes de registrarlos (system.log.mask)",
        "Mensaje para IAM: las reglas de acceso se vuelven artefactos auditables",
    ), notes="Señala que el log de la demo contiene el token completo. En producción, enmascáralo."),
    S("diagram", "¿Quién es dueño de cada pieza?", diagram="ownership",
      bullets=("Ejercicio: elijan una decisión de acceso real de nuestro entorno. ¿Quién es dueño de cada pieza?",),
      notes="Dejen que la sala elija una solicitud real (una app detrás de Okta, un rol gestionado en "
            "OpenText). Anoten el dueño de la política, el punto de aplicación, la fuente de datos confiable y "
            "qué pasa si OPA se cae. OPA no reemplaza al IdP ni al IGA: consume lo que ellos producen."),

    S("diagram", "El mismo motor, en otros lugares", diagram="use_cases",
      bullets=("El mismo Rego, el mismo motor. Solo cambia el input.",),
      notes="Se puede saltar si falta tiempo. Gatekeeper: OPA como admission controller de Kubernetes "
            "(open-policy-agent/gatekeeper). Envoy: el opa-envoy-plugin responde al chequeo de autorización "
            "externa (ext_authz) de Envoy. Conftest: corre tests de Rego sobre el JSON de un plan de Terraform, "
            "YAML de Kubernetes y otra configuración en CI."),
    S("bullets", "Herramientas para escribir y publicar políticas", bullets=(
        "Rego Playground: prueba una política con JSON de ejemplo en el navegador",
        "Regal: el linter de Rego, encuentra errores en tu editor",
        "Conftest: prueba planes de Terraform y archivos de Kubernetes en CI",
        "OPA Control Plane (OCP): construye y publica bundles de políticas",
    ), notes="Se puede saltar si falta tiempo. Playground: play.openpolicyagent.org. "
             "Regal: openpolicyagent.org/projects/regal. "
             "OCP: openpolicyagent.org/docs/ocp; pasó de Styra a la organización de GitHub de OPA en la CNCF "
             "después de agosto de 2025, y todavía es joven (versiones 0.x)."),

    # ---------------------------------------------------------------- 0:56
    S("section", "Preguntas", bullets=("¿Preguntas?",)),
    S("bullets", "Recursos", bullets=(
        "Documentación: openpolicyagent.org/docs",
        "Pruébalo en el navegador: play.openpolicyagent.org",
        "Linter: Regal (openpolicyagent.org/projects/regal)",
        "Labs y demos de esta charla: el repo opa-resources",
    ), notes="Íconos: Lucide (lucide.dev, ISC) y el logo de OPA (CNCF artwork); ver "
             "talk/slides/icons/LICENSE.md.\n"
             "Video citado en dos diapositivas: Anders Eknert, 'Zero Trust API Authorization with Open Policy "
             "Agent', Nordic APIs Platform Summit 2023, https://www.youtube.com/watch?v=Yo5OTz92l1Y\n"
             "Preguntas para arrancar si la sala está callada:\n"
             "¿OPA reemplaza a Okta / OpenText? No. Ellos autentican y gestionan identidades; OPA decide.\n"
             "¿De dónde vienen los datos? De los claims del token, más datos que se envían o se traen a OPA "
             "(bundles), por ejemplo datos de la organización exportados del IGA.\n"
             "¿Rendimiento? Las decisiones están en memoria y suelen tardar menos de un milisegundo, junto a "
             "la app.\n"
             "¿Quién escribe las políticas? Seguridad e IAM definen las reglas, los equipos de app integran, y "
             "todo se revisa en pull requests.\n"
             "¿Y los agentes de IA con LLMs reales? La misma política. El LLM solo elige qué herramienta pedir."),
)
