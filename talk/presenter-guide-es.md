# Guía del presentador: Open Policy Agent, autorización como código

Lee esta guía de principio a fin mientras presentas. Sigue la presentación en
español (`talk/slides/out/opa-talk-60-es.pptx`) diapositiva por diapositiva. La
versión en inglés (`opa-talk-60.pptx`) tiene las mismas diapositivas en el mismo
orden, así que los números sirven para las dos.

La presentación en español no está en git, porque lleva la plantilla de Optima.
Para generarla, copia `20260312 TemplateoptimaLatam.pptx` en `reference/` y
corre `talk/slides/make.sh`.

Cada diapositiva tiene:

- **Pantalla:** lo que se ve, para que sepas dónde estás.
- **Di:** lo que vas a decir, escrito como texto hablado. No lo leas palabra por
  palabra; está ahí para que nunca te quedes en blanco.
- **Haz:** solo en las diapositivas de demo. Los comandos exactos, lo que deberías
  ver y qué abrir si algo falla.
- **Siguiente:** el puente hacia la siguiente diapositiva.

Duración total: 60 minutos, con unos 4 minutos de preguntas. Las notas del
orador de cada diapositiva tienen el mismo contenido en versión corta.

Los términos técnicos se quedan en inglés, como en la presentación: *allow*,
*deny*, *default*, *undefined*, *bundle*, *confused deputy*, PEP, PDP. El código
y los comandos no se traducen.

---

## El día anterior

Corre todo desde la **raíz del repo**.

```bash
brew install opa                                  # o ver labs/00-setup
docker pull openpolicyagent/opa:1.23.0 python:3.12-slim
(cd demo && docker compose up -d --build && ./smoke.sh)
talk/record-fallback.sh                           # actualiza las grabaciones de talk/recorded/
scripts/test.sh                                   # todos los tests de políticas deben dar PASS
talk/slides/make.sh                               # vuelve a generar las presentaciones
```

- [ ] `smoke.sh` termina con `all checks passed`.
- [ ] `scripts/test.sh` termina con `PASS` y `OK`.
- [ ] `talk/recorded/` tiene archivos nuevos, incluidos los `09-compose-*`.
- [ ] Abre la presentación en PowerPoint o Keynote y pasa por todas las diapositivas una vez.
- [ ] Ensaya una vez las demos 2, 3, 5, 7 y 8 siguiendo esta guía.

## 15 minutos antes

- [ ] Docker Desktop está corriendo. Levanta el stack: `cd demo && docker compose up -d && ./smoke.sh && cd ..`
- [ ] Terminal abierta **en la raíz del repo**. Letra grande (20pt o más), con buen contraste.
- [ ] Una segunda pestaña de terminal, también en la raíz del repo, para la edición en vivo de la demo 7.
- [ ] Un editor abierto en `labs/07-ai-agent-tools/policy.rego`, línea 23.
- [ ] `talk/demo-script.md` abierto en algún lugar desde donde puedas copiar.
- [ ] `talk/recorded/` abierto en Finder, por si falla una demo.
- [ ] Notificaciones apagadas. No hace falta Wi-Fi una vez descargadas las imágenes.
- [ ] `git status` limpio en `labs/`. La demo 7 edita un archivo y luego lo reviertes.

## Tiempos de un vistazo

| Reloj | Diapositivas | Sección |
|---|---|---|
| 0:00 | 1–2 | Apertura |
| 0:02 | 3–9 | El problema |
| 0:08 | 10–17 | Qué es OPA |
| 0:17 | 18–31 | Leer Rego |
| 0:35 | 32–35 | Demos de IAM (demos 2 y 3) |
| 0:43 | 36–40 | Autorización para IA (demos 5 y 7) |
| 0:52 | 41–46 | Política como código y auditoría (demo 8) |
| 0:56 | 47–48 | Preguntas |

**¿Vas atrasado?** Salta las diapositivas 45 y 46. Después, en la demo 3 corre
solo el segundo comando. Nunca cortes los quizzes: ahí es donde la gente aprende
a leer Rego.

**¿Vas adelantado?** Corre la demo 4 (separación de funciones) después de la
diapositiva 35, o la demo 6 (RAG) en la diapositiva 39. Las dos están en la
sección de labs al final.

---

## Apertura (0:00)

### 1 · Open Policy Agent: autorización como código

**Pantalla:** portada.

**Di:** "Hoy vamos a hablar de la mitad de IAM que normalmente no vemos: la
autorización, lo que alguien puede hacer una vez que ya inició sesión. Les voy a
mostrar dónde encaja Open Policy Agent junto a Okta y OpenText, y al final van a
poder leer una política básica de OPA y predecir su respuesta."

### 2 · Agenda

**Pantalla:** las siete partes de la charla.

**Di:** "Empezamos con el problema, luego qué es OPA, y después quince minutos
leyendo su lenguaje, Rego, con un par de quizzes. Después vienen demos en vivo
con tokens, dos proveedores de identidad y agentes de IA, y terminamos con tests
y auditoría. Las demos son en vivo; si alguna falla tengo grabaciones, así que
sin estrés."

**Siguiente:** "Entonces, ¿cuál es el problema?"

## El problema (0:02)

### 3 · El problema: la autorización está dispersa

**Pantalla:** tres íconos: copiada en cada app, nadie puede auditarla, cambiar exige un release.

**Di:** "Hace mucho que centralizamos la identidad. Okta y OpenText saben quién es
cada persona. Pero las reglas de acceso, quién puede aprobar un pago, quién
puede ver un salario, viven dentro de cada aplicación. Eso nos deja tres dolores.
Cada app interpreta los grupos a su manera. Nadie puede responder '¿quién puede
aprobar pagos?' sin leer código. Y cambiar una regla implica un release de cada
app que tiene una copia de ella."

**Siguiente:** "Separemos las dos palabras que usamos para todo esto."

### 4 · Autenticación vs autorización

**Pantalla:** autenticación = ¿quién eres?; autorización = ¿qué puedes hacer, aquí y ahora?

**Di:** "Autenticación es quién eres: SSO, MFA, identidades, grupos, tokens. Ese es
nuestro mundo. Autorización es qué puedes hacer, aquí y ahora, y hoy normalmente
se decide dentro de cada aplicación, en código propio. Nuestras herramientas
alimentan la autorización, pero la decisión final casi siempre queda fuera de
nuestra vista."

### 5 · El panorama de la autorización

**Pantalla:** línea de tiempo de estándares (XACML, ALFA, AuthZEN) y dos familias de motores.

**Di:** "Varios motores hacen este trabajo. Cambia cómo se escriben las reglas. A
la izquierda, política como código: las reglas se escriben en un lenguaje y
deciden a partir de atributos. OPA es el tema de hoy; Cerbos es de la misma
familia. A la derecha, política como datos: el acceso se guarda como relaciones,
por ejemplo 'alice es editora del documento 1', el modelo del paper Zanzibar de
Google. OpenFGA es el motor detrás de Okta Fine Grained Authorization. Arriba,
los estándares: XACML nos dio el vocabulario, y AuthZEN estandariza la pregunta
que hace una app, para que los motores sean intercambiables."

**Tip:** si preguntan "¿OPA u OpenFGA?": "Son familias distintas. OPA cuando la
regla es una condición sobre atributos; OpenFGA cuando la regla es un grafo de
relaciones. Muchas empresas usan los dos. Los veremos en próximas sesiones."

### 6 · Ya desacoplamos la autenticación

**Pantalla:** antes del SSO, hoy con Okta, después con OPA.

**Di:** "Hace veinticinco años cada app tenía su propio login. Lo sacamos a un
proveedor de identidad, y por eso existe Okta. OAuth da un token, OIDC dice quién
eres, y un JWT evita consultas extra. Pero ninguno dice qué puedes hacer en esta
app. OPA hace con la autorización el mismo movimiento que el IdP hizo con el
login."

### 7 · La autorización hoy: escondida en cada app

**Pantalla:** una función en Python con nombres de grupo fijos y un número mágico.

**Di:** "Así se ve normalmente la autorización. Un nombre de grupo fijo en el
código, una bandera `is_admin`, un límite de diez mil. Ahora multiplíquenlo por
cada app, cada lenguaje, cada equipo. Pregunta para ustedes: ¿quién puede aprobar
pagos aquí, y dónde se decide eso? La respuesta honesta es: en muchos lugares, en
código que nunca revisamos."

### 8 · Dónde están nuestras herramientas

**Pantalla:** Usuario → Okta / NetIQ → App → OPA.

**Di:** "Esta es la división. El proveedor de identidad prueba quién eres y le
entrega un token a la app. Después la app le pregunta a OPA: ¿esto está
permitido? La app aplica, OPA decide."

### 9 · Aplicar aquí, decidir allá

**Pantalla:** tabla con PEP, PDP, PAP, PIP y quién cumple cada rol.

**Di:** "Cuatro nombres que van a ver en todos los diagramas a partir de ahora.
Vienen de XACML, el estándar XML anterior; OPA cumple los mismos roles. El punto
de aplicación es la app o el gateway: pregunta y obedece. El punto de decisión es
OPA. El punto de administración es Git: las políticas cambian con pull requests.
El punto de información son los claims del JWT y los bundles de datos. El mensaje
para nosotros: esta lógica también es asunto de IAM."

**Tip:** si preguntan "¿por qué no revisar solo en el API gateway?": "Es rápido,
pero todo lo que está detrás del gateway queda sin revisar. Zero trust significa
que cada servicio pregunta, y OPA mantiene un solo conjunto de reglas en vez de
una copia por servicio."

**Siguiente:** "Veamos entonces qué es OPA."

## Qué es OPA (0:08)

### 10 · Qué es OPA

**Pantalla:** sección: un motor de políticas de propósito general.

**Di:** "OPA, Open Policy Agent. Un motor de políticas de propósito general."

### 11 · OPA: entra JSON, sale una decisión

**Pantalla:** Solicitud → Servicio (PEP) → OPA (PDP), con la política y los datos alimentando a OPA.

**Di:** "El modelo es simple. Llega una solicitud a tu servicio. El servicio le
manda a OPA una pregunta en JSON. OPA la evalúa contra la política, escrita en
Rego, y los datos que ya tiene, y devuelve una decisión, también en JSON. El
servicio la aplica."

### 12 · Cualquier JSON de entrada y de salida

**Pantalla:** ejemplos de entradas, salidas y preguntas.

**Di:** "La entrada puede ser cualquier cosa: un nombre de usuario, una ruta de
URL, un objeto de Kubernetes. La salida también: un booleano, un mensaje, un
objeto con razones. Por eso el mismo motor puede responder '¿puede el usuario X
hacer Y sobre Z?', '¿qué registros puede ver bob?' y '¿qué reglas rompe este
deployment?'"

### 13 · Una decisión es una llamada HTTP

**Pantalla:** `POST /v1/data/slides/salary/allow` con un input, y `{"result": true}`.

**Di:** "Esta es toda la integración. El nombre del package más el nombre de la
regla forman la URL. La pregunta va en `input` y la respuesta vuelve en `result`.
Esta solicitud exacta se prueba en nuestro build, así que es real."

**Tip:** si preguntan por AuthZEN: "La OpenID AuthZEN Authorization API, final
desde enero de 2026, estandariza esta llamada como `POST /access/v1/evaluation`
con subject, action y resource, y responde `{"decision": true}`. El núcleo de
OPA mantiene su propia API; los motores basados en OPA pasan las pruebas de
interoperabilidad de AuthZEN con un adaptador delgado, igual que Cerbos, OpenFGA
y Okta."

### 14 · Todo lo que no sea true es un deny

**Pantalla:** true → 200, false → 403, `{}` → 503, OPA caído → 503.

**Di:** "Importante para quien integre: un HTTP 200 de OPA no es un allow. Hay que
leer `result`. True significa adelante. False significa que OPA dijo que no:
403. Un objeto vacío significa que ninguna regla aplicó y nadie decidió, y OPA
caído es lo mismo: 503. En todos los casos menos true, no se entregan los datos.
Nuestra app de demo hace exactamente esto, y en la demo 7 vamos a detener OPA
para verlo."

### 15 · Dónde se ejecuta

**Pantalla:** sidecar, servicio central, librería Go.

**Di:** "Tres formas de correrlo. Un sidecar junto a cada app, por HTTP local, la
opción habitual. Un servicio central compartido por varias apps, por red. O
embebido como librería de Go, en el mismo proceso. La política y los datos están
en memoria, así que las decisiones suelen tardar mucho menos de un milisegundo, y
OPA no hace llamadas externas mientras evalúa, salvo que una política use
`http.send` explícitamente."

### 16 · Distribuir la política y observar su uso

**Pantalla:** servidor de bundles → OPA → app, más los logs de decisión.

**Di:** "¿Cómo llegan las políticas a OPA? OPA descarga bundles, política más
datos, desde un servidor de bundles: Git, CI, S3. Sigue decidiendo con el último
bundle válido, así que un servidor lento nunca bloquea una decisión. En la otra
dirección, OPA reporta su estado y los logs de decisión, que pueden ir al SIEM."

### 17 · OPA hoy

**Pantalla:** Apache 2.0, graduado en la CNCF en 2021, OPA 1.0 en diciembre de 2024, mantenedores a Apple en agosto de 2025.

**Di:** "Open source, Apache 2.0, proyecto graduado de la CNCF desde 2021. OPA 1.0
salió en diciembre de 2024 con la sintaxis moderna de Rego que van a ver hoy. En
agosto de 2025 los creadores de OPA y muchos mantenedores se unieron a Apple; el
proyecto sigue en la CNCF con gobernanza abierta. Se usa en APIs, Kubernetes,
CI/CD, Terraform y filtrado de datos. Una advertencia: la mayoría de los blogs
que van a encontrar son de 2018, con la sintaxis antigua. Les voy a mostrar la
diferencia."

**Siguiente:** "Ahora la parte principal: leer Rego."

## Leer Rego (0:17)

Ve más lento aquí. Esta sección es el motivo por el que la gente vino. Lee el
código en voz alta.

### 18 · Leer Rego

**Pantalla:** sección: leer una política y predecir su respuesta.

**Di:** "El objetivo de los próximos quince minutos: mirar una política y predecir
qué responde. No necesitan escribir Rego, solo leerlo."

### 19 · Anatomía de una política

**Pantalla:** `package`, `default allow := false`, `allow if { ... }`.

**Di:** "Tres partes. `package` es el nombre de la política, y su ruta en la URL.
`default allow := false` es la respuesta cuando ninguna regla aplica. Y `allow
if`, con un bloque entre llaves, es una regla. Léanla en voz alta conmigo: allow
es false, salvo que todas las líneas dentro de las llaves sean true. Aquí: el
método es GET, y la ruta es salary seguida de tu propio nombre de usuario."

### 20 · Undefined no es false

**Pantalla:** tres puntos sobre undefined.

**Di:** "Esto sorprende a todos. Si ninguna regla aplica y no hay default, el
resultado no es false. Es undefined: OPA no tiene respuesta. Por eso escribimos
`default allow := false`, que convierte 'nada aplicó' en un no explícito. Y la
app debe tratar todo lo que no sea true como deny. Fallar cerrado."

### 21 · Dentro de una regla, las líneas son AND

**Pantalla:** la regla "leer tu propio salario".

**Di:** "Dentro de una regla, todas las líneas deben ser true para que la regla
aplique. Línea uno Y línea dos. Si alguna línea es false, la regla no aplica."

### 22 · Reglas con el mismo nombre son OR

**Pantalla:** dos reglas `allow`: admin con MFA, o auditor.

**Di:** "Varias reglas con el mismo nombre son OR: basta con una. Aquí un admin
necesita MFA; un auditor no. Pregunta rápida: ¿un admin sin MFA?"

Espera una respuesta. **Respuesta:** false. La primera regla falla por el MFA, la
segunda necesita el rol de auditor, y el default es false.

### 23 · input vs data

**Pantalla:** input = la solicitud; data = lo que OPA ya sabe.

**Di:** "Dos fuentes de hechos. `input` es la solicitud, que llega con cada
pregunta: quién, qué acción, qué recurso, y contexto como la hora o el
dispositivo. `data` es lo que OPA ya sabe: roles, organigrama, dueños de
recursos, a menudo exportados del IGA, cargados con bundles y actualizados en
segundo plano."

### 24 · some … in: buscar en una colección

**Pantalla:** `is_manager`, que recorre `data.managers` con `some employee, managers in`.

**Di:** "`some ... in` recorre una colección. Aquí pasa por el mapa de jefes y
nos da, uno a uno, cada empleado y su lista de jefes. Léanlo así: ¿hay algún
empleado cuya lista de jefes contenga a quien pregunta? Si lo hay, `is_manager`
es true."

**Tip:** con una sola variable, `some x in data.managers` da los valores (las
listas de jefes), no los nombres. Para tener los nombres, pide los dos: `some
employee, managers in`.

### 25 · Ejemplo: leer tu propio salario

**Pantalla:** regla 1, los empleados leen su propio salario.

**Di:** "Este es el ejemplo clásico del deck original de OPA, reescrito con la
sintaxis actual. Regla uno: los empleados pueden leer su propio salario."

### 26 · Ejemplo: …y el de su equipo

**Pantalla:** regla 2, los jefes leen el salario de su equipo; el mapa `data.managers`.

**Di:** "Regla dos: y el salario de cualquiera que dirijan. Léanla de arriba
abajo: la ruta empieza por salary, `:=` toma el nombre del empleado de la ruta,
y quien pregunta tiene que estar en la lista de jefes de ese empleado. Los datos
dicen que los jefes de bob son alice y fred, y que el jefe de alice es fred."

### 27 · Ejemplo: te toca a ti

**Pantalla:** "¿Puede alice leer el salario de bob?" con la regla y el input.

**Di:** "Les toca a ustedes. alice pide el salario de bob. ¿Se permite o no?"

Espera respuestas. **Respuesta:** true. alice está en la lista de jefes de bob,
así que aplica la regla 2. Si hay tiempo, pregunta más: bob leyendo el suyo es
true (regla 1); dave leyendo el de bob es false, no es bob ni uno de sus jefes.

### 28 · Sintaxis antigua que aún verás en internet

**Pantalla:** la misma regla antes de OPA 1.0 y en OPA 1.x.

**Di:** "Si buscan en internet van a encontrar la versión de la izquierda. Qué
cambió en OPA 1.0: las reglas necesitan `if`, y los conjuntos usan `contains`.
Palabras como `in` y `every` ya no necesitan import. El estilo moderno además usa
`:=` y `==` en vez de `=`, y `x in list` en vez de `list[_]`, pero las formas
antiguas siguen funcionando. Si ven `allow = true {` sin `if`, están leyendo un
blog de 2018."

### 29 · Quiz 1: RBAC

**Pantalla:** "dave es ingeniero: puede trabajar con repos y tickets. Pide aprobar
un pago. ¿Qué dice OPA?" (lab 02).

**Di:** "Quiz uno. Control de acceso por roles. dave es ingeniero, así que puede
trabajar con repos y tickets. Pide aprobar un pago. ¿Qué dice OPA?"

Espera. **Respuesta:** false. dave es ingeniero; `payments:approve` pertenece al
rol `payments-approver`, que él no tiene.

### 30 · Quiz 2: ABAC

**Pantalla:** "dave es contratista. Son las 19:00. ¿Está en horario laboral?" (lab 03).

**Di:** "Quiz dos. Por atributos. dave es contratista y son las siete de la tarde.
¿Está en horario laboral?"

Espera. La mayoría dice false. **Respuesta:** undefined. La regla de empleados no
aplica, la de contratistas falla por la hora, y `within_working_hours` no tiene
default. Recuérdales la diapositiva 20: undefined no es false. Aun así el `allow`
final es false, porque `allow` sí tiene default.

### 31 · Resumen

**Pantalla:** tabla de lo que ves y lo que significa.

**Di:** "Aquí está todo en una diapositiva: package, default, AND dentro de una
regla, OR entre reglas, input, data, some-in, y undefined. Sáquenle una foto si
quieren; la dejo un momento."

**Siguiente:** "Ahora veamos esto con tokens reales."

## Demos de IAM (0:35)

### 32 · Demos de IAM

**Pantalla:** sección: del token a la decisión.

**Di:** "Ahora la parte más cercana a nuestro trabajo diario: tokens de un
proveedor de identidad."

### 33 · La confianza empieza antes de llamar a OPA

**Pantalla:** IdP → token firmado → App (PEP) → token + acción → OPA, con `data.org`.

**Di:** "Antes de que OPA decida algo, alguien tiene que verificar el token. En el
lab 4, la app pasa el token tal cual y la acción, y la política misma revisa la
firma, la expiración, el emisor y la audiencia, y después convierte los grupos
del token en permisos usando los datos de la organización. OPA no tiene que
creerle a nadie: revisa la prueba por sí mismo.

Muchos equipos lo hacen distinto: el gateway revisa el token y le pasa a OPA solo
los claims como JSON simple, por ejemplo usuario carol, grupo finance-analyst.
Es más simple, pero un JSON simple no lleva firma, así que OPA no puede detectar
claims falsos. Depende de que el gateway de verdad haga la revisión, y de que
nada le dé la vuelta al gateway. Piensen en un portero que revisa tu
identificación y te pone una pulsera: dentro del bar solo miran pulseras.

En ambos casos, el input es una afirmación, no un hecho. Nunca tomen el usuario
de un header ni del body de la solicitud."

**Tip:** si alguien pregunta cuál es mejor: revisar en el gateway es común y está
bien, porque el token se revisa una sola vez en el borde, siempre que nada pueda
llegar a la app ni a OPA sin pasar por el gateway, por ejemplo con mTLS.
Revisarlo también en OPA es defensa en profundidad: reenvía el token original, y
si algo pasa por fuera del gateway, los claims falsos igual se rechazan.

**Tip:** una buena pregunta para la sala: "¿Qué tan rápido llegan las bajas y los
cambios de grupo al token, y a los datos que tiene OPA?"

Si te la devuelven, la respuesta tiene dos mitades:

- **El token cambia solo tan rápido como expira.** Sus claims quedan fijos al
  emitirse, así que el token de alguien que se fue sigue con los grupos viejos
  hasta que expira: a menudo una hora por defecto, configurable en Okta y NetIQ.
  Buena práctica: access tokens de vida corta (unos 5–15 minutos), revocar el
  refresh token y la sesión al dar de baja, y en las apps más sensibles empujar
  la revocación de inmediato con OpenID Shared Signals / CAEP u Okta Universal
  Logout.
- **Los datos de OPA cambian solo tan rápido como el pipeline.** Exportación del
  IGA/IdP → servidor de bundles → sondeo de OPA (por ejemplo cada 30–120
  segundos). Buena práctica: exportar con eventos de cambio, no de noche; sondear
  seguido o empujar los cambios (la API de datos de OPA, OPAL); y alertar cuando
  el bundle esté viejo (la API de status de OPA muestra la última activación).
- **La regla de diseño:** lo que debe aplicarse rápido va en `data`, que se revisa
  en cada solicitud, así que manda sobre un token todavía válido. Por ejemplo
  `deny if input.user in data.org.disabled_users` bloquea a quien se fue en un
  minuto o dos, aunque su token siga válido otros 40.

En una frase: "El token es una foto. Mantenlo corto, pon en los datos de OPA lo
que debe cambiar rápido, y actualiza esos datos con eventos, no de noche."

### 34 · Decidir a partir de un token firmado

**Pantalla:** la regla del lab 04: `tokens.verify` y después la revisión de grupos.

**Haz: demo 2 (lab 04).** Terminal en la raíz del repo.

1. Muestra lo que el proveedor de identidad le entrega a la app:

   ```bash
   opa eval -f pretty -d labs/lib 'io.jwt.decode(data.tokens.mint(data.fixtures.okta_claims("carol")))[1]'
   ```

   **Esperado:** los claims de carol: `iss` es el emisor de Okta, y `groups` son
   `finance-analyst` y `payments-creator`.

2. Pide una decisión:

   ```bash
   opa eval -f raw -d labs/lib -d labs/04-jwt-claims/policy.rego \
     'data.lab04.jwt.allow with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "action": "invoices:read"}'
   ```

   **Esperado:** `true`.

3. Opcional: presiona la flecha hacia arriba, cambia `invoices:read` por
   `payments:approve` y córrelo otra vez. **Esperado:** `false`.

**Di:** "Esto es lo que nos entrega el IdP. OPA lo verifica y después decide.
Cambio la acción a `payments:approve` y es false: carol crea pagos, no los
aprueba."

**Si falla:** abre `talk/recorded/04-jwt-decode.txt` y `04-jwt-allow.txt`.

### 35 · La misma política, dos IdPs

**Pantalla:** tokens estilo Okta y estilo NetIQ normalizados por un solo archivo.

**Haz: demo 3 (lab 05).**

1. Muestra qué distinto describen los dos proveedores a la misma persona:

   ```bash
   opa eval -f pretty -d labs/lib '[data.fixtures.okta_claims("bob"), data.fixtures.netiq_claims("bob")]'
   ```

   **Esperado:** dos objetos. Okta tiene `groups` y `dept`; NetIQ tiene `roles`
   estilo LDAP como `cn=payments-approver,ou=roles,o=ardent`, más `mail` y `department`.

2. Haz la misma pregunta con los dos tokens:

   ```bash
   for p in okta netiq; do
     opa eval -f raw -d labs/lib -d labs/05-vendor-neutral/policy.rego \
       "data.lab05.neutral.allow with input as {\"token\": data.tokens.mint(data.fixtures.${p}_claims(\"bob\")), \"action\": \"payments:approve\"}"
   done
   ```

   **Esperado:** `true` y `true`.

**Di:** "La misma persona, dos tokens muy distintos, la misma respuesta. Solo
`labs/lib/identity.rego` conoce la diferencia. Cambiar de proveedor de identidad
toca un archivo, no cada regla. Para un equipo que maneja Okta y OpenText, ese es
el punto."

**Si falla:** `talk/recorded/05-two-tokens.txt` y `05-same-decision.txt`.

**Siguiente:** "Ahora un nuevo tipo de identidad: los agentes de IA."

## Autorización para IA (0:43)

### 36 · Autorización para IA

**Pantalla:** sección: los agentes son un nuevo tipo de identidad.

**Di:** "Los agentes son un nuevo tipo de identidad, y actúan en nombre de
personas."

### 37 · Los agentes de IA actúan en nombre de personas

**Pantalla:** Dave → Agente de IA → Gateway (PEP) → Herramienta, con el gateway consultando a OPA.

**Di:** "El riesgo tiene nombre: el confused deputy. Un agente que hace por ti lo
que tú no podrías hacer. El patrón habitual hoy: el agente nunca llama
directamente a la herramienta. Su llamada pasa por un gateway, a menudo un
servidor MCP o un API gateway, con el token del usuario y la identidad del
agente. El gateway consulta a OPA, y OPA permite solo lo que pueden hacer tanto
el agente como el usuario. Las herramientas de alto riesgo, como crear una
transferencia de pago, además necesitan la aprobación de otra persona."

### 38 · Derechos efectivos = agente ∩ usuario

**Pantalla:** `effective := agents[input.agent] & users[input.user]`.

**Di:** "Esta es esa regla. Los permisos efectivos son la intersección: lo que
puede hacer el agente y lo que puede hacer el usuario. El agente nunca suma
derechos."

**Haz: demo 5 (lab 07).**

1. El confused deputy, bloqueado:

   ```bash
   opa eval -f pretty -d labs/lib -d labs/07-ai-agent-tools/policy.rego \
     'data.lab07.agents.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("dave")), "agent_id": "support-copilot", "tool": "crm.get_customer"}'
   ```

   **Esperado:** `"allow": false`, `effective_permissions: ["tickets:read"]`,
   razón `user dave is not allowed customers:read`.

2. Una herramienta de alto riesgo con la aprobación de una segunda persona:

   ```bash
   opa eval -f pretty -d labs/lib -d labs/07-ai-agent-tools/policy.rego \
     'data.lab07.agents.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "agent_id": "finance-agent", "tool": "payments.create_transfer", "approval": {"approved_by": "bob"}}'
   ```

   **Esperado:** `"allow": true`, sin razones.

**Di:** "El agente podría leer clientes, pero dave no, así que a través del agente
tampoco puede. Las herramientas de alto riesgo necesitan que apruebe otra
persona. En el lab la aprobación es solo un nombre; en producción sería un token
de aprobación firmado o una consulta al sistema de workflow."

**Si falla:** `talk/recorded/07-confused-deputy.txt` y `07-approved-transfer.txt`.

### 39 · RAG: filtrar lo que la IA puede recuperar

**Pantalla:** tres puntos sobre filtrar documentos para un asistente.

**Di:** "El otro caso de IA: la recuperación de documentos. Un asistente solo
debería usar documentos que el usuario tiene permitido ver; si no, la IA se
convierte en una forma de saltarse los permisos de origen. OPA puede revisar cada
documento recuperado contra el usuario, eso es el lab 8, y con la evaluación
parcial puede convertir la política en un filtro de búsqueda que se manda a la
base de datos vectorial."

**Si alguien pregunta qué es RAG:** retrieval-augmented generation (generación
aumentada por recuperación), la forma en que la mayoría de los asistentes de una
empresa responden sobre documentos internos. Con la pregunta se busca en un
almacén de documentos (normalmente una base de datos vectorial), los fragmentos
que mejor coinciden van al prompt, y el modelo responde a partir de ellos. El
modelo no sabe nada de la empresa salvo lo que le entrega la recuperación.

**Por qué es un problema de autorización:** la búsqueda encuentra los documentos
más relevantes, no los que el usuario puede leer. Si carol, de finanzas, pregunta
algo y lo que mejor coincide es un documento restringido de seguridad, el modelo
se lo resume, y nadie ve nunca un "acceso denegado".

**Dónde entra OPA (lab 08, `labs/08-rag-filtering/policy.rego`):** entre la
búsqueda y el prompt.

```
pregunta → búsqueda vectorial → documentos candidatos → OPA: ¿cuáles puede ver carol? → solo esos van al prompt
```

La app manda el token de carol y los documentos candidatos con sus etiquetas
(departamento, clasificación, grupos permitidos). Un documento se permite cuando
su nivel de acceso cubre la clasificación (public 0, internal 1, confidential 2,
restricted 3) y además es público, de su departamento, o compartido con uno de
sus roles. Con el ejemplo del lab, carol (finanzas, nivel 2) obtiene
`["d1", "d3"]`: d1 es público, d3 es confidencial de finanzas, y d4 (restringido,
de seguridad) se descarta, así que nunca llega al modelo.

**Evaluación parcial (el tercer punto):** filtrar después de la búsqueda tiene un
hueco: si los 10 primeros resultados están todos prohibidos, carol no obtiene
respuesta aunque más abajo haya documentos permitidos. La versión mejor filtra
dentro de la búsqueda: se le pregunta a OPA "¿qué haría que un documento esté
permitido para carol?" con el documento como desconocido, y devuelve condiciones
como `classification = "public"`, o `classification = "confidential"` y
`department = "finance"`. La app las convierte en el filtro de metadatos de la
base de datos vectorial. Las reglas siguen en un solo lugar, la política, pero
las aplica el motor de búsqueda. La salida completa está en
`labs/08-rag-filtering/partial-expected.txt`.

En una frase: "El modelo solo puede revelar lo que la recuperación le da. Pon a
OPA entre la búsqueda y el prompt, o mejor, convierte la política en el filtro de
búsqueda."

**¿Vas adelantado?** Corre aquí la demo 6 (ver la sección de labs, lab 08).

### 40 · En vivo: la app no tiene código de autorización

**Pantalla:** tres puntos: editar la política, detener OPA, un solo motor para personas, servicios y agentes.

**Haz: demo 7 (el stack en vivo).** El stack debe estar corriendo (`docker
compose ps` muestra `app` y `opa`).

1. Smoke test y una solicitud real a través de la app:

   ```bash
   cd demo && ./smoke.sh
   curl -s -X POST -H "Authorization: Bearer $(cat tokens/okta-bob.jwt)" -H "X-Agent-Id: support-copilot" \
     localhost:8080/agent/tools/crm.get_customer
   ```

   **Esperado:** ocho líneas `PASS` y `all checks passed`; después el curl
   devuelve datos del cliente (HTTP 200). bob puede leer clientes, y el agente
   también.

2. **Edición en vivo.** En el editor, abre `labs/07-ai-agent-tools/policy.rego`.
   En la línea 23, borra `"customers:read", ` de la entrada `support-copilot` y
   guarda. Vuelve a correr el curl (flecha hacia arriba). **Esperado:**
   `forbidden`, HTTP 403. Sin reiniciar, sin redesplegar. Después reviértelo,
   desde la segunda pestaña de terminal, en la raíz del repo:

   ```bash
   git checkout labs/07-ai-agent-tools/policy.rego
   ```

3. **Log de decisión.** Todavía en `demo/`:

   ```bash
   docker compose logs --no-log-prefix opa | grep decision_id | tail -1
   ```

   **Esperado:** una línea JSON con `decision_id`, el `input` (incluido el token
   completo), el `result` y la versión de OPA.

4. **Fallar cerrado.**

   ```bash
   docker compose stop opa
   ```

   Vuelve a correr el curl. **Esperado:** HTTP 503, sin datos. Después levántalo
   otra vez: `docker compose start opa`.

**Di:** "La app no sabe qué es un agente ni un rol. Cambió la política, cambió el
comportamiento, sin redesplegar nada. Cada decisión queda registrada. Si OPA se
cae, nadie entra. Un solo motor para personas, servicios y agentes de IA."

**Si falla:** no depures en el escenario. Abre
`talk/recorded/09-compose-smoke.txt`, `09-compose-deputy.txt` y
`09-decision-log.txt`. Si la edición en vivo no tiene efecto, `docker compose
restart opa`. Más soluciones en `talk/fallback.md`.

**Antes de seguir:** asegúrate de haber corrido `docker compose start opa` y el
`git checkout`. Quédate en `demo/`: la demo 8 empieza con `cd ..`.

**Siguiente:** "Última parte: tratar las reglas de acceso como código."

## Política como código y auditoría (0:52)

### 41 · Política como código y auditoría

**Pantalla:** sección: revisable, probada, auditable.

**Di:** "Revisable, probada, auditable."

### 42 · Reglas de acceso probadas como código

**Pantalla:** tests, incluidos ataques; CI los corre en cada cambio.

**Haz: demo 8.**

```bash
cd .. && scripts/test.sh
```

**Esperado:** las revisiones de formato y estrictas, después `PASS: 96/96` para
los tests de políticas y `OK` para los tests de la app.

**Di:** "Cada regla que vieron tiene tests, incluidos los ataques: tokens
expirados, alterados, de emisores no confiables. GitHub los corre en cada cambio,
así que las reglas de acceso pasan por code review como cualquier otro código."

**Si falla:** `talk/recorded/10-tests.txt`.

### 43 · Cada decisión queda registrada

**Pantalla:** logs de decisión al SIEM; enmascarar secretos.

**Di:** "Cada decisión queda registrada con su input, su resultado, la versión de
la política y un ID de decisión. Mándenlos al SIEM y podrán responder a quién se
le permitió qué, y por qué. Una advertencia de la demo: ese log tenía el token
completo. En producción, enmascaren tokens y secretos con `system.log.mask` antes
de registrarlos. El mensaje para IAM: las reglas de acceso se vuelven artefactos
auditables."

### 44 · ¿Quién es dueño de cada pieza?

**Pantalla:** dueño de la política, equipo de app / gateway, dueños de los datos, operaciones.

**Di:** "OPA no reemplaza al IdP ni al IGA; consume lo que ellos producen. Entonces,
¿quién es dueño de cada pieza? Hagámoslo con un caso real. Elijan una decisión de
acceso de nuestro entorno: una app detrás de Okta, un rol gestionado en
OpenText."

Deja que la sala elija. Anota: quién es dueño de la política, dónde se aplica,
qué fuente de datos es la confiable, y qué pasa si OPA se cae. Dos minutos, no
más.

### 45 · El mismo motor, en otros lugares

**Se puede saltar.** **Pantalla:** Gatekeeper, Envoy, Conftest.

**Di:** "El mismo motor funciona en otros lugares. Gatekeeper revisa los recursos
de Kubernetes antes de que el clúster los acepte. Envoy le pregunta a OPA en cada
solicitud dentro de un service mesh. Conftest prueba planes de Terraform y
archivos de configuración en CI. El mismo Rego, el mismo motor; solo cambia el
input."

### 46 · Herramientas para escribir y publicar políticas

**Se puede saltar.** **Pantalla:** Playground, Regal, Conftest, OPA Control Plane.

**Di:** "Si quieren probarlo: el Rego Playground corre políticas en el navegador.
Regal es el linter, y encuentra errores en su editor. Conftest ya lo vimos. OPA
Control Plane construye y publica bundles de políticas; es joven, todavía en
versión 0.x."

**Siguiente:** "Eso es todo. ¿Preguntas?"

## Preguntas (0:56)

### 47 · Preguntas

**Pantalla:** "¿Preguntas?"

Preguntas para arrancar si la sala está callada:

- **¿OPA reemplaza a Okta o a OpenText?** No. Ellos autentican y gestionan
  identidades; OPA decide. OPA consume sus tokens y sus datos.
- **¿De dónde vienen los datos?** De los claims del token, más datos que se
  envían o se traen a OPA con bundles, por ejemplo datos de la organización
  exportados del IGA.
- **¿Rendimiento?** Las decisiones están en memoria y suelen tardar menos de un
  milisegundo, junto a la app.
- **¿Quién escribe las políticas?** Seguridad e IAM definen las reglas, los
  equipos de app integran, y todo se revisa en pull requests.
- **¿Y los agentes de IA con LLMs reales?** La misma política. El LLM solo elige
  qué herramienta pedir; el gateway y OPA deciden si puede.
- **¿OPA, Cerbos u OpenFGA?** El mismo problema, modelos distintos. Cerbos es
  política como código como OPA, enfocado en aplicaciones. OpenFGA guarda
  relaciones, al estilo Zanzibar. Los veremos en próximas sesiones.

### 48 · Recursos

**Pantalla:** documentación, Playground, Regal, este repo.

**Di:** "Todo está en el repo: los labs, las demos, esta presentación y su guion.
Empiecen por `STUDY-PLAN.md`. Muchas gracias."

---

## Labs: detalles para seguirlos

La presentación usa directamente los labs 02, 03, 04, 05 y 07. Esta sección
cubre todos los labs, para que puedas ensayar, responder preguntas o correr una
demo extra. Cada carpeta de lab tiene su propio README con más detalle (en
inglés). Corre todo desde la raíz del repo.

Todos los labs usan los archivos compartidos de `labs/lib`:

- `org.rego`: la empresa ficticia (`ardent`): los usuarios alice, bob, carol,
  dave, erin y frank; sus roles; y qué permisos da cada rol.
- `tokens.rego`: crea y verifica JWTs con una clave pública, solo de prueba.
- `fixtures.rego`: claims simulados estilo Okta y estilo NetIQ para cada usuario.
- `identity.rego`: convierte cualquiera de las dos formas de token en una sola
  identidad normalizada.

Quién es quién, para que puedas explicar cualquier "¿por qué?" en el momento:

| Usuario | Departamento | Roles | Notas |
|---|---|---|---|
| alice | engineering | engineer | Jefa de bob en el ejemplo de salarios |
| bob | finance | finance-analyst, payments-approver | Puede aprobar pagos |
| carol | finance | finance-analyst, payments-creator | Crea pagos, no puede aprobarlos |
| dave | engineering | engineer | Contratista, clearance 1 |
| erin | security | iam-admin | |
| frank | finance | payments-creator, payments-approver | Combinación tóxica: puede crear y aprobar |

### Lab 00: instalación y tu primera política

**Enseña:** instalar OPA, evaluar una política, correr un test.

```bash
echo '{"name": "you"}' | opa eval -d labs/00-setup/hello.rego -I 'data.lab00.hello.greeting'
opa test -v labs/00-setup
```

**Pruébalo:** cambia el saludo a `sprintf("welcome, %s", ...)` y vuelve a correr el test.

### Lab 01: lo básico de Rego (demo 1, opcional)

**Enseña:** reglas, conjuntos, funciones, defaults e input. Todo lo demás usa
solo estas ideas.

```bash
opa eval -f pretty -d labs/lib -d labs/01-rego-basics/policy.rego 'data.lab01.basics'
opa eval -f raw -d labs/lib -d labs/01-rego-basics/policy.rego -i labs/01-rego-basics/input.json 'data.lab01.basics.greeting'
```

**Esperado:** el valor de cada regla del package (`engineers`, `role_count`, ...).
**Di:** "Las reglas son solo valores con nombre, calculados a partir de los datos."
**Pruébalo:** pon `{"user": "nobody"}` en `input.json`: `greeting` queda undefined.

### Lab 02: RBAC (quiz 1)

**Enseña:** usuario → roles → permisos; se permite cuando la acción es uno de los
permisos del usuario.

```bash
opa eval -f raw -d labs/lib -d labs/02-rbac/policy.rego -i labs/02-rbac/input.json 'data.lab02.rbac.allow'
opa eval -f pretty -d labs/lib '{u: data.org.user_permissions(u) | some u, _ in data.org.users}'
```

**Esperado:** `true`, y después el conjunto de permisos de cada usuario.
**Idea clave:** RBAC no tiene contexto. frank tiene `payments-approver`, así que
RBAC lo dejaría aprobar su propio pago. El lab 06 lo resuelve.

### Lab 03: ABAC (quiz 2)

**Enseña:** decidir a partir de atributos del sujeto, del recurso y del contexto
(hora, dispositivo).

```bash
opa eval -f raw -d labs/lib -d labs/03-abac/policy.rego -i labs/03-abac/input.json 'data.lab03.abac.allow'
opa eval --explain=full -f pretty -d labs/lib -d labs/03-abac/policy.rego \
  -i labs/03-abac/input.json 'data.lab03.abac.allow' | grep Fail
```

**Esperado:** `false` (dave es contratista y el input dice hora 20); después, las
líneas que fallaron, que responden "¿por qué se negó?".
**Pruébalo:** pon `"hour": 10` en `input.json`: ahora se permite.

### Lab 04: decisiones a partir de claims del JWT (demo 2)

**Enseña:** verificar un token (firma, expiración, audiencia, emisor) y después
decidir a partir de sus grupos.

```bash
opa test -v labs/lib labs/04-jwt-claims
```

**Esperado:** pasan todos los tests, incluidos los ataques: token expirado,
alterado, de un emisor incorrecto, o basura. Los comandos de la demo están en la
diapositiva 34.

### Lab 05: una política, cualquier proveedor de identidad (demo 3)

**Enseña:** una capa delgada de normalización entre el token y las reglas.

```bash
opa eval -f pretty -d labs/lib '[data.identity.normalize(data.fixtures.okta_claims("bob")), data.identity.normalize(data.fixtures.netiq_claims("bob"))]'
opa test -v labs/lib labs/05-vendor-neutral
```

**Esperado:** el mismo `username`, `department` y `roles` desde los dos tokens;
solo cambia `source` (`okta` o `netiq`). Los tests prueban que cada usuario recibe
la misma decisión con las dos formas de token. Los comandos de la demo están en
la diapositiva 35.

### Lab 06: separación de funciones (demo 4, opcional)

**Enseña:** separación de funciones en tiempo de ejecución (nadie aprueba lo
suyo) y un reporte de revisión de accesos con combinaciones tóxicas de roles,
desde las mismas reglas. Buena demo extra después de la diapositiva 35.

```bash
opa eval -f pretty -d labs/lib -d labs/06-separation-of-duties/policy.rego \
  'data.lab06.sod.decision with input as {"token": data.tokens.mint(data.fixtures.okta_claims("frank")), "request": {"id": "PAY-1001", "created_by": "frank", "amount": 5000}}'
opa eval -f pretty -d labs/lib -d labs/06-separation-of-duties/policy.rego 'data.lab06.sod.toxic_assignments'
```

**Esperado:** `allow: false` con la razón `cannot approve your own request`;
después frank aparece como asignación tóxica.
**Di:** "frank tiene el rol de aprobador, así que una revisión solo por roles lo
dejaría pasar. El contexto lo detiene. Y la misma base de reglas produce el
reporte de revisión de accesos."

### Lab 07: herramientas de agentes de IA (demo 5 y la edición en vivo de la demo 7)

**Enseña:** derechos efectivos = agente ∩ usuario; aprobación de otra persona para
las herramientas de alto riesgo.

```bash
opa test -v labs/lib labs/07-ai-agent-tools
```

**Dónde está cada cosa:** los permisos de los agentes en las líneas 23–24 de
`policy.rego`; las herramientas de alto riesgo en la línea 36
(`payments.create_transfer`, `iam.reset_mfa`). Los comandos de la demo están en
la diapositiva 38.

### Lab 08: filtrado para RAG (demo 6, opcional)

**Enseña:** filtrar los documentos recuperados según el usuario, y convertir la
política en un filtro de búsqueda con evaluación parcial. Buena demo extra en la
diapositiva 39.

```bash
opa eval -f pretty -d labs/lib -d labs/08-rag-filtering/policy.rego \
  'data.lab08.rag.allowed_ids with input as {"token": data.tokens.mint(data.fixtures.okta_claims("carol")), "documents": [{"id": "d1", "department": "engineering", "classification": "public"}, {"id": "d3", "department": "finance", "classification": "confidential"}, {"id": "d4", "department": "security", "classification": "restricted", "acl_groups": ["iam-admin"]}]}'
opa eval --partial --unknowns input.document -d labs/lib -d labs/08-rag-filtering/policy.rego -f source \
  'data.lab08.rag.allowed(input.document, data.identity.normalize(data.fixtures.okta_claims("carol")))'
```

**Esperado:** `["d1", "d3"]`; después una lista de condiciones unidas con OR sobre
`input.document.*`.
**Di:** "La búsqueda devolvió tres documentos; carol puede ver dos. El segundo
comando convierte la política en un filtro, que es como lo mandarías a la base de
datos vectorial."

### El stack de la demo (demo 7)

Dos contenedores: la app (`demo/app/app.py`, puerto 8080) aplica, y OPA (puerto
8181) decide. OPA carga `labs/lib`, `demo/policies` y el lab 07 con recarga en
vivo. Los tokens ya están creados en `demo/tokens/`.

```bash
cd demo
docker compose up -d --build     # levantar
./smoke.sh                       # 8 solicitudes, cada una con su código esperado
docker compose down              # bajar, después de la charla
```

Pregúntale directamente a OPA, la misma llamada que hace la app:

```bash
curl -s localhost:8181/v1/data/demo/api/decision \
  -d "{\"input\": {\"method\": \"GET\", \"path\": \"/invoices/42\", \"token\": \"$(cat tokens/okta-alice.jwt)\"}}"
```

---

## Si algo falla

Regla de oro: **no depures en el escenario.** Di "esto es lo que muestra" y abre
la grabación en `talk/recorded/`.

| Síntoma | Qué hacer |
|---|---|
| `opa: command not found` | `docker run --rm -v "$PWD":/w -w /w openpolicyagent/opa:1.23.0 eval ...` con los mismos argumentos. |
| Docker o Compose fallan | Muestra `talk/recorded/09-compose-*.txt` y explica con la diapositiva 40. |
| El smoke test muestra un FAIL | `cd demo && docker compose down && docker compose up -d --build` y vuelve a correrlo. Si sigue fallando: grabaciones. |
| La edición en vivo no tiene efecto | `docker compose restart opa`, y después revierte con `git checkout labs/07-ai-agent-tools/policy.rego`. |
| Se rompen las comillas en un comando | Cópialo de `talk/demo-script.md`. |
| El puerto 8080 u 8181 está ocupado | Detén el otro proceso, o cambia el puerto de la izquierda en `demo/docker-compose.yml`. |

Más detalle en `talk/fallback.md` (en inglés).

## Después de la charla

```bash
git status                          # labs/ debe estar limpio (demo 7 revertida)
(cd demo && docker compose down)
```

Comparte el link del repo y recomienda empezar por `STUDY-PLAN.md` y los labs.
