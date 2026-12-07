#!/usr/bin/env python3
"""Import Grammar & Conversation Crashkurs (12 modules), +100 Satzbausteine (Chunks),
and remaining ~55 Top-1000 core words into spanisch_fsrs.db without touching FSRS state.
"""

from __future__ import annotations

import json
import re
import sqlite3
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from fsrs import Card

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "spanisch_fsrs.db"


def norm_es(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def reconstruct_spanish(sentence: str, target: str) -> str:
    return sentence.replace("____", target, 1)


def make_cards(prefix: str, category: str, specs: list[tuple[str, str, str, str, str, str]]) -> list[dict]:
    items = []
    for idx, (cefr, target, sentence, hint, translation, goal) in enumerate(specs, start=1):
        items.append(
            {
                "slug": f"{prefix}_{idx:03d}",
                "category": category,
                "cefr": cefr,
                "target": target,
                "sentence": sentence,
                "hint": hint,
                "translation": translation,
                "prompt_goal": goal,
            }
        )
    return items


# ---------------------------------------------------------------------------
# PART A: Grammar & Everyday Conversation Crashkurs (12 Modules, 170 Cards)
# ---------------------------------------------------------------------------

CK_01_SER_FRAGEN = make_cards(
    "ck_01",
    "Grammatik · Sein & Fragen",
    [
        ("A1", "soy", "Hola, me llamo Lukas y ____ ingeniero de software.", "Identität / Beruf: ser (1. Sg.)", "Hallo, ich heiße Lukas und bin Software-Ingenieur.", "ser für Beruf & Identität"),
        ("A1", "es", "Mi amiga Sofía ____ de Barcelona, pero ahora vive en Madrid.", "Herkunft: ser (3. Sg.)", "Meine Freundin Sofía ist aus Barcelona, aber jetzt wohnt sie in Madrid.", "ser de für Herkunft"),
        ("A1", "está", "El restaurante nuevo ____ justo enfrente de la estación.", "Ortsangabe: estar (3. Sg.)", "Das neue Restaurant liegt genau gegenüber vom Bahnhof.", "estar für geografische Lage"),
        ("A1", "estoy", "Perdona, hoy ____ un poco cansado porque dormí mal.", "momentaner Zustand: estar (1. Sg.)", "Entschuldige, heute bin ich etwas müde, weil ich schlecht geschlafen habe.", "estar für temporären Zustand"),
        ("A2", "es", "Esta película ____ muy aburrida; ¿vemos otra cosa?", "Eigenschaft eines Dings: ser (3. Sg.)", "Dieser Film ist sehr langweilig; schauen wir etwas anderes?", "ser für inhärente Eigenschaft"),
        ("A2", "está", "La sopa ya ____ lista, podemos comer ahora mismo.", "Ergebnis / Zustand: estar (3. Sg.)", "Die Suppe ist schon fertig, wir können sofort essen.", "estar + Adjektiv als Ergebnis"),
        ("A1", "hay", "¿Sabes si ____ una farmacia abierta por aquí cerca?", "Existenz ('es gibt')", "Weißt du, ob es hier in der Nähe eine offene Apotheke gibt?", "hay für unbestimmte Existenz"),
        ("A2", "está", "¿Dónde ____ el baño, por favor? No lo encuentro.", "konkreter Ort einer Sache: estar", "Wo ist bitte die Toilette? Ich finde sie nicht.", "está für bekannten/bestimmten Ort"),
        ("A1", "Qué", "¿____ te gustaría tomar antes de cenar?", "Fragewort ('Was')", "Was möchtest du vor dem Abendessen trinken?", "Fragewort qué"),
        ("A2", "Cuál", "¿____ de estos dos trenes va directo al aeropuerto?", "Auswahl aus Optionen ('Welcher')", "Welcher von diesen beiden Zügen fährt direkt zum Flughafen?", "cuál vor de + Auswahl"),
        ("A1", "Quién", "¿____ viene esta noche a la cena en casa de Ana?", "Fragewort ('Wer')", "Wer kommt heute Abend zum Essen bei Ana?", "Fragewort quién"),
        ("A1", "Cuándo", "¿____ empieza exactamente la reunión con el cliente?", "Fragewort ('Wann')", "Wann beginnt genau das Meeting mit dem Kunden?", "Fragewort cuándo"),
        ("A1", "Cómo", "¿____ se dice esta expresión en español natural?", "Fragewort ('Wie')", "Wie sagt man diesen Ausdruck auf natürlichem Spanisch?", "Fragewort cómo"),
        ("A1", "Por qué", "¿____ no reservamos la mesa para las nueve?", "Fragewort ('Warum')", "Warum reservieren wir den Tisch nicht für neun Uhr?", "por qué (getrennt + Akzent)"),
        ("A1", "Cuántos", "¿____ años llevas viviendo aquí en España?", "Fragewort ('Wie viele')", "Wie viele Jahre wohnst du schon hier in Spanien?", "cuántos/as mit Plural-Nomen"),
    ],
)

CK_02_VERBEN_PRAESENS = make_cards(
    "ck_02",
    "Grammatik · Top-Verben Präsens",
    [
        ("A1", "tengo", "Lo siento, ahora mismo no ____ tiempo para hablar.", "haben (1. Sg., Präsens)", "Es tut mir leid, im Moment habe ich keine Zeit zum Reden.", "unregelmäßiges Präsens: tener"),
        ("A1", "haces", "¿Qué ____ este fin de semana si hace buen tiempo?", "machen/tun (2. Sg., Präsens)", "Was machst du dieses Wochenende, wenn gutes Wetter ist?", "Präsens: hacer"),
        ("A1", "voy", "Cada mañana ____ al gimnasio antes de empezar a trabajar.", "gehen/fahren (1. Sg., Präsens)", "Jeden Morgen gehe ich vor der Arbeit ins Fitnessstudio.", "unregelmäßiges Präsens: ir"),
        ("A1", "vienes", "¿____ con nosotros al cine después de clase?", "kommen (2. Sg., Präsens)", "Kommst du nach dem Unterricht mit uns ins Kino?", "e→ie + -go Verb: venir"),
        ("A1", "puedo", "Hoy no ____ quedarme hasta tarde porque madrugo mañana.", "können (1. Sg., Präsens)", "Heute kann ich nicht lange bleiben, weil ich morgen früh aufstehe.", "o→ue Verb: poder"),
        ("A1", "quiero", "Solo ____ tomar un café rápido y seguir trabajando.", "wollen (1. Sg., Präsens)", "Ich will nur schnell einen Kaffee trinken und weiterarbeiten.", "e→ie Verb: querer"),
        ("A1", "sé", "No ____ dónde dejé las llaves del coche ayer.", "wissen (1. Sg., Präsens)", "Ich weiß nicht, wo ich gestern die Autoschlüssel gelassen habe.", "unregelmäßige 1. Sg.: saber → sé"),
        ("A2", "conozco", "No ____ bien ese barrio, casi nunca paso por allí.", "kennen (1. Sg., Präsens)", "Ich kenne dieses Viertel nicht gut, ich komme dort fast nie vorbei.", "c→zc Verb: conocer (Orte/Personen)"),
        ("A2", "digo", "Siempre te ____ la verdad aunque a veces cueste.", "sagen (1. Sg., Präsens)", "Ich sage dir immer die Wahrheit, auch wenn es manchmal schwerfällt.", "unregelmäßiges Präsens: decir → digo"),
        ("A2", "pongo", "Normalmente ____ el móvil en silencio cuando estudio.", "legen/stellen (1. Sg., Präsens)", "Normalerweise stelle ich das Handy auf lautlos, wenn ich lerne.", "-go Verb: poner → pongo"),
        ("A2", "salgo", "Los viernes ____ del trabajo a las cuatro de la tarde.", "rausgehen / Feierabend machen (1. Sg.)", "Freitags komme ich um vier Uhr nachmittags aus der Arbeit.", "-go Verb: salir → salgo"),
        ("A2", "traigo", "Si quieres, mañana ____ la documentación impresa.", "mitbringen (1. Sg., Präsens)", "Wenn du willst, bringe ich morgen die Unterlagen ausgedruckt mit.", "-igo Verb: traer → traigo"),
        ("A2", "vuelvo", "Voy a comprar pan y ____ en diez minutos.", "zurückkommen (1. Sg., Präsens)", "Ich gehe Brot kaufen und komme in zehn Minuten zurück.", "o→ue Verb: volver"),
        ("A2", "pido", "Cuando como fuera, casi siempre ____ pescado a la plancha.", "bestellen / bitten (1. Sg., Präsens)", "Wenn ich auswärts esse, bestelle ich fast immer gegrillten Fisch.", "e→i Verb: pedir → pido"),
        ("A2", "veo", "Últimamente casi no ____ la televisión entre semana.", "sehen / schauen (1. Sg., Präsens)", "In letzter Zeit schaue ich unter der Woche fast kein Fernsehen.", "unregelmäßige 1. Sg.: ver → veo"),
        ("A2", "doy", "Siempre le ____ una propina al camarero si atiende bien.", "geben (1. Sg., Präsens)", "Ich gebe dem Kellner immer ein Trinkgeld, wenn er gut bedient.", "unregelmäßige 1. Sg.: dar → doy"),
    ],
)

CK_03_PERIPHRASEN = make_cards(
    "ck_03",
    "Grammatik · Periphrasen & Nahe Zukunft",
    [
        ("A1", "voy a llamar", "Espera un segundo, ____ al hotel para confirmar la reserva.", "nahe Zukunft (1. Sg. + anrufen)", "Warte kurz, ich werde gleich im Hotel anrufen, um die Reservierung zu bestätigen.", "ir a + Infinitiv"),
        ("A1", "tengo que enviar", "Antes de comer ____ este correo urgente al equipo.", "müssen (persönlich: 1. Sg. + senden)", "Vor dem Mittagessen muss ich noch diese dringende E-Mail ans Team schicken.", "tener que + Infinitiv"),
        ("A2", "hay que reservar", "En ese restaurante siempre ____ mesa con varios días de antelación.", "man muss (unpersönlich + reservieren)", "In diesem Restaurant muss man immer mehrere Tage im Voraus einen Tisch reservieren.", "hay que + Infinitiv"),
        ("A2", "acabo de llegar", "____ a la oficina y todavía no he abierto el ordenador.", "gerade erst angekommen sein (1. Sg.)", "Ich bin gerade erst im Büro angekommen und habe den Laptop noch nicht aufgeklappt.", "acabar de + Infinitiv"),
        ("A2", "estoy leyendo", "Ahora mismo ____ un libro muy interesante sobre historia.", "Verlaufsform: gerade lesen (1. Sg.)", "Gerade lese ich ein sehr interessantes Buch über Geschichte.", "estar + Gerundium (-iendo)"),
        ("A2", "está durmiendo", "No hagas ruido, que el bebé ____ en la habitación de al lado.", "Verlaufsform: schläft gerade (3. Sg.)", "Mach keinen Lärm, das Baby schläft gerade im Zimmer nebenan.", "unregelmäßiges Gerundium: durmiendo"),
        ("B1", "volvió a cometer", "A pesar del aviso, el sistema ____ el mismo error.", "wieder tun (3. Sg., Indefinido + begehen)", "Trotz der Warnung beging das System wieder denselben Fehler.", "volver a + Infinitiv ('wieder')"),
        ("B1", "dejó de llover", "Por suerte ____ justo antes de que saliéramos de casa.", "aufhören zu regnen (3. Sg., Indefinido)", "Zum Glück hörte es auf zu regnen, kurz bevor wir das Haus verließen.", "dejar de + Infinitiv"),
        ("A2", "empecé a estudiar", "____ español hace un año con clases particulares.", "anfangen zu lernen (1. Sg., Indefinido)", "Ich habe vor einem Jahr angefangen, mit Privatunterricht Spanisch zu lernen.", "empezar a + Infinitiv"),
        ("B1", "llevo tres años", "____ trabajando en proyectos de finanzas cuantitativas.", "seit 3 Jahren etwas tun (1. Sg.)", "Ich arbeite schon seit drei Jahren an Quant-Finance-Projekten.", "llevar + Zeit + Gerundium"),
        ("B1", "sigue funcionando", "Aunque es antiguo, el reloj ____ perfectamente.", "funktioniert immer noch", "Obwohl sie alt ist, funktioniert die Uhr immer noch einwandfrei.", "seguir + Gerundium"),
        ("B1", "suelo levantarme", "Entre semana ____ a las siete para aprovechar la mañana.", "pflegen aufzustehen (Gewohnheit, 1. Sg.)", "Unter der Woche stehe ich gewöhnlich um sieben auf, um den Morgen zu nutzen.", "soler + Infinitiv für Gewohnheit"),
    ],
)

CK_04_GESPRAECHE_ALLTAG = make_cards(
    "ck_04",
    "Gespräche · Alltag & Dialog",
    [
        ("A1", "Me pone", "¿____ un café con leche y una tostada con tomate, por favor?", "höfliche Bestellung an der Bar ('Geben Sie mir...')", "Geben Sie mir bitte einen Milchkaffee und ein Toast mit Tomate?", "Bestellen mit poner"),
        ("A1", "La cuenta", "Perdone, cuando pueda, ¿nos trae ____, por favor?", "die Rechnung im Restaurant", "Entschuldigung, bringen Sie uns bei Gelegenheit bitte die Rechnung?", "Restaurant-Standardfrage"),
        ("A1", "más despacio", "Perdona, mi español es básico; ¿puedes hablar ____?", "langsamer sprechen", "Entschuldige, mein Spanisch ist einfach; kannst du langsamer sprechen?", "Gesprächssteuerung"),
        ("A1", "Qué significa", "¿____ esa palabra que acabas de usar?", "Was bedeutet ...?", "Was bedeutet dieses Wort, das du gerade benutzt hast?", "Rückfrage im Gespräch"),
        ("A2", "Estoy de acuerdo", "____ contigo, creo que es la opción más sensata.", "Ich stimme zu", "Ich stimme dir zu, ich glaube, das ist die vernünftigste Option.", "Zustimmung im Dialog"),
        ("A2", "No estoy seguro", "____ de si podré llegar a tiempo por el tráfico.", "Ich bin mir nicht sicher", "Ich bin mir nicht sicher, ob ich es wegen des Verkehrs pünktlich schaffe.", "Unsicherheit ausdrücken"),
        ("A2", "Te apetece", "¿____ tomar algo después del trabajo cerca del centro?", "Hast du Lust auf ...?", "Hast du Lust, nach der Arbeit in der Nähe des Zentrums etwas zu trinken?", "Einladung im Alltag"),
        ("A2", "Me encantaría", "____ ir contigo, pero esta noche tengo una cena familiar.", "Ich würde sehr gerne (Konditional)", "Ich würde sehr gerne mitkommen, aber heute Abend habe ich ein Familienessen.", "höfliche Absage mit me encantaría"),
        ("A1", "Cómo se llega", "Disculpa, ¿sabes ____ a la estación de metro más cercana?", "Wie kommt man zu ...?", "Entschuldige, weißt du, wie man zur nächsten U-Bahn-Station kommt?", "nach dem Weg fragen"),
        ("A2", "A qué hora", "¿____ cierra el supermercado los domingos?", "Um wie viel Uhr ...?", "Um wie viel Uhr schließt der Supermarkt sonntags?", "Uhrzeit erfragen"),
        ("A2", "Cuánto cuesta", "Perdone, ¿____ enviar este paquete a Alemania?", "Wie viel kostet ...?", "Entschuldigung, wie viel kostet es, dieses Paket nach Deutschland zu schicken?", "Preis erfragen"),
        ("A2", "Lo siento mucho", "____, se me ha pasado por completo responderte ayer.", "Es tut mir sehr leid", "Es tut mir sehr leid, es ist mir gestern völlig entfallen, dir zu antworten.", "sich entschuldigen"),
        ("A2", "No pasa nada", "—Perdona por el retraso. —____, acabo de llegar yo también.", "Macht nichts / Kein Problem", "—Entschuldige die Verspätung. —Macht nichts, ich bin auch gerade erst angekommen.", "Entschuldigung annehmen"),
        ("A2", "Nos vemos", "Bueno, me tengo que ir ya; ¡____ el jueves en clase!", "Wir sehen uns", "So, ich muss jetzt los; wir sehen uns am Donnerstag im Unterricht!", "Verabschiedung"),
    ],
)

CK_05_PRONOMEN_GUSTAR = make_cards(
    "ck_05",
    "Grammatik · Pronomen & Gustar",
    [
        ("A1", "me gusta", "En verano ____ mucho caminar por el parque al atardecer.", "es gefällt mir (Singular/Infinitiv)", "Im Sommer gehe ich abends sehr gerne im Park spazieren.", "gustar + Infinitiv"),
        ("A1", "me gustan", "Sinceramente, no ____ nada las reuniones sin agenda clara.", "sie gefallen mir (Plural)", "Ehrlich gesagt mag ich Meetings ohne klare Agenda überhaupt nicht.", "gustan + Plural-Subjekt"),
        ("A2", "le encanta", "A mi hermana ____ viajar a ciudades pequeñas con mucha historia.", "es begeistert sie (3. Sg.)", "Meine Schwester liebt es, in kleine Städte mit viel Geschichte zu reisen.", "encantar wie gustar"),
        ("A2", "me duele", "Creo que dormí en mala postura y ahora ____ la espalda.", "es tut mir weh (Körperteil Sg.)", "Ich glaube, ich habe schlecht geschlafen und jetzt tut mir der Rücken weh.", "doler + Artikel + Körperteil"),
        ("A2", "te parece", "¿Qué ____ si quedamos media hora antes para preparar todo?", "was hältst du davon / erscheint es dir", "Was hältst du davon, wenn wir uns eine halbe Stunde früher treffen, um alles vorzubereiten?", "parecer wie gustar"),
        ("A2", "nos falta", "Ya tenemos el vuelo y el hotel, solo ____ alquilar el coche.", "es fehlt uns (noch)", "Flug und Hotel haben wir schon, uns fehlt nur noch das Mietauto.", "faltar wie gustar"),
        ("A2", "te importa", "¿____ si abro un poco la ventana para que entre aire fresco?", "stört es dich / macht es dir etwas aus", "Macht es dir etwas aus, wenn ich das Fenster etwas öffne, damit frische Luft reinkommt?", "importar für höfliche Bitte"),
        ("A2", "lo", "Ese informe es importante; ¿____ puedes revisar antes de las cinco?", "ihn/es (direktes Objekt mask. Sg.)", "Dieser Bericht ist wichtig; kannst du ihn vor fünf Uhr durchsehen?", "Akkusativpronomen lo"),
        ("A2", "la", "Tengo tu chaqueta en el coche, mañana ____ llevo a la oficina.", "sie (direktes Objekt fem. Sg.)", "Ich habe deine Jacke im Auto, morgen bringe ich sie ins Büro mit.", "Akkusativpronomen la"),
        ("B1", "se lo", "Si necesitas el archivo, pídeselo a Marta; yo ya ____ envié ayer.", "es ihr/ihm (Dativ + Akkusativ: le lo → ...)", "Wenn du die Datei brauchst, frag Marta danach; ich habe sie ihr gestern schon geschickt.", "le/les wird zu se vor lo/la/los/las"),
        ("A2", "me lo", "¿Tienes un bolígrafo que ya no uses? ¿____ prestas un momento?", "mir ihn (Dativ + Akkusativ)", "Hast du einen Stift, den du nicht mehr brauchst? Leihst du ihn mir kurz?", "Doppelpronomen me + lo"),
        ("A2", "me levanto", "Los sábados no pongo alarma y ____ bastante tarde.", "ich stehe auf (reflexiv)", "Samstags stelle ich keinen Wecker und stehe ziemlich spät auf.", "reflexives Verb levantarse"),
        ("A2", "te quedas", "¿____ en Madrid todo el mes o vuelves antes a Alemania?", "du bleibst (reflexiv)", "Bleibst du den ganzen Monat in Madrid oder kehrst du früher nach Deutschland zurück?", "quedarse = bleiben"),
        ("B1", "me acuerdo", "Sé su cara perfectamente, pero ahora mismo no ____ de su nombre.", "ich erinnere mich (acordarse de)", "Ich kenne sein Gesicht genau, aber im Moment erinnere ich mich nicht an seinen Namen.", "acordarse de vs recordar"),
        ("B1", "mío", "Ese cargador blanco que está en la mesa es ____.", "meiner (betontes Possessivpronomen)", "Dieses weiße Ladegerät, das auf dem Tisch liegt, ist meins.", "nachgestelltes Possessiv: mío"),
    ],
)

CK_06_PERFEKT = make_cards(
    "ck_06",
    "Grammatik · Perfekt",
    [
        ("A2", "he hablado", "Hoy ____ con el profesor sobre cómo mejorar la pronunciación.", "Perfekt (1. Sg. + sprechen)", "Heute habe ich mit dem Lehrer darüber gesprochen, wie man die Aussprache verbessert.", "Pretérito perfecto für 'hoy'"),
        ("A2", "Has visto", "¿____ las noticias de esta mañana? Ha pasado algo curioso.", "Perfekt (2. Sg. + sehen, unregelm.)", "Hast du die Nachrichten von heute Morgen gesehen? Es ist etwas Seltsames passiert.", "unregelmäßiges Partizip: visto"),
        ("A2", "ha hecho", "Esta semana ____ mucho calor en el centro de Madrid.", "Perfekt (3. Sg. + machen/sein, unregelm.)", "Diese Woche war es im Zentrum von Madrid sehr heiß.", "unregelmäßiges Partizip: hecho"),
        ("A2", "hemos comido", "Todavía no ____ porque salimos tarde de la reunión.", "Perfekt (1. Pl. + essen)", "Wir haben noch nicht gegessen, weil wir spät aus dem Meeting kamen.", "Perfekt mit todavía no"),
        ("A2", "han vuelto", "Mis vecinos aún no ____ de sus vacaciones en la costa.", "Perfekt (3. Pl. + zurückkehren, unregelm.)", "Meine Nachbarn sind noch nicht aus ihrem Urlaub an der Küste zurückgekehrt.", "unregelmäßiges Partizip: vuelto"),
        ("A2", "ha dicho", "Nadie me ____ todavía a qué hora empieza el evento.", "Perfekt (3. Sg. + sagen, unregelm.)", "Niemand hat mir bisher gesagt, um wie viel Uhr das Event beginnt.", "unregelmäßiges Partizip: dicho"),
        ("A2", "he escrito", "Ya le ____ un mensaje para avisarle de que llegamos diez minutos tarde.", "Perfekt (1. Sg. + schreiben, unregelm.)", "Ich habe ihm schon eine Nachricht geschrieben, um Bescheid zu geben, dass wir zehn Minuten später kommen.", "unregelmäßiges Partizip: escrito"),
        ("A2", "ha puesto", "Elena ____ las llaves encima de la mesa de la entrada.", "Perfekt (3. Sg. + legen, unregelm.)", "Elena hat die Schlüssel auf den Tisch im Eingangsbereich gelegt.", "unregelmäßiges Partizip: puesto"),
        ("B1", "he abierto", "Nunca ____ esa carpeta porque no tengo permiso.", "Perfekt (1. Sg. + öffnen, unregelm.)", "Ich habe diesen Ordner noch nie geöffnet, weil ich keine Berechtigung habe.", "unregelmäßiges Partizip: abierto"),
        ("B1", "se ha roto", "Se me cayó el vaso al suelo y ____ en mil pedazos.", "Perfekt reflexiv (3. Sg. + zerbrechen, unregelm.)", "Mir ist das Glas auf den Boden gefallen und in tausend Stücke zerbrochen.", "unregelmäßiges Partizip: roto"),
        ("A2", "alguna vez", "¿Has viajado ____ en tren de alta velocidad por España?", "jemals (Erfahrung bis jetzt)", "Bist du jemals mit dem Hochgeschwindigkeitszug durch Spanien gereist?", "Lebenserfahrung mit Perfekt + alguna vez"),
        ("B1", "ha resuelto", "Por fin el equipo técnico ____ el fallo del servidor.", "Perfekt (3. Sg. + lösen, unregelm.)", "Endlich hat das Technikteam den Serverfehler behoben.", "unregelmäßiges Partizip: resuelto"),
    ],
)

CK_07_INDEFINIDO_IMPERFECTO = make_cards(
    "ck_07",
    "Grammatik · Indefinido vs. Imperfecto",
    [
        ("A2", "fui", "El mes pasado ____ a Valencia por primera vez y me encantó.", "Indefinido: ir/ser (1. Sg.)", "Letzten Monat fuhr ich zum ersten Mal nach Valencia und es gefiel mir sehr.", "Indefinido bei abgeschlossenem Zeitraum"),
        ("A2", "tuve", "Ayer ____ que quedarme trabajando hasta las nueve de la noche.", "Indefinido: tener (1. Sg., stark)", "Gestern musste ich bis neun Uhr abends arbeiten.", "starker Indefinido-Stamm: tuv-"),
        ("A2", "hice", "El fin de semana pasado ____ una ruta por la sierra.", "Indefinido: hacer (1. Sg., stark)", "Letztes Wochenende machte ich eine Wanderung durch die Berge.", "starker Indefinido-Stamm: hic-"),
        ("A2", "dije", "Cuando vi el problema, le ____ enseguida lo que pensaba.", "Indefinido: decir (1. Sg., stark)", "Als ich das Problem sah, sagte ich ihm sofort, was ich dachte.", "starker Indefinido-Stamm: dij-"),
        ("B1", "puse", "En cuanto sonó el despertador, me ____ de pie sin pensarlo.", "Indefinido: poner (1. Sg., stark)", "Sobald der Wecker klingelte, stand ich ohne zu überlegen auf.", "starker Indefinido-Stamm: pus-"),
        ("B1", "pude", "Lo intenté varias veces, pero al final no ____ abrir la puerta.", "Indefinido: poder (1. Sg., stark)", "Ich versuchte es mehrmals, aber am Ende konnte ich die Tür nicht öffnen.", "starker Indefinido-Stamm: pud-"),
        ("B1", "supe", "Ayer ____ por un correo que cambiaron la fecha del examen.", "Indefinido: saber (1. Sg. → 'erfuhr')", "Gestern erfuhr ich per E-Mail, dass das Prüfungsdatum verschoben wurde.", "supe = erfahren (Bedeutungswechsel)"),
        ("B1", "vine", "El lunes ____ en bici porque hacía una mañana preciosa.", "Indefinido: venir (1. Sg., stark)", "Am Montag kam ich mit dem Fahrrad, weil ein wunderschöner Morgen war.", "starker Indefinido-Stamm: vin-"),
        ("B1", "pidió", "Al llegar al restaurante, Laura ____ agua sin gas.", "Indefinido: pedir (3. Sg., e→i)", "Als sie im Restaurant ankam, bestellte Laura stilles Wasser.", "Indefinido Vokalwechsel e→i (3. Sg./Pl.)"),
        ("B1", "durmió", "Después del viaje tan largo, el niño ____ diez horas seguidas.", "Indefinido: dormir (3. Sg., o→u)", "Nach der so langen Reise schlief das Kind zehn Stunden am Stück.", "Indefinido Vokalwechsel o→u (3. Sg./Pl.)"),
        ("A2", "era", "Cuando ____ pequeño, pasaba todos los veranos en el pueblo.", "Imperfecto: ser (1./3. Sg., unregelm.)", "Als ich klein war, verbrachte ich jeden Sommer im Dorf.", "Imperfecto für Hintergrund/Alter"),
        ("A2", "iba", "Antes ____ mucho al cine, pero ahora prefiero ver series en casa.", "Imperfecto: ir (1./3. Sg., unregelm.)", "Früher ging ich oft ins Kino, aber jetzt schaue ich lieber Serien zu Hause.", "Imperfecto für frühere Gewohnheit"),
        ("B1", "veía", "Desde el balcón de mi abuela se ____ todo el valle.", "Imperfecto: ver (1./3. Sg., unregelm.)", "Vom Balkon meiner Großmutter aus sah man das ganze Tal.", "unregelmäßiges Imperfecto: veía"),
        ("A2", "sonó", "Mientras preparábamos la cena, ____ el timbre de la puerta.", "Unterbrechung im Indefinido (klingeln)", "Während wir das Abendessen zubereiteten, klingelte es an der Tür.", "Hintergrund (Imperf.) + Handlung (Indef.)"),
        ("B1", "caminaba", "Cuando ____ hacia el metro, me encontré con un antiguo amigo.", "Hintergrund im Imperfecto (gehen)", "Als ich zur U-Bahn ging, traf ich einen alten Freund.", "laufende Handlung in Vergangenheit"),
        ("B1", "hacía", "Salimos a pasear aunque ____ bastante frío esa noche.", "Wetter-Hintergrund im Imperfecto", "Wir gingen spazieren, obwohl es an jenem Abend ziemlich kalt war.", "Wetterbeschreibung in Vergangenheit = Imperfecto"),
        ("B1", "quiso", "Al final no ____ aceptar la oferta porque le quedaba muy lejos.", "Indefinido: querer (3. Sg. → weigerte sich)", "Am Ende wollte er das Angebot nicht annehmen, weil es ihm zu weit weg war.", "no quiso = weigerte sich"),
        ("B1", "sabía", "Yo ya ____ que la reunión se iba a retrasar un poco.", "Imperfecto: saber (1./3. Sg. → wusste schon)", "Ich wusste schon, dass sich das Meeting etwas verzögern würde.", "sabía = wusste (Zustand)"),
    ],
)

CK_08_PLUSCUAM_INDIREKT = make_cards(
    "ck_08",
    "Grammatik · Pluscuamperfecto & Indirekte Rede",
    [
        ("B1", "había visto", "Cuando llegué a la entrada del cine, ya ____ a mi amigo en la cola.", "hatte gesehen (Pluscuamperfecto, 1. Sg.)", "Als ich am Kinoeingang ankam, hatte ich meinen Freund schon in der Schlange gesehen.", "Pluscuamperfecto: había + Partizip"),
        ("B1", "había salido", "Cuando fuimos a buscarlo, el último tren ya ____ de la estación.", "war schon abgefahren (Pluscuamperfecto)", "Als wir nach ihm schauten, war der letzte Zug bereits aus dem Bahnhof abgefahren.", "Vorvergangenheit mit ya"),
        ("B1", "habíamos hablado", "Reconocí su voz al instante porque ya ____ por teléfono.", "hatten gesprochen (Pluscuamperfecto)", "Ich erkannte seine Stimme sofort, weil wir schon telefoniert hatten.", "Pluscuamperfecto (1. Pl.)"),
        ("B1", "habían cerrado", "Llegamos a las nueve y cinco y desgraciadamente ya ____ la tienda.", "hatten geschlossen (Pluscuamperfecto)", "Wir kamen um fünf nach neun an und leider hatten sie den Laden schon geschlossen.", "Pluscuamperfecto (3. Pl.)"),
        ("B1", "estaba", "Marta me escribió ayer y me dijo que ____ muy contenta con el piso.", "indirekte Rede: sei/war (Imperfecto)", "Marta schrieb mir gestern und sagte, sie sei mit der Wohnung sehr zufrieden.", "Präsens → Imperfecto in indirekter Rede"),
        ("B1", "vendría", "Pablo prometió ayer que hoy ____ temprano para ayudarnos.", "indirekte Rede: würde kommen (Condicional)", "Pablo versprach gestern, er würde heute früh kommen, um uns zu helfen.", "Futur → Condicional in indirekter Rede"),
        ("B1", "había terminado", "El compañero me confirmó que ya ____ la presentación.", "indirekte Rede: habe beendet (Pluscuam.)", "Der Kollege bestätigte mir, dass er die Präsentation schon fertiggestellt habe.", "Perfekt/Indefinido → Pluscuamperfecto"),
        ("B1", "si", "El jefe me preguntó ____ podía encargarme del informe semanal.", "indirekte Ja/Nein-Frage ('ob')", "Der Chef fragte mich, ob ich den Wochenbericht übernehmen könnte.", "indirekte Entscheidungsfrage mit si"),
        ("B2", "viniera", "Le pedí por favor que ____ conmigo a la cita médica.", "indirekte Aufforderung (Subj. Imperf.)", "Ich bat ihn bitte, mit mir zum Arzttermin zu kommen.", "pedir que in Vergangenheit → Subj. Imperfecto"),
        ("B1", "dónde estaba", "Un turista me preguntó ____ el Museo del Prado.", "indirekte W-Frage (Wortstellung)", "Ein Tourist fragte mich, wo das Prado-Museum sei.", "indirekte Frage ohne Fragezeichen-Inversion"),
    ],
)

CK_09_FUTURO_CONDICIONAL = make_cards(
    "ck_09",
    "Grammatik · Futuro & Condicional",
    [
        ("A2", "hablaré", "Mañana por la mañana ____ con el banco para aclarar el pago.", "Futuro: sprechen (1. Sg.)", "Morgen früh werde ich mit der Bank sprechen, um die Zahlung zu klären.", "regelmäßiges Futuro (-é)"),
        ("B1", "tendré", "La semana que viene ____ más tiempo para quedar a cenar.", "Futuro: haben (1. Sg., unregelm.)", "Nächste Woche werde ich mehr Zeit haben, um zum Abendessen zu verabreden.", "unregelmäßiger Futurstamm: tendr-"),
        ("B1", "haré", "No te preocupes, este fin de semana ____ la compra grande.", "Futuro: machen (1. Sg., unregelm.)", "Keine Sorge, dieses Wochenende mache ich den Großeinkauf.", "unregelmäßiger Futurstamm: har-"),
        ("B1", "podré", "Con este ruido en la obra no ____ concentrarme bien.", "Futuro: können (1. Sg., unregelm.)", "Bei diesem Baustellenlärm werde ich mich nicht gut konzentrieren können.", "unregelmäßiger Futurstamm: podr-"),
        ("B1", "saldré", "Si termino pronto, ____ del trabajo a eso de las cinco.", "Futuro: rausgehen (1. Sg., unregelm.)", "Wenn ich früh fertig werde, gehe ich gegen fünf aus der Arbeit.", "unregelmäßiger Futurstamm: saldr-"),
        ("B1", "habrá", "En julio ____ mucha gente en la playa, mejor reservamos ya.", "Futuro von hay ('es wird geben')", "Im Juli wird viel los sein am Strand, besser wir reservieren schon.", "unpersönliches Futuro: habrá"),
        ("B1", "estará", "¿Por qué no contesta Luis? Supongo que ____ todavía en el tren.", "Futuro als Vermutung ('wohl sein')", "Warum antwortet Luis nicht? Er wird wohl noch im Zug sein.", "epistemisches Futuro der Gegenwart"),
        ("B1", "Serán", "No tengo reloj aquí, pero ____ más o menos las seis de la tarde.", "Futuro als Schätzung ('es werden wohl ... sein')", "Ich habe hier keine Uhr, aber es wird wohl ungefähr sechs Uhr abends sein.", "Uhrzeit-Vermutung mit serán"),
        ("A2", "Me gustaría", "____ probar un vino tinto de Rioja, ¿cuál me recomienda?", "Ich hätte gern / würde gern (höflich)", "Ich würde gern einen Rotwein aus Rioja probieren, welchen empfehlen Sie?", "höflicher Wunsch mit Condicional"),
        ("A2", "Podría", "Perdone, ¿____ repetir la última frase un poco más alto?", "Könnten Sie ... (höfliche Bitte)", "Entschuldigung, könnten Sie den letzten Satz etwas lauter wiederholen?", "höfliche Bitte mit podría"),
        ("B1", "deberías", "Llevas horas frente a la pantalla; creo que ____ descansar un rato.", "du solltest (Ratschlag)", "Du sitzt seit Stunden vor dem Bildschirm; ich finde, du solltest dich kurz ausruhen.", "Ratschlag mit deberías"),
        ("B1", "haría", "En tu lugar, yo ____ una copia de seguridad antes de actualizar.", "ich würde machen (hypothetisch)", "An deiner Stelle würde ich vor dem Update ein Backup machen.", "unregelmäßiger Condicional: haría"),
        ("B1", "tendría", "Con un poco más de organización, el equipo ____ menos estrés.", "hätte (3. Sg., Condicional)", "Mit etwas mehr Organisation hätte das Team weniger Stress.", "unregelmäßiger Condicional: tendría"),
        ("B1", "Querría", "____ cambiar esta reserva para el viernes siguiente, si es posible.", "Ich möchte / würde wollen (höflich)", "Ich möchte diese Buchung auf den nächsten Freitag verschieben, wenn möglich.", "höfliches querría"),
    ],
)

CK_10_IMPERATIV = make_cards(
    "ck_10",
    "Grammatik · Imperativ",
    [
        ("A2", "Ven", "____ aquí un segundo y mira lo que aparece en la pantalla.", "tú-Imperativ: kommen (unregelm.)", "Komm mal kurz her und schau, was auf dem Bildschirm erscheint.", "unregelmäßiger tú-Imperativ: ven"),
        ("A2", "Haz", "____ el favor de avisarme cuando llegues bien a casa.", "tú-Imperativ: machen (unregelm.)", "Tu mir den Gefallen und gib mir Bescheid, wenn du gut zu Hause ankommst.", "unregelmäßiger tú-Imperativ: haz"),
        ("A2", "Di", "____ siempre lo que piensas con respeto y claridad.", "tú-Imperativ: sagen (unregelm.)", "Sag immer mit Respekt und Klarheit, was du denkst.", "unregelmäßiger tú-Imperativ: di"),
        ("A2", "Pon", "____ tu nombre y tu correo electrónico en la parte superior.", "tú-Imperativ: setzen/schreiben (unregelm.)", "Trag deinen Namen und deine E-Mail-Adresse oben ein.", "unregelmäßiger tú-Imperativ: pon"),
        ("A2", "Ten", "____ cuidado al cruzar esta avenida porque pasan muchos taxis.", "tú-Imperativ: haben (unregelm.)", "Pass auf beim Überqueren dieser Straße, denn hier fahren viele Taxis.", "unregelmäßiger tú-Imperativ: ten"),
        ("A2", "Sal", "____ de casa con tiempo si no quieres perder el autobús.", "tú-Imperativ: rausgehen (unregelm.)", "Geh rechtzeitig aus dem Haus, wenn du den Bus nicht verpassen willst.", "unregelmäßiger tú-Imperativ: sal"),
        ("B1", "No te preocupes", "____ por el idioma; aquí todo el mundo tiene mucha paciencia.", "verneinter Imperativ (tú: sich sorgen)", "Mach dir keine Sorgen wegen der Sprache; hier haben alle viel Geduld.", "verneinter Imperativ = Subjuntivo + Pronomen davor"),
        ("B1", "No digas", "____ eso en broma delante del cliente, por favor.", "verneinter Imperativ (tú: sagen)", "Sag das bitte nicht im Spaß vor dem Kunden.", "no + Subjuntivo"),
        ("B1", "No lo hagas", "Si no estás convencido al cien por cien, mejor ____ todavía.", "verneinter Imperativ ('tu es nicht')", "Wenn du nicht zu hundert Prozent überzeugt bist, mach es lieber noch nicht.", "no + Pronomen + Subjuntivo"),
        ("B1", "Dígame", "Buenos días, ____ en qué le puedo ayudar hoy.", "Sie-Imperativ (decir + mir)", "Guten Tag, sagen Sie mir, womit ich Ihnen heute helfen kann.", "usted-Imperativ mit angehängtem Pronomen"),
        ("B1", "Pase", "Por favor, ____ por aquí y tome asiento mientras espera.", "Sie-Imperativ (eintreten)", "Bitte kommen Sie hier entlang und nehmen Sie Platz, während Sie warten.", "usted-Imperativ pasar → pase"),
        ("B1", "Cuéntamelo", "Suena interesantísimo, ____ todo cuando nos veamos luego.", "bejahter Imperativ + mir + es", "Das klingt super interessant, erzähl mir alles, wenn wir uns nachher sehen.", "Pronomen am bejahten Imperativ"),
    ],
)

CK_11_POR_PARA_RAUM = make_cards(
    "ck_11",
    "Grammatik · Por/Para, Raum & Konnektoren",
    [
        ("A2", "para", "Este paquete es ____ mi hermano, es su cumpleaños mañana.", "Empfänger ('für')", "Dieses Paket ist für meinen Bruder, morgen hat er Geburtstag.", "para + Empfänger"),
        ("A2", "por", "Muchas gracias ____ ayudarme con la mudanza el sábado.", "Dank/Grund ('für/wegen')", "Vielen Dank dafür, dass du mir am Samstag beim Umzug geholfen hast.", "gracias por + Grund"),
        ("B1", "para", "Necesito terminar este presupuesto ____ el viernes sin falta.", "feste Frist ('bis')", "Ich muss dieses Angebot unbedingt bis Freitag fertigstellen.", "para + Deadline"),
        ("B1", "por", "Ayer caminamos ____ el centro durante casi dos horas.", "Bewegung durch/entlang + Dauer", "Gestern sind wir fast zwei Stunden durchs Zentrum gelaufen.", "por für Ort (durch) / Zeitspanne"),
        ("B1", "sin embargo", "El hotel era sencillo; ____, el trato fue excelente.", "Verbindungsadverb ('jedoch/allerdings')", "Das Hotel war schlicht; allerdings war der Service ausgezeichnet.", "Gegensatz mit sin embargo"),
        ("B1", "aunque", "Saldremos a correr ____ caigan cuatro gotas.", "Konzessivkonjunktion ('obwohl/selbst wenn')", "Wir gehen laufen, selbst wenn ein paar Tropfen fallen.", "aunque + Subjuntivo (hypothetisch)"),
        ("B1", "por eso", "Me acosté a las dos y ____ hoy estoy medio dormido.", "Folge ('deshalb')", "Ich bin um zwei ins Bett gegangen und deshalb bin ich heute halb verschlafen.", "Folge mit por eso"),
        ("B1", "ya que", "____ estás aquí, ayúdame un momento a mover esta mesa.", "kausal ('da ja')", "Da du schon mal hier bist, hilf mir kurz diesen Tisch zu verrücken.", "Begründung am Satzanfang: ya que"),
        ("B1", "a pesar de", "____ tener poco tiempo, preparó una cena estupenda.", "Präposition ('trotz')", "Obwohl er wenig Zeit hatte, bereitete er ein großartiges Abendessen zu.", "a pesar de + Infinitiv/Nomen"),
        ("A2", "enfrente de", "La parada del autobús está justo ____ la biblioteca municipal.", "gegenüber von", "Die Bushaltestelle ist genau gegenüber von der Stadtbibliothek.", "Ortsangabe enfrente de"),
        ("A2", "al lado de", "Dejé tu paraguas ____ la puerta para que no se te olvide.", "neben", "Ich habe deinen Regenschirm neben die Tür gestellt, damit du ihn nicht vergisst.", "Ortsangabe al lado de"),
        ("A2", "detrás de", "El aparcamiento gratuito está ____ aquel edificio blanco.", "hinter", "Der kostenlose Parkplatz ist hinter jenem weißen Gebäude.", "Ortsangabe detrás de"),
        ("A2", "encima de", "No pongas el café caliente ____ los documentos importantes.", "auf / über (mit Kontakt)", "Stell den heißen Kaffee nicht auf die wichtigen Dokumente.", "Ortsangabe encima de"),
        ("A2", "antes de", "Lávate siempre las manos ____ sentarte a la mesa.", "vor (zeitlich + Infinitiv)", "Wasch dir immer die Hände, bevor du dich an den Tisch setzt.", "antes de + Infinitiv"),
    ],
)

CK_12_SUBJUNTIVO_SI = make_cards(
    "ck_12",
    "Grammatik · Subjuntivo & Si-Sätze",
    [
        ("B1", "vengas", "Quiero que ____ a la fiesta de inauguración el próximo viernes.", "Wunsch (tú + kommen → Subj. Präs.)", "Ich möchte, dass du nächsten Freitag zur Einweihungsfeier kommst.", "querer que + Subjuntivo"),
        ("B1", "salga", "Espero que todo ____ bien en tu entrevista de mañana.", "Hoffnung (es + ausgehen → Subj. Präs.)", "Ich hoffe, dass bei deinem Vorstellungsgespräch morgen alles gut geht.", "esperar que + Subjuntivo"),
        ("B1", "sea", "Es fundamental que el modelo ____ estable fuera de muestra.", "Bewertung (ser → Subj. Präs.)", "Es ist entscheidend, dass das Modell out-of-sample stabil ist.", "es fundamental que + sea"),
        ("B1", "tenga", "Busco un piso que ____ mucha luz natural y balcón.", "unbekanntes Merkmal (tener → Subj. Präs.)", "Ich suche eine Wohnung, die viel Tageslicht und einen Balkon hat.", "Relativsatz mit ungewisser Existenz"),
        ("B1", "haga", "No creo que ____ falta repetir toda la explicación otra vez.", "verneinte Meinung (hacer → Subj. Präs.)", "Ich glaube nicht, dass es nötig ist, die ganze Erklärung noch einmal zu wiederholen.", "no creer que + Subjuntivo"),
        ("B1", "tengamos", "Ojalá ____ buen tiempo durante nuestra escapada al norte.", "Wunsch 'hoffentlich' (1. Pl. + haben)", "Hoffentlich haben wir während unseres Kurztrips in den Norden gutes Wetter.", "ojalá + Subjuntivo"),
        ("B1", "entiendas", "Te envío el resumen hoy para que lo ____ antes de la reunión.", "Zweck (damit + verstehen → Subj. Präs.)", "Ich schicke dir die Zusammenfassung heute, damit du sie vor dem Meeting verstehst.", "para que + Subjuntivo"),
        ("B1", "llegues", "Llámame en cuanto ____ al aeropuerto para ir a recogerte.", "Zukunfts-Zeitbezug (sobald + ankommen)", "Ruf mich an, sobald du am Flughafen ankommst, damit ich dich abhole.", "en cuanto + zukunftsbezogener Subjuntivo"),
        ("B1", "esté", "Avísame cuando ____ listo el informe para revisarlo juntos.", "Zukunft (sobald fertig → estar)", "Gib mir Bescheid, wenn der Bericht fertig ist, damit wir ihn zusammen prüfen.", "cuando + Zukunft = Subjuntivo"),
        ("B1", "sepa", "Dudo mucho que alguien ____ la contraseña de esa cuenta vieja.", "Zweifel (wissen → Subj. Präs.)", "Ich bezweifle stark, dass jemand das Passwort dieses alten Kontos kennt.", "dudar que + Subjuntivo"),
        ("B1", "pueda", "Avísame antes de que se ____ cerrar el plazo de inscripción.", "vorher (bevor → poder → Subj. Präs.)", "Gib mir Bescheid, bevor die Anmeldefrist geschlossen werden kann.", "antes de que immer + Subjuntivo"),
        ("B2", "vaya", "Me sorprende que todavía no ____ nadie a solucionar la avería.", "Gefühlsreaktion (gehen → Subj. Präs.)", "Es überrascht mich, dass noch niemand hingeht, um die Störung zu beheben.", "Emotion + Subjuntivo: vaya"),
        ("A2", "tienes", "Si ____ alguna duda sobre el contrato, pregúntamelo sin problema.", "Si-Satz Typ I (real: wenn du hast)", "Wenn du irgendeine Frage zum Vertrag hast, frag mich einfach.", "Nach si im Typ I nie Präsens Subjuntivo!"),
        ("B1", "tuviera", "Si ____ más días libres, viajaría por todo el sur de España.", "Si-Satz Typ II (irreal: wenn ich hätte)", "Wenn ich mehr freie Tage hätte, würde ich durch ganz Südspanien reisen.", "Si + Imperfecto de Subjuntivo, Condicional"),
        ("B2", "fuera", "Si yo ____ tú, hablaría directamente con ella hoy mismo.", "Si-Satz Typ II ('wenn ich du wäre')", "Wenn ich du wäre, würde ich noch heute direkt mit ihr sprechen.", "Subjuntivo Imperfecto von ser/ir: fuera"),
        ("B2", "pudiera", "Si ____ volver atrás, estudiaría español mucho antes.", "Si-Satz Typ II ('wenn ich könnte')", "Wenn ich zurückspulen könnte, würde ich viel früher Spanisch lernen.", "Subjuntivo Imperfecto: pudiera"),
        ("B2", "hubiera sabido", "Si lo ____ antes, habría comprado los billetes la semana pasada.", "Si-Satz Typ III (wenn ich es gewusst hätte)", "Wenn ich es vorher gewusst hätte, hätte ich die Tickets letzte Woche gekauft.", "Si + Pluscuamperfecto de Subjuntivo"),
        ("B2", "habría ido", "De haber tenido tiempo, yo también ____ al concierto contigo.", "Si-Satz Typ III Hauptsatz ('wäre gegangen')", "Wenn ich Zeit gehabt hätte, wäre ich auch mit dir zum Konzert gegangen.", "Condicional compuesto / simple im Hauptsatz"),
    ],
)


# ---------------------------------------------------------------------------
# PART B: +100 Extra High-Frequency Spoken Satzbausteine (Chunks)
# ---------------------------------------------------------------------------

EXTRA_CHUNKS_SPECS: list[tuple[str, str, str, str, str, str]] = [
    ("A1", "por supuesto", "—¿Puedo sentarme aquí? —Sí, ____, está libre.", "selbstverständlich / natürlich", "—Darf ich mich hier hinsetzen? —Ja, selbstverständlich, der Platz ist frei.", "natürliche Bejahung"),
    ("A1", "de nada", "—Muchas gracias por el favor. —____, para eso estamos.", "gern geschehen / bitte schön", "—Vielen Dank für den Gefallen. —Gern geschehen, dafür sind wir ja da.", "Antwort auf Dank"),
    ("A1", "con permiso", "____, ¿me deja pasar hacia la salida, por favor?", "Entschuldigung / mit Verlaub (Vorbeigehen)", "Entschuldigung, lassen Sie mich bitte zum Ausgang durch?", "höfliches Durchfragen"),
    ("A2", "mucho gusto", "Encantado de conocerte, ____ en saludarte por fin.", "sehr erfreut", "Freut mich, dich kennenzulernen, sehr erfreut, dich endlich zu begrüßen.", "Vorstellungsformel"),
    ("A2", "qué tal", "Hola, Marcos, ¿____ te ha ido la semana?", "wie geht's / wie lief's", "Hallo Marcos, wie lief deine Woche?", "Alltagsbegrüßung"),
    ("A2", "más o menos", "—¿Entendiste toda la charla? —____, algunas partes iban rápido.", "so lala / ungefähr", "—Hast du den ganzen Vortrag verstanden? —Ungefähr, manche Teile waren schnell.", "Einschränkung im Gespräch"),
    ("A2", "claro que sí", "—¿Me echas una mano con estas cajas? —____, dame una.", "klar doch / natürlich", "—Hilfst du mir kurz mit diesen Kisten? —Klar doch, gib mir eine.", "begeisterte Zustimmung"),
    ("A2", "qué pena", "¿Se canceló el viaje por la lluvia? ¡____, con las ganas que tenías!", "wie schade!", "Die Reise wurde wegen des Regens abgesagt? Wie schade, wo du dich so gefreut hast!", "Mitgefühl ausdrücken"),
    ("A2", "qué suerte", "¿Te dieron el día libre el viernes? ¡____ tienes!", "was für ein Glück!", "Du hast am Freitag freibekommen? Was für ein Glück du hast!", "Ausruf der Freude"),
    ("A2", "ni idea", "—¿Sabes dónde puso Ana las llaves? —____, pregúntale a ella.", "keine Ahnung", "—Weißt du, wo Ana die Schlüssel hingelegt hat? —Keine Ahnung, frag sie.", "umgangssprachliche Verneinung"),
    ("A2", "por fin", "¡____ llegamos a la playa después de tres horas de coche!", "endlich!", "Endlich sind wir nach drei Stunden Autofahrt am Strand angekommen!", "Erleichterung"),
    ("A2", "en serio", "¿De verdad vas a mudarte a Madrid el mes que viene? ¿____?", "im Ernst?", "Du ziehst wirklich nächsten Monat nach Madrid? Im Ernst?", "Nachfrage bei Überraschung"),
    ("A2", "sin duda", "Es, ____, el mejor restaurante de tapas de todo el barrio.", "ohne Zweifel", "Es ist ohne Zweifel das beste Tapas-Restaurant im ganzen Viertel.", "Verstärkung einer Aussage"),
    ("A2", "al principio", "____ me costaba entender el acento, pero ya me he acostumbrado.", "am Anfang", "Am Anfang fiel es mir schwer, den Akzent zu verstehen, aber ich habe mich schon daran gewöhnt.", "zeitliche Einordnung"),
    ("A2", "al final", "Dudamos mucho, pero ____ decidimos coger el vuelo directo.", "am Ende / schließlich", "Wir haben lange gezweifelt, aber am Ende haben wir den Direktflug genommen.", "Abschluss einer Handlung"),
    ("A2", "de repente", "Estábamos charlando tranquilos y, ____, se fue la luz.", "plötzlich / auf einmal", "Wir unterhielten uns ganz ruhig und plötzlich fiel der Strom aus.", "plötzliches Ereignis"),
    ("A2", "a veces", "____ prefiero trabajar desde una cafetería tranquila.", "manchmal", "Manchmal arbeite ich lieber aus einem ruhigen Café.", "Häufigkeitsangabe"),
    ("A2", "casi siempre", "Los domingos ____ desayunamos tarde en casa.", "fast immer", "Sonntags frühstücken wir fast immer spät zu Hause.", "Häufigkeit"),
    ("A2", "casi nunca", "Últimamente ____ salgo entre semana porque madrugo mucho.", "fast nie", "In letzter Zeit gehe ich unter der Woche fast nie aus, weil ich sehr früh aufstehe.", "Häufigkeit"),
    ("A2", "otra vez", "Perdona, ¿me repites el número ____? No lo apunté bien.", "noch einmal / wieder", "Entschuldige, sagst du mir die Nummer noch einmal? Ich habe sie nicht richtig notiert.", "Wiederholung"),
    ("A2", "poco a poco", "No te agobies con la gramática; ____ todo irá encajando.", "nach und nach / Schritt für Schritt", "Mach dir keinen Stress wegen der Grammatik; nach und nach fügt sich alles.", "Ermutigung / Tempo"),
    ("A2", "ahora mismo", "Déjame acabar esta frase y te lo envío ____.", "sofort / genau jetzt", "Lass mich diesen Satz beenden, dann schicke ich es dir sofort.", "unmittelbare Gegenwart"),
    ("A2", "hoy en día", "____ casi todo el mundo reserva los billetes desde el móvil.", "heutzutage", "Heutzutage bucht fast jeder die Tickets vom Handy aus.", "Gegenwartsbezug"),
    ("A2", "por cierto", "____, ¿has recibido ya la confirmación del hotel?", "übrigens", "Übrigens, hast du schon die Bestätigung vom Hotel erhalten?", "Themenwechsel im Gespräch"),
    ("B1", "a propósito", "____ de lo que decías antes, tengo un dato curioso.", "apropos / wo du gerade ... erwähnt hast", "Apropos dem, was du vorhin sagtest, ich habe da eine interessante Info.", "Anknüpfung ans Gesprächsthema"),
    ("B1", "en realidad", "Parece serio al principio, pero ____ es muy cercano y amable.", "eigentlich / in Wirklichkeit", "Er wirkt am Anfang ernst, aber eigentlich ist er sehr herzlich und freundlich.", "Richtigstellung"),
    ("B1", "de hecho", "Me gusta bastante el picante; ____, siempre pido salsa aparte.", "tatsächlich / sogar", "Ich mag Scharfes ziemlich gern; tatsächlich bestelle ich immer extra Sauce dazu.", "Bekräftigung"),
    ("B1", "sobre todo", "En Madrid me encanta caminar por Retiro, ____ los domingos por la mañana.", "vor allem", "In Madrid spaziere ich total gern durch den Retiro, vor allem sonntags morgens.", "Hervorhebung"),
    ("B1", "o sea", "El tren sale a menos cuarto, ____ que hay que estar allí a las diez y media.", "also / das heißt", "Der Zug fährt um Viertel vor, das heißt, wir müssen um halb elf dort sein.", "mündliche Erklärung"),
    ("B1", "es decir", "Trabaja de forma autónoma, ____, factura directamente a sus clientes.", "das heißt / sprich", "Sie arbeitet selbstständig, das heißt, sie stellt ihren Kunden direkt Rechnungen.", "präzise Erläuterung"),
    ("B1", "más bien", "No estaba enfadado, ____ cansado después de todo el viaje.", "eher / vielmehr", "Er war nicht wütend, sondern eher müde nach der ganzen Reise.", "Nuancierung"),
    ("B1", "al menos", "No pude terminar todo el libro, pero ____ leí tres capítulos.", "wenigstens / zumindest", "Ich konnte nicht das ganze Buch beenden, aber zumindest habe ich drei Kapitel gelesen.", "Mindestmaß"),
    ("B1", "por lo menos", "Necesitaremos ____ veinte minutos para cruzar la ciudad en metro.", "mindestens", "Wir werden mindestens zwanzig Minuten brauchen, um die Stadt mit der U-Bahn zu durchqueren.", "Mindestangabe"),
    ("B1", "a lo mejor", "____ llueve esta tarde, así que llévate el paraguas por si acaso.", "vielleicht (umgangsspr. + Indikativ)", "Vielleicht regnet es heute Nachmittag, also nimm zur Sicherheit den Schirm mit.", "Alltags-Vielleicht (+ Indikativ!)"),
    ("B1", "por si acaso", "Guarda una copia del billete en papel ____ te quedas sin batería.", "für alle Fälle / sicherheitshalber", "Heb eine Papierkopie des Tickets auf, für den Fall, dass dein Akku leer wird.", "Vorsichtsmaßnahme"),
    ("B1", "en cuanto a", "____ tu propuesta de presupuesto, creo que es muy razonable.", "was ... betrifft", "Was deinen Budgetvorschlag betrifft, halte ich ihn für sehr vernünftig.", "Thema eingrenzen"),
    ("B1", "respecto a", "Quería consultarte una duda ____ las fechas del proyecto.", "bezüglich / hinsichtlich", "Ich wollte dir eine Frage bezüglich der Projektdaten stellen.", "formeller Themenbezug"),
    ("B1", "en lugar de", "____ coger un taxi, podemos ir andando por la calle principal.", "anstatt zu", "Anstatt ein Taxi zu nehmen, können wir über die Hauptstraße zu Fuß gehen.", "Alternative nennen"),
    ("B1", "a cambio de", "Le ayudé con su presentación ____ que revisara mi texto en español.", "im Gegenzug für", "Ich half ihm bei seiner Präsentation im Gegenzug dafür, dass er meinen spanischen Text prüfte.", "Gegenleistung"),
    ("B1", "tarde o temprano", "Si practicas diez minutos al día, ____ hablarás con soltura.", "früher oder später", "Wenn du zehn Minuten am Tag übst, wirst du früher oder später flüssig sprechen.", "Zeitausdruck"),
    ("B1", "a tiempo", "Por suerte salimos pronto y llegamos ____ para coger el avión.", "rechtzeitig / pünktlich", "Zum Glück sind wir früh los und kamen rechtzeitig an, um das Flugzeug zu erwischen.", "Pünktlichkeit"),
    ("B1", "de vez en cuando", "No tomo dulces todos los días, pero ____ cae un croissant.", "ab und zu", "Ich esse nicht jeden Tag Süßes, aber ab und zu gibt es mal ein Croissant.", "gelegentlich"),
    ("B1", "todo el mundo", "Aquí en el barrio ____ conoce esa panadería artesanal.", "jeder / alle Welt", "Hier im Viertel kennt jeder diese handwerkliche Bäckerei.", "todo el mundo = Singularverb!"),
    ("B1", "hoy mismo", "Si me pasas los datos ahora, lo dejo cerrado ____.", "noch heute", "Wenn du mir die Daten jetzt schickst, mache ich es noch heute fertig.", "Dringlichkeit"),
    ("B1", "el año que viene", "____ nos gustaría pasar un mes entero trabajando desde España.", "nächstes Jahr", "Nächstes Jahr würden wir gern einen ganzen Monat aus Spanien arbeiten.", "alltagstypischer Zukunftsbezug"),
    ("B1", "la semana pasada", "____ me olvidé de renovar el abono de transporte.", "letzte Woche", "Letzte Woche habe ich vergessen, das Nahverkehrsticket zu verlängern.", "Vergangenheitsbezug"),
    ("B1", "hace un rato", "Acaba de llamarme ____ para decirme que ya está en camino.", "vor einer Weile / vorhin", "Er hat mich vorhin angerufen, um mir zu sagen, dass er schon unterwegs ist.", "jüngste Vergangenheit"),
    ("B1", "dentro de poco", "El verano termina pronto y ____ volverá a hacer fresco por las noches.", "in Kürze / bald", "Der Sommer endet bald und in Kürze wird es abends wieder kühl.", "nahe Zukunft"),
    ("B1", "desde luego", "—¿Te parece buena idea esperar hasta mañana? —____, es lo más prudente.", "auf jeden Fall / natürlich", "—Findest du es eine gute Idee, bis morgen zu warten? —Auf jeden Fall, das ist am klügsten.", "starke Zustimmung"),
    ("B1", "no hay problema", "Si quieres cambiar la clase al miércoles, por mí ____.", "kein Problem", "Wenn du den Unterricht auf Mittwoch verlegen willst, von mir aus kein Problem.", "Unkompliziertheit zeigen"),
    ("B1", "qué va", "—¿Te molesta si pongo un poco de música? —¡____, ponla tranquilo!", "ach was! / keineswegs", "—Stört es dich, wenn ich etwas Musik anmache? —Ach was, mach sie ruhig an!", "freundliches Verneinen"),
    ("B1", "para nada", "—¿Estás cansado de tanto caminar? —____, todavía tengo energía.", "überhaupt nicht", "—Bist du müde vom vielen Laufen? —Überhaupt nicht, ich habe noch Energie.", "klare Verneinung"),
    ("B1", "ya veo", "—No vine ayer porque tuve fiebre. —Ah, ____, espero que estés mejor.", "verstehe / ach so", "—Ich bin gestern nicht gekommen, weil ich Fieber hatte. —Ah, verstehe, ich hoffe, es geht dir besser.", "Verständnis signalisieren"),
    ("B1", "tienes razón", "Lo he comprobado dos veces y ____: faltaba un cero en la tabla.", "du hast recht", "Ich habe es zweimal geprüft und du hast recht: in der Tabelle fehlte eine Null.", "recht geben"),
    ("B1", "depende de", "Si vamos a la terraza o no ____ si para el viento.", "hängt davon ab", "Ob wir auf die Terrasse gehen oder nicht, hängt davon ab, ob der Wind nachlässt.", "Abhängigkeit ausdrücken"),
    ("B1", "vale la pena", "Aunque la subida es dura, ____ ver el atardecer desde arriba.", "es lohnt sich", "Obwohl der Aufstieg hart ist, lohnt es sich, den Sonnenuntergang von oben zu sehen.", "Empfehlung"),
    ("B1", "me da igual", "Pizza o comida japonesa, ____; elige tú el sitio hoy.", "mir ist es egal", "Pizza oder japanisches Essen, mir ist es egal; such du heute den Laden aus.", "Entscheidung abgeben"),
    ("B1", "no me importa", "Si tienes que atender una llamada, ____ esperar cinco minutos.", "es macht mir nichts aus", "Wenn du telefonieren musst, macht es mir nichts aus, fünf Minuten zu warten.", "Gelassenheit"),
    ("B1", "me hace falta", "Antes de estudiar más vocabulario ____ repasar los tiempos pasados.", "ich brauche / mir fehlt", "Bevor ich mehr Vokabeln lerne, muss ich die Vergangenheitszeiten wiederholen.", "Bedarf ausdrücken"),
    ("B1", "me viene bien", "El jueves a las seis ____ porque justo salgo de la oficina.", "es passt mir gut (Termin)", "Donnerstag um sechs passt mir gut, weil ich da gerade aus dem Büro komme.", "Terminabstimmung"),
    ("B1", "qué te parece", "¿____ si vamos caminando hasta el centro en vez de coger taxi?", "was hältst du davon", "Was hältst du davon, wenn wir zu Fuß ins Zentrum gehen statt ein Taxi zu nehmen?", "Vorschlag machen"),
    ("B1", "por mi parte", "____ puedes cerrar ya el acuerdo; los números cuadran.", "von meiner Seite aus / meinetwegen", "Meinetwegen kannst du den Vertrag jetzt abschließen; die Zahlen stimmen.", "Einverständnis geben"),
    ("B1", "en mi opinión", "____, es mejor simplificar el proceso antes de automatizarlo.", "meiner Meinung nach", "Meiner Meinung nach ist es besser, den Prozess zu vereinfachen, bevor man ihn automatisiert.", "Meinung einleiten"),
    ("B1", "a decir verdad", "____, todavía no he tenido tiempo de leer el artículo entero.", "um ehrlich zu sein", "Um ehrlich zu sein, hatte ich noch keine Zeit, den ganzen Artikel zu lesen.", "ehrliche Einräumung"),
    ("B1", "lo antes posible", "Mándame los datos ____ para que pueda empezar con la prueba.", "so schnell wie möglich", "Schick mir die Daten so schnell wie möglich, damit ich mit dem Test anfangen kann.", "Eile ausdrücken"),
    ("B1", "lo mejor posible", "Intentaré explicar el concepto ____ en cinco minutos.", "so gut wie möglich", "Ich werde versuchen, das Konzept in fünf Minuten so gut wie möglich zu erklären.", "Bemühen ausdrücken"),
    ("B1", "como mucho", "Desde aquí hasta tu hotel tardaremos ____ diez minutos andando.", "höchstens", "Von hier bis zu deinem Hotel brauchen wir höchstens zehn Minuten zu Fuß.", "Obergrenze schätzen"),
    ("B1", "como mínimo", "Para notar progreso real hace falta practicar ____ quince minutos al día.", "mindestens", "Um echten Fortschritt zu merken, muss man mindestens fünfzehn Minuten am Tag üben.", "Untergrenze nennen"),
    ("B1", "sin embargo", "Prometió escribir pronto; ____, han pasado tres días sin noticias.", "jedoch / trotzdem", "Er versprach, bald zu schreiben; jedoch sind drei Tage ohne Nachricht vergangen.", "Widerspruch im Satz"),
    ("B1", "además de", "____ hablar inglés y alemán, quiere defenderse bien en español.", "außer / zusätzlich zu", "Außer Englisch und Deutsch zu sprechen, möchte er sich auf Spanisch gut verständigen.", "Ergänzung"),
    ("B1", "por un lado", "____ me atrae el clima de España, pero por otro echo de menos el bosque.", "einerseits", "Einerseits reizt mich das Klima Spaniens, aber andererseits vermisse ich den Wald.", "Abwägen von Argumenten"),
    ("B1", "por otro lado", "El piso es céntrico; ____, puede ser algo ruidoso los fines de semana.", "andererseits", "Die Wohnung ist zentral; andererseits kann es am Wochenende etwas laut sein.", "Gegenseite im Abwägen"),
    ("B1", "en resumen", "____, el experimento funcionó mejor con datos limpios y menos ruido.", "zusammengefasst", "Zusammengefasst funktionierte das Experiment besser mit sauberen Daten und weniger Rauschen.", "Fazit ziehen"),
    ("B1", "darse cuenta", "Estaba tan concentrado que no llegué a ____ de la hora.", "bemerken / realisieren (Infinitiv)", "Ich war so konzentriert, dass ich gar nicht bemerkt habe, wie spät es ist.", "wichtiges Alltagsverb darse cuenta de"),
    ("B1", "tener en cuenta", "Hay que ____ las comisiones antes de comparar ambas estrategias.", "berücksichtigen", "Man muss die Gebühren berücksichtigen, bevor man beide Strategien vergleicht.", "Abwägen / Rechnen"),
    ("B1", "echar de menos", "Cuando viajo mucho por trabajo, suelo ____ mi propia cama.", "vermissen", "Wenn ich beruflich viel reise, vermisse ich normalerweise mein eigenes Bett.", "span. Standard-Chunk für vermissen"),
    ("B1", "echar un vistazo", "¿Puedes ____ a este correo antes de que lo mande al cliente?", "einen Blick werfen auf", "Kannst du einen kurzen Blick auf diese E-Mail werfen, bevor ich sie an den Kunden schicke?", "Alltagsbitte im Büro"),
    ("B1", "ponerse de acuerdo", "Les costó media hora ____ sobre la fecha de la reunión.", "sich einigen", "Sie brauchten eine halbe Stunde, um sich auf das Datum des Meetings zu einigen.", "Einigung"),
    ("B1", "llevarse bien", "Por suerte me ____ con todos mis compañeros de equipo.", "sich gut verstehen (mit)", "Zum Glück verstehe ich mich mit allen meinen Teamkollegen gut.", "Beziehungen"),
    ("B1", "pasarlo bien", "¡Espero que ____ mucho en vuestra escapada a Sevilla!", "eine gute Zeit haben / Spaß haben (ihr)", "Ich hoffe, ihr habt viel Spaß bei eurem Kurztrip nach Sevilla!", "gute Wünsche"),
    ("B1", "tener prisa", "Perdona que no me pare a charlar, es que ____ y llego tarde.", "es eilig haben (1. Sg.)", "Entschuldige, dass ich nicht zum Plaudern stehen bleibe, aber ich habe es eilig und komme zu spät.", "Alltagsgrund"),
    ("B1", "tener sueño", "Anoche dormí cuatro horas y ahora ____ enorme.", "müde/schläfrig sein", "Gestern Nacht habe ich vier Stunden geschlafen und jetzt bin ich total müde.", "Körperzustand mit tener"),
    ("B1", "tener razón", "Acepto la crítica porque en este punto ____ tú.", "recht haben (2. Sg.)", "Ich akzeptiere die Kritik, denn in diesem Punkt hast du recht.", "Streit / Diskussion"),
    ("B1", "hacer caso", "No le ____ a ese comentario, lo dijo sin pensar.", "beachten / auf jemanden hören (tú-Imp. verneint? -> Imp: hagas)", "Hör nicht auf diesen Kommentar, das hat er unüberlegt gesagt.", "Wait -> prüfen!"),
    ("B1", "tardar en", "No creo que el mensajero ____ llegar más de diez minutos.", "lange brauchen bis (Infinitiv)", "Ich glaube nicht, dass der Bote länger als zehn Minuten braucht, bis er ankommt.", "Zeitdauer mit tardar en"),
    ("B1", "quedar en", "Al final ____ vernos a las ocho en la puerta del teatro.", "sich verabreden / vereinbaren (1. Pl., Indef.)", "Am Ende haben wir vereinbart, uns um acht vor der Tür des Theaters zu treffen.", "Verabredung"),
    ("B1", "contar con", "Puedes ____ mi ayuda siempre que tengas algún imprevisto.", "zählen auf / rechnen mit", "Du kannst immer auf meine Hilfe zählen, wenn etwas Unvorhergesehenes passiert.", "Verlässlichkeit"),
    ("B1", "tratar de", "Este capítulo ____ cómo evitar el sobreajuste en series temporales.", "handeln von (3. Sg.)", "Dieses Kapitel handelt davon, wie man Overfitting bei Zeitreihen vermeidet.", "Thema beschreiben"),
    ("B1", "estar a punto de", "Date prisa, que el tren ____ salir del andén tres.", "kurz davor stehen zu", "Beeil dich, der Zug fährt gleich von Gleis drei ab.", "unmittelbares Bevorstehen"),
    ("B1", "en todo caso", "No sé si vendrá Marta, pero ____ nosotros empezamos a las siete.", "auf jeden Fall / jedenfalls", "Ich weiß nicht, ob Marta kommt, aber auf jeden Fall fangen wir um sieben an.", "Festlegung"),
    ("B1", "por lo tanto", "Los datos están corruptos y, ____, hay que repetir la prueba.", "folglich / daher", "Die Daten sind fehlerhaft und daher muss der Test wiederholt werden.", "logische Konsequenz"),
    ("B1", "a fin de cuentas", "No merece la pena discutir por eso; ____ todos queremos lo mismo.", "letztendlich / schließlich", "Es lohnt sich nicht, darüber zu streiten; letztendlich wollen wir alle dasselbe.", "Abwägung"),
    ("B2", "que yo sepa", "____, todavía no han publicado los horarios de verano.", "soweit ich weiß", "Soweit ich weiß, haben sie die Sommerfahrpläne noch nicht veröffentlicht.", "Wissensvorbehalt"),
    ("B2", "por lo visto", "____, van a reformar toda la plaza mayor el mes que viene.", "anscheinend / offenbar", "Anscheinend wird nächsten Monat der gesamte Hauptplatz umgebaut.", "Hörensagen"),
    ("B2", "sin ir más lejos", "Muchos países cambian de horario; ____, aquí también se debate cada año.", "zum Beispiel gleich hier / um nicht weiter zu suchen", "Viele Länder stellen die Uhr um; zum Beispiel wird auch bei uns jedes Jahr darüber debattiert.", "konkretes naheliegendes Beispiel"),
    ("B2", "a primera vista", "____ parece un problema sencillo, pero tiene varios matices.", "auf den ersten Blick", "Auf den ersten Blick scheint es ein einfaches Problem zu sein, aber es hat mehrere Nuancen.", "erster Eindruck"),
    ("B2", "hoy por hoy", "____ no hay ningún método mágico que sustituya a unos buenos datos.", "stand heute / heutzutage", "Stand heute gibt es keine magische Methode, die gute Daten ersetzt.", "aktueller Stand"),
    ("B2", "ni mucho menos", "No es un trabajo imposible, ____; solo requiere constancia.", "keineswegs / bei Weitem nicht", "Es ist keine unmögliche Arbeit, keineswegs; sie erfordert nur Beständigkeit.", "starke Relativierung"),
    ("B2", "al fin y al cabo", "Tómate un respiro hoy; ____, mañana también hay tiempo.", "schließlich / letzten Endes", "Gönn dir heute eine Pause; schließlich ist morgen auch noch Zeit.", "Alltagsweisheit"),
    ("B2", "de todos modos", "Gracias por avisar, ____ iba a pasar por la oficina esta tarde.", "wie auch immer / sowieso", "Danke fürs Bescheidgeben, ich wollte heute Nachmittag sowieso im Büro vorbeischauen.", "so oder so"),
]
# Fix card 84 (`hacer caso`) cleanly so target matches grammar 100%:
EXTRA_CHUNKS_SPECS[83] = (
    "B1",
    "hagas caso",
    "No le ____ a ese comentario, lo dijo sin pensar en serio.",
    "beachten / auf jemanden hören (tú-Imperativ verneint)",
    "Hör nicht auf diesen Kommentar, das hat er nicht ernst gemeint.",
    "Redewendung hacer caso im verneinten Imperativ",
)
EXTRA_CHUNKS = make_cards("chunk_x", "Satzbausteine (Chunks)", EXTRA_CHUNKS_SPECS)


# ---------------------------------------------------------------------------
# PART C: Remaining ~55 Top-1000 Missing Spoken Spanish Words
# ---------------------------------------------------------------------------

FREQ_EXTRA = make_cards(
    "freq_x",
    "Top-1000 Kernwortschatz",
    [
        ("A1", "mirar", "Me gusta ____ por la ventana mientras viajo en tren.", "schauen / blicken (Infinitiv)", "Ich schaue gern aus dem Fenster, während ich Zug fahre.", "Grundverb mirar"),
        ("A1", "esperar", "Si llegas antes, puedes ____ en la cafetería de la esquina.", "warten / hoffen (Infinitiv)", "Wenn du früher ankommst, kannst du im Café an der Ecke warten.", "Grundverb esperar"),
        ("A1", "parte", "La mejor ____ del viaje fue cenar frente al mar.", "Teil (fem.)", "Der beste Teil der Reise war das Abendessen direkt am Meer.", "Nomen parte"),
        ("A2", "importar", "No debería ____ lo que opinen desconocidos en internet.", "wichtig sein / ausmachen (Infinitiv)", "Es sollte keine Rolle spielen, was Unbekannte im Internet meinen.", "Verb importar"),
        ("A1", "oír", "Desde aquí no consigo ____ bien lo que dice el ponente.", "hören (Infinitiv)", "Von hier aus kann ich nicht gut hören, was der Redner sagt.", "Verb oír"),
        ("A1", "genial", "¡Qué idea más ____! Hagámoslo este mismo sábado.", "großartig / genial", "Was für eine geniale Idee! Machen wir es gleich diesen Samstag.", "Alltagsadjektiv genial"),
        ("A2", "quizá", "____ vayamos al teatro este fin de semana si quedan entradas.", "vielleicht", "Vielleicht gehen wir dieses Wochenende ins Theater, wenn es noch Karten gibt.", "Adverb quizá"),
        ("A1", "tío", "Mi ____ vive en Málaga desde hace más de veinte años.", "Onkel", "Mein Onkel wohnt seit mehr als zwanzig Jahren in Málaga.", "Familienwort tío"),
        ("A1", "hija", "Su ____ pequeña empieza este año el colegio.", "Tochter", "Seine kleine Tochter fängt dieses Jahr mit der Schule an.", "Familienwort hija"),
        ("A1", "mano", "Dame la ____ para cruzar la calle entre tanta gente.", "Hand (fem., trotz -o!)", "Gib mir die Hand, um zwischen so vielen Leuten die Straße zu überqueren.", "la mano (Ausnahme bei -o)"),
        ("A1", "escuchar", "Mientras corro por el parque suelo ____ pódcasts en español.", "zuhören / anhören (Infinitiv)", "Während ich durch den Park laufe, höre ich meist Podcasts auf Spanisch.", "Verb escuchar"),
        ("A1", "doctor", "El ____ me recomendó beber más agua y descansar unos días.", "Arzt / Doktor", "Der Arzt empfahl mir, mehr Wasser zu trinken und mich ein paar Tage auszuruhen.", "Nomen doctor"),
        ("A1", "tomar", "¿Quieres ____ algo fresco en la terraza antes de volver?", "nehmen / trinken (Infinitiv)", "Möchtest du auf der Terrasse etwas Kühles trinken, bevor wir zurückgehen?", "Verb tomar"),
        ("A2", "allá", "Más ____ del puente hay un sendero precioso junto al río.", "dort drüben / weiter", "Hinter der Brücke gibt es einen wunderschönen Pfad am Fluss entlang.", "Ortsadverb allá"),
        ("A1", "arriba", "Las maletas grandes están ____, en la segunda planta.", "oben", "Die großen Koffer sind oben, im zweiten Stock.", "Ortsadverb arriba"),
        ("A1", "abajo", "La recepción está ____, justo al lado de la puerta principal.", "unten", "Die Rezeption ist unten, direkt neben der Haupttür.", "Ortsadverb abajo"),
        ("A2", "atrás", "Mira hacia ____ antes de dar marcha con el coche.", "zurück / nach hinten", "Schau nach hinten, bevor du mit dem Auto rückwärts fährst.", "Ortsadverb atrás"),
        ("A2", "afuera", "Hace muy buen tiempo; ¿comemos ____ en el jardín?", "draußen", "Es ist sehr schönes Wetter; essen wir draußen im Garten?", "Ortsadverb afuera"),
        ("A2", "adentro", "Hace frío en la terraza, mejor pasamos ____.", "drinnen / hinein", "Auf der Terrasse ist es kalt, gehen wir lieber rein.", "Ortsadverb adentro"),
        ("A2", "delante", "El coche azul que va ____ acaba de frenar de golpe.", "vorne", "Das blaue Auto, das vorne fährt, hat gerade abrupt gebremst.", "Ortsadverb delante"),
        ("A2", "loco", "Con tanto tráfico en hora punta uno se vuelve ____.", "verrückt", "Bei so viel Verkehr zur Stoßzeit wird man verrückt.", "Adjektiv loco"),
        ("B1", "morir", "Muchas plantas pueden ____ si no reciben suficiente luz.", "sterben (Infinitiv)", "Viele Pflanzen können eingehen, wenn sie nicht genug Licht bekommen.", "Verb morir"),
        ("A1", "lista", "Hice una ____ con todo lo que falta comprar para la cena.", "Liste", "Ich habe eine Liste mit allem gemacht, was fürs Abendessen noch eingekauft werden muss.", "Nomen lista"),
        ("B1", "tratar", "Este libro intenta ____ el tema con bastante claridad.", "behandeln / versuchen (Infinitiv)", "Dieses Buch versucht, das Thema ziemlich klar zu behandeln.", "Verb tratar"),
        ("A1", "cama", "Después de un día largo, solo quiero meterme en la ____.", "Bett", "Nach einem langen Tag will ich nur noch ins Bett.", "Nomen cama"),
        ("B1", "acerca", "Estuvimos conversando ____ de los planes para el próximo trimestre.", "über / bezüglich (acerca de)", "Wir unterhielten uns über die Pläne für das nächste Quartal.", "Präposition acerca de"),
        ("A2", "correcto", "El cálculo final es ____, ya puedes enviar la factura.", "richtig / korrekt", "Die Endabrechnung ist korrekt, du kannst die Rechnung jetzt verschicken.", "Adjektiv correcto"),
        ("A2", "rey", "El cuadro famoso muestra al antiguo ____ en el palacio.", "König", "Das berühmte Gemälde zeigt den ehemaligen König im Palast.", "Nomen rey"),
        ("A2", "fuego", "Cocinar a ____ lento mejora muchísimo el sabor del guiso.", "Feuer", "Bei schwacher Hitze zu kochen verbessert den Geschmack des Eintopfs enorm.", "Nomen fuego"),
        ("A2", "acabar", "Si nos organizamos bien, podemos ____ el proyecto antes del viernes.", "beenden / fertig werden (Infinitiv)", "Wenn wir uns gut organisieren, können wir das Projekt vor Freitag abschließen.", "Verb acabar"),
        ("A2", "real", "Este ejemplo está sacado de un caso ____ del mercado.", "real / echt", "Dieses Beispiel stammt aus einem echten Marktfall.", "Adjektiv real"),
        ("A1", "pregunta", "Tengo una última ____ antes de cerrar la llamada.", "Frage", "Ich habe noch eine letzte Frage, bevor wir das Gespräch beenden.", "Nomen pregunta"),
        ("A2", "millón", "La ciudad tiene más de un ____ de habitantes.", "Million", "Die Stadt hat mehr als eine Million Einwohner.", "Zahlwort millón"),
        ("A2", "resto", "Yo preparo la ensalada y tú te encargas del ____ de la cena.", "Rest", "Ich mache den Salat und du kümmerst dich um den Rest des Abendessens.", "Nomen resto"),
        ("A1", "palabra", "No entendí la última ____ de la frase, ¿la puedes repetir?", "Wort", "Ich habe das letzte Wort des Satzes nicht verstanden, kannst du es wiederholen?", "Nomen palabra"),
        ("B1", "modo", "De este ____ ahorramos tiempo y evitamos errores manuales.", "Art / Weise", "Auf diese Weise sparen wir Zeit und vermeiden manuelle Fehler.", "Nomen modo"),
        ("A2", "conocer", "Me encantaría ____ algún pueblo tranquilo del norte de España.", "kennenlernen (Infinitiv)", "Ich würde sehr gerne ein ruhiges Dorf im Norden Spaniens kennenlernen.", "Verb conocer"),
        ("B1", "demás", "Yo me quedo un rato más; los ____ ya podéis iros a casa.", "die übrigen / anderen", "Ich bleibe noch etwas; ihr anderen könnt schon nach Hause gehen.", "Pronomen los demás"),
        ("A2", "recordar", "Apúntalo en el móvil para ____ el código de entrada.", "sich erinnern / merken (Infinitiv)", "Notier es dir im Handy, um dir den Zugangscode zu merken.", "Verb recordar"),
        ("B1", "suceder", "Nadie sabía exactamente qué iba a ____ después de la votación.", "geschehen / passieren (Infinitiv)", "Niemand wusste genau, was nach der Abstimmung passieren würde.", "Verb suceder"),
        ("A2", "siguiente", "Nos bajamos en la ____ parada de metro.", "nächste / folgende", "Wir steigen an der nächsten U-Bahn-Station aus.", "Adjektiv siguiente"),
        ("A1", "mil", "Hay más de ____ razones para aprender otro idioma.", "tausend", "Es gibt mehr als tausend Gründe, eine weitere Sprache zu lernen.", "Zahlwort mil"),
        ("B1", "suponer", "Eso va a ____ un cambio importante en nuestra rutina diaria.", "bedeuten / voraussetzen (Infinitiv)", "Das wird eine wichtige Veränderung in unserem Alltag bedeuten.", "Verb suponer"),
        ("B1", "lamento", "____ mucho el retraso, hubo una incidencia en la línea de metro.", "ich bedauere / es tut mir leid", "Ich bedauere die Verspätung sehr, es gab eine Störung auf der U-Bahn-Linie.", "höfliches lamento"),
        ("A2", "adónde", "¿____ vais de vacaciones este verano?", "wohin?", "Wohin fahrt ihr diesen Sommer in den Urlaub?", "Fragewort adónde (Richtung)"),
        ("A2", "disculpe", "____, señor, ¿sabe si este autobús para en Sol?", "Entschuldigen Sie (Sie-Form)", "Entschuldigen Sie, wissen Sie, ob dieser Bus am Sol hält?", "höfliche Ansprache disculpe"),
        ("A2", "funcionar", "Después de reiniciar el router, todo volvió a ____ bien.", "funktionieren (Infinitiv)", "Nachdem wir den Router neu gestartet hatten, funktionierte alles wieder gut.", "Verb funcionar"),
        ("B1", "ocurrir", "¿Sabes qué suele ____ cuando sube tanto la volatilidad?", "passieren / vorkommen (Infinitiv)", "Weißt du, was normalerweise passiert, wenn die Volatilität so stark steigt?", "Verb ocurrir"),
        ("A2", "mitad", "Ya hemos recorrido la ____ del camino hasta la cima.", "Hälfte", "Wir haben schon die Hälfte des Weges bis zum Gipfel zurückgelegt.", "Nomen mitad"),
        ("B1", "tonto", "Qué error más ____ cometí al copiar el enlace equivocado.", "dumm / albern", "Was für einen dummen Fehler ich gemacht habe, als ich den falschen Link kopiert habe.", "Adjektiv tonto"),
        ("A2", "prueba", "Hicimos una ____ rápida antes de lanzar la nueva versión.", "Test / Probe / Beweis", "Wir haben vor dem Start der neuen Version einen schnellen Test gemacht.", "Nomen prueba"),
        ("A1", "salir", "Hoy prefiero quedarme en casa en vez de ____ por la noche.", "ausgehen / rausgehen (Infinitiv)", "Heute bleibe ich lieber zu Hause, statt abends auszugehen.", "Verb salir"),
        ("A1", "foto", "¿Nos hacemos una ____ juntos delante de la catedral?", "Foto (fem.: la foto!)", "Machen wir zusammen ein Foto vor der Kathedrale?", "Nomen la foto"),
        ("B1", "prometer", "No te quiero ____ nada que luego no pueda cumplir.", "versprechen (Infinitiv)", "Ich will dir nichts versprechen, was ich nachher nicht halten kann.", "Verb prometer"),
        ("A2", "negocio", "Abrieron un pequeño ____ de café de especialidad en el barrio.", "Geschäft / Unternehmen", "Sie haben ein kleines Spezialitäten-Café im Viertel eröffnet.", "Nomen negocio"),
        ("B1", "alegrar", "Esa noticia le va a ____ muchísimo el día a tu madre.", "erfreuen / aufheitern (Infinitiv)", "Diese Nachricht wird deiner Mutter den Tag enorm verschönern.", "Verb alegrar"),
        ("A1", "pie", "Prefiero ir a ____ porque hace un día soleado y agradable.", "Fuß (a pie = zu Fuß)", "Ich gehe lieber zu Fuß, weil es ein sonniger und angenehmer Tag ist.", "Nomen pie"),
        ("A2", "piso", "Encontramos un ____ luminoso cerca del parque del Retiro.", "Wohnung / Stockwerk", "Wir haben eine helle Wohnung in der Nähe des Retiro-Parks gefunden.", "Nomen piso"),
        ("A1", "viejo", "Tengo un portátil ____ que todavía uso para hacer pruebas.", "alt (Sachen/Personen)", "Ich habe einen alten Laptop, den ich noch für Tests benutze.", "Adjektiv viejo"),
        ("A2", "enseguida", "Toma asiento, ____ te traigo la carta y algo de agua.", "sofort / gleich", "Nimm Platz, ich bringe dir sofort die Karte und etwas Wasser.", "Adverb enseguida"),
    ],
)

ALL_GROUPS = [
    ("CK_01_SER_FRAGEN", CK_01_SER_FRAGEN),
    ("CK_02_VERBEN_PRAESENS", CK_02_VERBEN_PRAESENS),
    ("CK_03_PERIPHRASEN", CK_03_PERIPHRASEN),
    ("CK_04_GESPRAECHE_ALLTAG", CK_04_GESPRAECHE_ALLTAG),
    ("CK_05_PRONOMEN_GUSTAR", CK_05_PRONOMEN_GUSTAR),
    ("CK_06_PERFEKT", CK_06_PERFEKT),
    ("CK_07_INDEFINIDO_IMPERFECTO", CK_07_INDEFINIDO_IMPERFECTO),
    ("CK_08_PLUSCUAM_INDIREKT", CK_08_PLUSCUAM_INDIREKT),
    ("CK_09_FUTURO_CONDICIONAL", CK_09_FUTURO_CONDICIONAL),
    ("CK_10_IMPERATIV", CK_10_IMPERATIV),
    ("CK_11_POR_PARA_RAUM", CK_11_POR_PARA_RAUM),
    ("CK_12_SUBJUNTIVO_SI", CK_12_SUBJUNTIVO_SI),
    ("EXTRA_CHUNKS", EXTRA_CHUNKS),
    ("FREQ_EXTRA", FREQ_EXTRA),
]


def validate_card(card: dict) -> None:
    slug = card["slug"]
    assert card["target"].strip(), f"{slug}: empty target"
    assert len(card["target"]) <= 40, f"{slug}: target > 40 chars: {card['target']}"
    assert card["sentence"].count("____") == 1, f"{slug}: expected exactly 1 blank in {card['sentence']}"
    assert card["hint"].strip(), f"{slug}: empty hint"
    assert card["translation"].strip(), f"{slug}: empty translation"


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    before_total = conn.execute("SELECT COUNT(*) FROM concepts").fetchone()[0]
    before_reps = conn.execute("SELECT COUNT(*) FROM concepts WHERE reps > 0").fetchone()[0]
    before_rev = conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]

    existing_slugs = {r[0] for r in conn.execute("SELECT slug FROM concepts").fetchall()}
    existing_norm_sentences = {
        norm_es(reconstruct_spanish(r[0], r[1]))
        for r in conn.execute("SELECT default_sentence, target FROM concepts").fetchall()
        if r[0] and r[1]
    }

    now_ts = datetime.now(timezone.utc).timestamp()
    fresh_fsrs = json.dumps(Card().to_dict())

    inserted_total = 0
    skipped_total = 0

    for group_name, cards in ALL_GROUPS:
        ins = 0
        skp = 0
        for card in cards:
            validate_card(card)
            norm_full = norm_es(reconstruct_spanish(card["sentence"], card["target"]))
            if card["slug"] in existing_slugs or norm_full in existing_norm_sentences:
                skp += 1
                continue
            conn.execute(
                """
                INSERT INTO concepts (
                    slug, category, cefr, target, hint, prompt_goal,
                    fsrs_json, due_ts, reps, lapses, correct_count,
                    default_sentence, default_translation
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, 0, 0, ?, ?)
                """,
                (
                    card["slug"],
                    card["category"],
                    card["cefr"],
                    card["target"],
                    card["hint"],
                    card["prompt_goal"],
                    fresh_fsrs,
                    now_ts,
                    card["sentence"],
                    card["translation"],
                ),
            )
            existing_slugs.add(card["slug"])
            existing_norm_sentences.add(norm_full)
            ins += 1
        inserted_total += ins
        skipped_total += skp
        print(f"{group_name:28s}: +{ins:3d} inserted, {skp:2d} skipped")

    conn.commit()
    after_total = conn.execute("SELECT COUNT(*) FROM concepts").fetchone()[0]
    after_reps = conn.execute("SELECT COUNT(*) FROM concepts WHERE reps > 0").fetchone()[0]
    after_rev = conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
    conn.close()

    print(
        f"\nDB concepts: {before_total} -> {after_total} (+{inserted_total}, {skipped_total} skipped)\n"
        f"Preserved FSRS: learned={before_reps}->{after_reps}, reviews={before_rev}->{after_rev}"
    )


if __name__ == "__main__":
    main()
