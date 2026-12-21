"""Translations of the text that render.py draws itself: diagram labels and notes boilerplate.

Slide text (titles, bullets, notes) lives in content.py (English) and content_es.py (Spanish).
A diagram label must be in LABELS_ES or in NEUTRAL; tests fail on any other.
"""

from __future__ import annotations

# Names, code, JSON and acronyms: the same in every language.
NEUTRAL = {
    "", "(PDP)", "(PEP)", "ALFA", "AWS", "AuthZEN", "Casbin", "Cedar", "Cerbos", "Conftest", "Dave",
    "Envoy", "Gatekeeper", "IdP", "OPA", "OPA (PDP)", "Okta / NetIQ", "Okta / OpenText", "Open Policy Agent",
    "OpenFGA", "Ory Keto", "Oso", "PAP", "PDP", "PEP", "PIP", "SpiceDB", "XACML", "crm.get_customer",
    "data.org", "support-copilot", "Git, CI, S3, OCP", '{"result": true}', '{"result": false}',
}

LABELS_ES = {
    # problem
    "Copied in every app": "Copiada en cada app",
    "each app reads groups\nand roles its own way": "cada app interpreta grupos\ny roles a su manera",
    "Nobody can audit it": "Nadie puede auditarla",
    "'who can approve payments?'\nmeans reading code": "'¿quién aprueba pagos?'\nimplica leer código",
    "Change needs a release": "Cambiar exige un release",
    "a rule change means\nredeploying every app": "cambiar una regla implica\nredesplegar cada app",
    # landscape
    "Standards": "Estándares",
    "OASIS, 2003 · XML": "OASIS, 2003 · XML",
    "2014 · readable XACML": "2014 · XACML legible",
    "OpenID, final 2026 · the API": "OpenID, final 2026 · la API",
    "Policy as code (ABAC)": "Política como código (ABAC)",
    "Policy as data (ReBAC)": "Política como datos (ReBAC)",
    "today's talk": "la charla de hoy",
    "Okta · Zanzibar-style": "Okta · estilo Zanzibar",
    "Zanzibar-style": "estilo Zanzibar",
    # decoupled authentication
    "Before SSO": "Antes del SSO",
    "App": "App",
    "checks passwords\nand decides access": "valida contraseñas\ny decide el acceso",
    "Today": "Hoy",
    "checks who you are": "verifica quién eres",
    "trusts a signed token,\nstill decides access": "confía en un token firmado,\npero sigue decidiendo",
    "token": "token",
    "With OPA": "Con OPA",
    "who you are": "quién eres",
    "enforces": "aplica",
    "decides": "decide",
    # where our tools sit
    "User": "Usuario",
    "identity provider": "proveedor de identidad",
    "App / API": "App / API",
    "sign in": "inicia sesión",
    "allowed?": "¿permitido?",
    "Authentication: who you are": "Autenticación: quién eres",
    "Authorization: what you may do": "Autorización: qué puedes hacer",
    # roles table
    "Role": "Rol",
    "In the OPA world": "En el mundo OPA",
    "enforcement point": "punto de aplicación",
    "decision point": "punto de decisión",
    "administration point": "punto de administración",
    "information point": "punto de información",
    "App or gateway: asks, then obeys": "App o gateway: pregunta y obedece",
    "OPA: evaluates the Rego policy": "OPA: evalúa la política Rego",
    "Git, pull requests and CI": "Git, pull requests y CI",
    "JWT claims and data bundles": "Claims del JWT y bundles de datos",
    # pep/pdp
    "Request": "Solicitud",
    "user, app, agent": "usuario, app, agente",
    "Service (PEP)": "Servicio (PEP)",
    "Policy (Rego)": "Política (Rego)",
    "Data (JSON)": "Datos (JSON)",
    "Query (JSON input)": "Consulta (input JSON)",
    "Decision (JSON)": "Decisión (JSON)",
    # fail closed
    "{}  (undefined)": "{}  (indefinido)",
    "OPA unreachable or error": "OPA caído o con error",
    "Allow: 200, send the data": "Permitir: 200, enviar datos",
    "Deny: 403, OPA said no": "Denegar: 403, OPA dijo no",
    "Deny: 503, no decision": "Denegar: 503, sin decisión",
    # deployments
    "Sidecar": "Sidecar",
    "Central service": "Servicio central",
    "Go library": "Librería Go",
    "Local HTTP": "HTTP local",
    "Network HTTP": "HTTP por red",
    "In process": "En proceso",
    "the app calls OPA\non the same host": "la app llama a OPA\nen el mismo host",
    "several apps share\none OPA service": "varias apps comparten\nun servicio OPA",
    "the app evaluates\npolicy itself (Go SDK)": "la app evalúa la\npolítica (SDK de Go)",
    # bundles
    "Bundle service": "Servicio de bundles",
    "one or many instances": "una o varias instancias",
    "Application": "Aplicación",
    "request bundle": "pide el bundle",
    "Policy and data": "Política y datos",
    "query": "consulta",
    "decision": "decisión",
    "Decision logs and status": "Logs de decisión y estado",
    "to the SIEM and monitoring": "al SIEM y al monitoreo",
    # trust inputs
    "Identity provider": "Proveedor IdP",
    "App (PEP)": "App (PEP)",
    "passes the raw token,\ntrusts nothing else": "reenvía el token tal cual,\nno confía en nada más",
    "1. checks the token\n2. groups → permissions": "1. valida el token\n2. grupos → permisos",
    "roles → permissions": "roles → permisos",
    "signed token": "token firmado",
    "token + action": "token + acción",
    "Lab 04 · or check it in the gateway and send only verified claims":
        "Lab 04 · o valídalo en el gateway y envía solo claims verificados",
    # agents
    "the user": "el usuario",
    "AI agent": "Agente de IA",
    "Gateway (PEP)": "Gateway (PEP)",
    "or MCP server": "o servidor MCP",
    "Tool / API": "Herramienta / API",
    "asks": "pide",
    "tool call + token\n+ agent ID": "llamada + token\n+ ID del agente",
    "if allowed": "si se permite",
    "allowed = agent ∩ user,\nplus approval for high-risk tools":
        "permitido = agente ∩ usuario,\nmás aprobación si es de alto riesgo",
    "check": "consulta",
    # ownership
    "Policy owner": "Dueño de la política",
    "Security / IAM:\nwrite and review the rules": "Seguridad / IAM:\nescribe y revisa las reglas",
    "App / gateway team": "App / gateway",
    "build the input, enforce,\nfail closed": "arma el input, aplica,\nfalla cerrado",
    "Data owners": "Dueños de los datos",
    "Okta, OpenText, IGA:\nkeep facts true and fresh": "Okta, OpenText, IGA:\ndatos correctos y al día",
    "Operations": "Operaciones",
    "run OPA, watch health,\nship decision logs": "opera OPA, vigila su salud,\nenvía los logs",
    # use cases
    "Kubernetes: checks each resource\nbefore the cluster accepts it":
        "Kubernetes: revisa cada recurso\nantes de que el clúster lo acepte",
    "Service mesh: the proxy asks OPA\non every request": "Service mesh: el proxy consulta\na OPA en cada solicitud",
    "CI: checks Terraform plans and\nconfig files before deploy":
        "CI: revisa planes de Terraform\ny configuración antes del deploy",
}

# Boilerplate the renderer writes into speaker notes.
NOTES = {
    "en": {"quiz": "Ask the room first. Answer: OPA says {answer}", "demo": "Demo", "say": "Say",
           "expect": "Expect", "extra": "Extra"},
    "es": {"quiz": "Pregunta primero a la sala. Respuesta: OPA dice {answer}", "demo": "Demo",
           "say": "Di", "expect": "Esperado", "extra": "Extra"},
}
