# -*- coding: utf-8 -*-
"""
Mi mapa de estudio — cuestionario de perfil de estudio de CogniMorph (sin dependencias de Streamlit).

POR QUÉ NO ES UN TEST DE "ESTILOS DE APRENDIZAJE"
-------------------------------------------------
La hipótesis de que enseñar según el "estilo" del estudiante (visual, auditivo, kinestésico, lecto-escritor)
mejora el aprendizaje NO tiene respaldo experimental (Pashler et al., 2008; Rogowsky et al., 2015; Newton, 2015;
en estudiantes de anatomía: Husmann & O'Loughlin, 2019). Lo que sí tiene respaldo es:
  1. Que ciertas ESTRATEGIAS de estudio rinden más (práctica de recuperación, estudio espaciado, elaboración;
     Dunlosky et al., 2013) y que muchos estudiantes usan sobre todo las de menor rendimiento (releer, subrayar).
  2. Que la AUTORREGULACIÓN (planificar, monitorear la comprensión, autoeficacia, manejo de la ansiedad ante
     pruebas, concentración) se asocia con el rendimiento (modelo MSLQ de Pintrich et al., 1993; LASSI de
     Weinstein; MAI de Schraw y Dennison, 1994).
Por eso este instrumento mide tres bloques y usa las PREFERENCIAS de formato solo como puerta de entrada
(motivación y enganche), nunca como diagnóstico de "cómo aprende" el estudiante.

LIMITACIONES (decirlas siempre)
-------------------------------
Es un instrumento de elaboración propia, INSPIRADO en MSLQ/LASSI/MAI; todavía no está validado psicométricamente
(faltan confiabilidad por dimensión, análisis factorial y test-retest en estudiantes UDLA). Con 2-3 ítems por
dimensión es un tamizaje orientativo para personalizar sugerencias, no una medición precisa. Los puntos de corte
(4 y 3) son descriptivos, no normas. Es autorreporte: puede estar sesgado por deseabilidad social.
"""
import random

# ---------------------------------------------------------------------------------------------
# Dimensiones
# ---------------------------------------------------------------------------------------------
# clave: (nombre corto para el estudiante, icono, bloque)
DIMENSIONES = {
    # Bloque A: preferencias de formato (NO son "estilos")
    "txt": ("Leer y escribir", "📖", "A"),
    "vis": ("Esquemas e imágenes", "🗺️", "A"),
    "aud": ("Escuchar y conversar", "🎧", "A"),
    "pra": ("Práctica y casos", "🧪", "A"),
    # Bloque B: estrategias de estudio (Dunlosky et al., 2013)
    "rp": ("Recordar sin mirar", "🧠", "B"),
    "sp": ("Estudiar repartido en el tiempo", "📆", "B"),
    "el": ("Explicar y conectar ideas", "🔗", "B"),
    "org": ("Organizar la información", "🧩", "B"),
    "pas": ("Releer y subrayar", "🖍️", "B"),
    # Bloque C: autorregulación y motivación (MSLQ / MAI)
    "pla": ("Planificación y preparación previa", "🗓️", "C"),
    "mon": ("Revisar si de verdad entiendes", "🔍", "C"),
    "aef": ("Confianza en tu capacidad", "💪", "C"),
    "ans": ("Nervios ante las pruebas", "🌊", "C"),
    "con": ("Concentración", "🎯", "C"),
}

# ---------------------------------------------------------------------------------------------
# Bloques (instrucciones y escalas)
# ---------------------------------------------------------------------------------------------
BLOQUES = {
    "A": {
        "titulo": "Cómo te gusta estudiar",
        "emoji": "🎨",
        "instruccion": "Para entender y recordar un tema, ¿cuánto te sirve…?",
        "escala": {1: "Nada", 2: "Poco", 3: "Algo", 4: "Bastante", 5: "Muchísimo"},
    },
    "B": {
        "titulo": "Cómo estudias en la práctica",
        "emoji": "⚙️",
        "instruccion": "Cuando estudias, ¿con qué frecuencia haces esto?",
        "escala": {1: "Nunca", 2: "Rara vez", 3: "A veces", 4: "Casi siempre", 5: "Siempre"},
    },
    "C": {
        "titulo": "Cómo te organizas y te sientes",
        "emoji": "🧭",
        "instruccion": "¿Qué tan de acuerdo estás con cada afirmación?",
        "escala": {1: "Nada de acuerdo", 2: "Poco", 3: "Medio", 4: "De acuerdo", 5: "Muy de acuerdo"},
    },
}

# ---------------------------------------------------------------------------------------------
# Ítems (id, bloque, dimensión, texto, invertido)
# Los ítems invertidos ayudan a detectar respuestas "todo 5" (aquiescencia). Se presentan mezclados.
# ---------------------------------------------------------------------------------------------
ITEMS = [
    # --- A. Preferencias de formato (2 ítems por formato) ---
    ("A1", "A", "txt", "Leer un resumen o unos apuntes bien organizados", False),
    ("A2", "A", "txt", "Escribir con mis propias palabras lo que voy aprendiendo", False),
    ("A3", "A", "vis", "Ver esquemas, mapas conceptuales, tablas o imágenes del tema", False),
    ("A4", "A", "vis", "Dibujar o rotular estructuras yo mismo/a", False),
    ("A5", "A", "aud", "Escuchar explicaciones (clases, podcasts, canciones o videos con voz)", False),
    ("A6", "A", "aud", "Explicar el tema en voz alta o conversarlo con alguien", False),
    ("A7", "A", "pra", "Resolver preguntas, ejercicios o casos clínicos", False),
    ("A8", "A", "pra", "Relacionarlo con situaciones reales o con mi propio cuerpo (palpar, mover, simular)", False),
    # --- B. Estrategias de estudio ---
    ("B1", "B", "rp", "Cierro los apuntes e intento recordar o explicar lo que acabo de estudiar, sin mirar.", False),
    ("B2", "B", "rp", "Me hago (o busco) preguntas de práctica para comprobar si realmente me sé el tema.", False),
    ("B3", "B", "sp", "Reparto el estudio de un tema en varios días en vez de hacerlo todo de una vez.", False),
    ("B4", "B", "sp", "Dejo la mayor parte del estudio para los días justo antes de una prueba.", True),
    ("B5", "B", "el", "Me pregunto por qué ocurre algo o cómo funciona, y lo explico con mis palabras.", False),
    ("B6", "B", "el", "Relaciono lo nuevo con lo que ya sé de otros temas o de otras asignaturas.", False),
    ("B7", "B", "org", "Armo mis propios esquemas, tablas o mapas conceptuales para organizar la información.", False),
    ("B8", "B", "org", "Agrupo y comparo conceptos parecidos (estructuras, procesos) para distinguirlos.", False),
    ("B9", "B", "pas", "Releo varias veces mis apuntes o las láminas de la clase.", False),
    ("B10", "B", "pas", "Subrayo o resalto el texto como método principal para estudiar.", False),
    # --- C. Autorregulación y motivación ---
    ("C1", "C", "pla", "Planifico qué voy a estudiar cada semana y en qué momento.", False),
    ("C2", "C", "pla", "Suelo improvisar sobre la marcha lo que estudio, sin un plan.", True),
    ("C3", "C", "pla", "Antes de una clase reviso el material previo (videos, podcasts, lecturas).", False),
    ("C4", "C", "mon", "Mientras estudio me pregunto si de verdad estoy entendiendo.", False),
    ("C5", "C", "mon", "Después de una evaluación reviso en qué me equivoqué para cambiar mi forma de estudiar.", False),
    ("C6", "C", "aef", "Confío en que puedo aprender hasta los temas más difíciles de este curso.", False),
    ("C7", "C", "aef", "Cuando me va mal, pienso que con otra estrategia o más práctica puedo mejorar.", False),
    ("C8", "C", "ans", "Antes de una prueba me pongo tan nervioso/a que me cuesta recordar lo que sé.", False),
    ("C9", "C", "ans", "Pensar en las evaluaciones me quita las ganas de estudiar.", False),
    ("C10", "C", "con", "Me distraigo con facilidad (celular, redes, entorno) cuando estudio.", True),
    ("C11", "C", "con", "Cuando me distraigo, logro volver a concentrarme rápido.", False),
]
ITEMS_POR_ID = {i[0]: {"id": i[0], "bloque": i[1], "dim": i[2], "texto": i[3], "inv": i[4]} for i in ITEMS}
N_ITEMS = len(ITEMS)
MINUTOS_ESTIMADOS = 4

FORMATOS = ("txt", "vis", "aud", "pra")
ESTRATEGIAS = ("rp", "sp", "el", "org", "pas")
REGULACION = ("pla", "mon", "aef", "ans", "con")
# dimensiones sobre las que se puede proponer una "misión" (orden = prioridad por utilidad según la evidencia)
PRIORIDAD_MISION = ("rp", "sp", "el", "org", "pla", "mon", "con", "aef")


def items_del_bloque(bloque, semilla=""):
    """Ítems de un bloque en orden mezclado pero estable para un mismo estudiante (evita que se noten las parejas)."""
    lista = [ITEMS_POR_ID[i[0]] for i in ITEMS if i[1] == bloque]
    rnd = random.Random(f"{semilla}|{bloque}")
    rnd.shuffle(lista)
    return lista


# ---------------------------------------------------------------------------------------------
# Puntaje
# ---------------------------------------------------------------------------------------------
def puntuar(respuestas):
    """
    respuestas: {id_item: 1..5}. Devuelve un dict con:
      dims   -> {dim: media 1-5 (ítems invertidos ya corregidos)}
      formatos_top -> hasta 2 formatos con preferencia relativa clara (centrada en la media personal)
      versatil -> True si no hay una preferencia de formato marcada
      uniforme -> True si casi todas las respuestas son iguales (posible respuesta automática)
    """
    por_dim = {}
    for iid, valor in respuestas.items():
        it = ITEMS_POR_ID.get(iid)
        if not it:
            continue
        v = int(valor)
        if it["inv"]:
            v = 6 - v
        por_dim.setdefault(it["dim"], []).append(v)
    dims = {d: round(sum(v) / len(v), 2) for d, v in por_dim.items() if v}

    # Formatos: se compara cada formato con la media propia (controla a quien responde "5" a todo)
    medias_fmt = {d: dims[d] for d in FORMATOS if d in dims}
    formatos_top, versatil = [], True
    if len(medias_fmt) == len(FORMATOS):
        media_personal = sum(medias_fmt.values()) / len(medias_fmt)
        rango = max(medias_fmt.values()) - min(medias_fmt.values())
        relativos = sorted(((d, m - media_personal) for d, m in medias_fmt.items()), key=lambda x: -x[1])
        if rango >= 0.75:
            formatos_top = [d for d, rel in relativos if rel >= 0.25][:2]
            versatil = not formatos_top
    brutas = [int(v) for v in respuestas.values()]
    uniforme = bool(brutas) and (max(brutas.count(k) for k in set(brutas)) / len(brutas) >= 0.85)
    return {"dims": dims, "formatos_top": formatos_top, "versatil": versatil, "uniforme": uniforme}


def nivel(dim, media):
    """Etiqueta descriptiva (no es una norma): fortaleza / va bien / para potenciar."""
    if dim == "ans":
        return ("alta", "Alta") if media >= 4 else (("media", "Moderada") if media >= 3 else ("baja", "Baja"))
    if dim == "pas":
        return ("alta", "Muy usada") if media >= 4 else (("media", "A veces") if media >= 3 else ("baja", "Poco usada"))
    if dim in FORMATOS:
        return ("media", f"{media:.1f} de 5")
    return ("alta", "Fortaleza") if media >= 4 else (("media", "Vas bien") if media >= 3 else ("baja", "Para potenciar"))


def superpoder(dims):
    """Dimensión más fuerte (solo modificables) si llega a 3.5; si no, None."""
    cand = [(dims[d], -i, d) for i, d in enumerate(PRIORIDAD_MISION) if d in dims]
    if not cand:
        return None
    media, _, d = max(cand)
    return d if media >= 3.5 else None


def mision(dims):
    """Dimensión con más margen de mejora entre las modificables (media < 4). Empates: prioridad por evidencia."""
    cand = [(dims[d], i, d) for i, d in enumerate(PRIORIDAD_MISION) if d in dims and dims[d] < 4]
    if not cand:
        return None
    return min(cand)[2]


# ---------------------------------------------------------------------------------------------
# Textos para el estudiante
# ---------------------------------------------------------------------------------------------
DESCRIPCION_DIM = {
    "rp": "Practicar sacando la información de tu memoria (sin mirar) fortalece el recuerdo más que releer.",
    "sp": "Repartir el estudio en varios días ayuda a que lo aprendido dure hasta la evaluación y más allá.",
    "el": "Preguntarte por qué y conectar ideas con lo que ya sabes da comprensión más profunda.",
    "org": "Armar tus propios esquemas y comparaciones te obliga a entender cómo se relacionan las ideas.",
    "pas": "Releer y subrayar son cómodas, pero rinden menos si son tu único método.",
    "pla": "Saber qué vas a estudiar y llegar preparado/a a clase te da ventaja.",
    "mon": "Notar cuándo crees que entiendes, pero no podrías explicarlo, evita sorpresas en la prueba.",
    "aef": "Creer que puedes mejorar con esfuerzo y buenas estrategias se asocia con persistir más.",
    "ans": "Algo de nervio es normal; si es muy alto, practicar en situaciones de bajo riesgo ayuda.",
    "con": "Cuidar la concentración (pausas, celular lejos) rinde más que estudiar muchas horas distraído/a.",
}

MICROHABITO = {
    "rp": "Al terminar de estudiar una clase, cierra todo y di o escribe 5 cosas que recuerdes. Después revisa qué faltó.",
    "sp": "Divide un tema en 3 sesiones de 20 minutos en días distintos (por ejemplo lunes, miércoles y sábado).",
    "el": "Elige 3 conceptos y respóndete «¿por qué?» y «¿con qué se relaciona?» sin mirar tus apuntes.",
    "org": "Arma una tabla comparativa propia de 2 estructuras o procesos parecidos y contrástala con la de CogniMorph.",
    "pla": "Agenda 3 sesiones de estudio esta semana y anota qué material verás antes de la próxima clase.",
    "mon": "Antes de dar un tema por estudiado, hazte una pregunta y contéstala sin mirar; si dudas, vuelve a ese punto.",
    "con": "Prueba bloques de 25 minutos con el celular fuera de tu alcance y 5 minutos de descanso.",
    "aef": "Elige una clase, haz una prueba corta solo para medir tu avance y anota qué ya dominas.",
}

NOTA_FORMATOS = (
    "Tus preferencias sirven para engancharte, pero la investigación muestra que aprender según un «estilo» "
    "no mejora los resultados: lo que más ayuda es combinar formatos y practicar recordando."
)
NOTA_LIMITES = (
    "Este mapa es un autorreporte orientativo, no una nota ni un diagnóstico, y puede cambiar. "
    "Repítelo en unas semanas para ver cómo evolucionas."
)
MENSAJE_NERVIOS = (
    "Sentir nervios ante las pruebas es muy común. Practicar con pruebas formativas (sin nota) en CogniMorph "
    "ayuda a ganar confianza poco a poco. Si sientes que te sobrepasan, conversa con tu docente o con los "
    "servicios de apoyo al estudiante de tu sede."
)

FORMATO_PROMPT = {
    "txt": "Quiero un resumen tipo mini-informe de la clase más reciente.",
    "vis": "Quiero un mapa conceptual de la clase más reciente y, si hay, un video de apoyo.",
    "aud": "Quiero escuchar el podcast o la canción de apoyo de la clase más reciente.",
    "pra": "Quiero trabajar un caso clínico de la clase más reciente.",
}
FORMATO_TITULO = {
    "txt": "Un resumen para leer con calma",
    "vis": "Un mapa conceptual y un video",
    "aud": "Podcast o canción para escuchar",
    "pra": "Un caso clínico para aplicar",
}


def recomendaciones(res, materiales=None):
    """
    Recursos de CogniMorph recomendados según el mapa. Cada uno: {icono, grupo, titulo, texto, accion, dato}
    accion: 'prompt' (se envía al tutor), 'prueba' (abre el selector de prueba) o 'repasar'.
    Solo se mencionan materiales que existen (conteo real de 'materiales').
    """
    dims = res["dims"]
    tipos = {}
    for m in (materiales or []):
        if m.get("existe") and m.get("tipo"):
            tipos[m["tipo"]] = tipos.get(m["tipo"], 0) + 1
    hay_audio = tipos.get("podcast", 0) + tipos.get("cancion", 0) > 0
    hay_video = tipos.get("video", 0) > 0
    recs = []

    # 1) Formatos favoritos: puerta de entrada
    for f in res["formatos_top"]:
        texto = {
            "txt": "Pídeme un resumen tipo mini-informe: lo armo con el contenido de tus clases.",
            "vis": "Te armo un mapa conceptual o una tabla comparativa"
                   + (" y te muestro un video de apoyo." if hay_video else "."),
            "aud": ("Tienes podcasts y canciones de apoyo por clase: pídelos y escucha mientras conversamos."
                    if hay_audio else "Conversa con CogniMorph en voz alta: explícale el tema y corrígete con él."),
            "pra": "Trabajemos un caso clínico aplicado a la clase que estás viendo, paso a paso.",
        }[f]
        recs.append({"icono": DIMENSIONES[f][1], "grupo": "Para engancharte", "titulo": FORMATO_TITULO[f],
                     "texto": texto, "accion": "prompt", "dato": FORMATO_PROMPT[f]})

    # 2) Estrategias y regulación: lo que más rinde (lo más bajo primero)
    plan = {
        "rp": ("📝", "Ponte a prueba después de estudiar",
               "Haz una prueba de una clase (10 preguntas + 10 términos pareados) antes de volver a leer.",
               "prueba", None),
        "sp": ("📆", "Repasa una clase de hace unas semanas",
               "Un repaso corto de una clase anterior ayuda a que no se olvide.",
               "prompt", "Quiero repasar una clase que vimos hace unas semanas. ¿Cuál me recomiendas y cómo lo hacemos en 15 minutos?"),
        "el": ("🔗", "Explícaselo a CogniMorph",
               "Cuéntame un tema con tus palabras y te corrijo; también te hago preguntas de «por qué».",
               "prompt", "Quiero practicar explicando con mis palabras. Elige un tema de la clase más reciente, hazme una pregunta de «por qué» y corrígeme."),
        "org": ("🧩", "Arma tu propio mapa y compáralo",
                "Te guío para armar tu mapa conceptual paso a paso y luego lo contrastamos.",
                "prompt", "Quiero armar mi propio mapa conceptual de un tema de la clase más reciente. Guíame paso a paso y luego compáralo con el tuyo."),
        "pla": ("🗓️", "Llega preparado/a a la próxima clase",
                "Te digo qué clase viene y qué material de apoyo conviene ver antes. Mira también tus Rutas de evaluaciones.",
                "prompt", "¿Qué clase viene ahora y qué material de apoyo me recomiendas ver antes de que se dicte?"),
        "mon": ("🔍", "Usa las pruebas como termómetro",
                "Al enviar una prueba ves tu puntaje y la retroalimentación: sirve para decidir qué repasar.",
                "prueba", None),
        "con": ("🎯", "Sesiones cortas y constantes",
                "Estudiar en 3 días distintos con CogniMorph te da la insignia Constancia.",
                "repasar", None),
        "aef": ("💪", "Parte con algo pequeño",
                "Elige una sola clase y haz una prueba corta para ver cuánto ya dominas.",
                "prueba", None),
    }
    candidatos = sorted(
        [d for d in PRIORIDAD_MISION if d in dims and dims[d] < 4],
        key=lambda d: (dims[d], PRIORIDAD_MISION.index(d)),
    )
    # si relee mucho y practica poco recordar: cambio de hábito explícito
    if dims.get("pas", 0) >= 4 and dims.get("rp", 5) < 4 and "rp" in candidatos:
        candidatos.remove("rp")
        candidatos.insert(0, "rp")
    for d in candidatos[:3]:
        ic, tit, txt, acc, dato = plan[d]
        if d == "rp" and dims.get("pas", 0) >= 4:
            txt = "Cambia una relectura por una prueba: haz una prueba de una clase (10 + 10) antes de volver a leer."
        recs.append({"icono": ic, "grupo": "Para aprender más profundo", "titulo": tit, "texto": txt,
                     "accion": acc, "dato": dato, "dim": d})
    if not candidatos:
        recs.append({"icono": "🏆", "grupo": "Para aprender más profundo", "titulo": "Sube el nivel: prueba de unidad",
                     "texto": "Tus estrategias van muy bien. Desafíate con una prueba de unidad completa (24 + 10).",
                     "accion": "prueba", "dato": None})
    return recs


# ---------------------------------------------------------------------------------------------
# Resumen para el tutor (va a las instrucciones del modelo; el estudiante no lo ve como tal)
# ---------------------------------------------------------------------------------------------
def resumen_para_tutor(perfil):
    """
    perfil: dict guardado ({'dims': {...}, 'formatos_top': [...], 'versatil': bool}). Devuelve el texto del bloque
    PERFIL DE ESTUDIO para el system prompt, o '' si no hay perfil.
    """
    if not perfil or not perfil.get("dims"):
        return ""
    dims = perfil["dims"]
    nombres = {d: DIMENSIONES[d][0] for d in DIMENSIONES}
    fmt = perfil.get("formatos_top") or []
    lineas = ["PERFIL DE ESTUDIO DEL ESTUDIANTE (autorreporte del propio estudiante; orientativo, NO es un diagnóstico "
              "ni un 'estilo de aprendizaje' fijo):"]
    if fmt and not perfil.get("versatil"):
        lineas.append("- Formatos que más le gustan: " + ", ".join(nombres[f] for f in fmt) + ".")
    else:
        lineas.append("- No marcó una preferencia de formato clara: ofrece variedad.")
    por_potenciar = [d for d in PRIORIDAD_MISION if d in dims and dims[d] < 3]
    fuertes = [d for d in PRIORIDAD_MISION if d in dims and dims[d] >= 4]
    if por_potenciar:
        lineas.append("- Estrategias o hábitos por potenciar: " + ", ".join(nombres[d] for d in por_potenciar) + ".")
    if fuertes:
        lineas.append("- Fortalezas: " + ", ".join(nombres[d] for d in fuertes) + ".")
    if dims.get("pas", 0) >= 4 and dims.get("rp", 5) < 3.5:
        lineas.append("- Estudia sobre todo releyendo/subrayando y casi no se pone a prueba.")
    if dims.get("ans", 0) >= 4:
        lineas.append("- Nervios ante las pruebas: ALTOS (usa un tono sereno y ofrece pruebas formativas sin presión).")
    lineas.append(
        "CÓMO USAR ESTO (reglas): (a) Úsalo solo para elegir QUÉ formato ofrecer primero (de los que calzan con el "
        "contenido) y para sugerir, de vez en cuando y con naturalidad, UNA estrategia concreta de las que tiene por "
        "potenciar (por ejemplo, ponerse a prueba antes de releer, o repasar una clase anterior). No lo hagas en cada "
        "mensaje. (b) No le digas 'eres visual/auditivo/kinestésico', no menciones puntajes ni que existe este perfil; "
        "suena como un compañero que lo conoce. (c) No afirmes que aprender 'según su estilo' mejora el aprendizaje; "
        "combina formatos e incluye siempre algo de práctica activa. (d) Sigue ofreciendo solo materiales de la lista "
        "MATERIALES_DE_APOYO_DISPONIBLES. (e) Si no calza con lo que pregunta, ignora este bloque."
    )
    return "\n".join(lineas)


def resumen_agregado(perfiles):
    """Vista docente agregada (sin nombres): n, formatos más frecuentes y medias por dimensión."""
    perfiles = [p for p in perfiles if p and p.get("dims")]
    if not perfiles:
        return None
    n = len(perfiles)
    medias = {d: round(sum(p["dims"].get(d, 0) for p in perfiles if d in p["dims"]) /
                       max(1, sum(1 for p in perfiles if d in p["dims"])), 2) for d in DIMENSIONES}
    conteo = {f: sum(1 for p in perfiles if f in (p.get("formatos_top") or [])) for f in FORMATOS}
    versatiles = sum(1 for p in perfiles if p.get("versatil"))
    return {"n": n, "medias": medias, "formatos": conteo, "versatiles": versatiles}
