#!/usr/bin/env python3
"""
Import two original, copyright-free Spanish frequency decks into spanisch_fsrs.db:
1) Satzbausteine (Chunks) — high-frequency multi-word expressions, lexical bundles,
   discourse markers, and Tim Ferriss 12 Golden Sentences pronoun patterns.
2) Top-1000 Kernwortschatz — genuinely missing top-1000/1200 spoken Spanish words
   identified by corpus diff against existing DB targets.
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fsrs import Card

DB_PATH = Path("/home/ts/Projects/spanisch_trainer/spanisch_fsrs.db")

# (cefr, target, hint, sentence, translation)
CHUNK_CARDS: list[tuple[str, str, str, str, str]] = [
    # --- 1. Discourse Markers (Marcadores del Discurso) ---
    ("B1", "es decir", "das heißt / mit anderen Worten", "Trabajamos en remoto, ____, cada uno desde su casa.", "Wir arbeiten remote, das heißt, jeder von zu Hause aus."),
    ("B1", "o sea", "also / das heißt (umgangssprachlich)", "El tren sale en diez minutos, ____ que debemos darnos prisa.", "Der Zug fährt in zehn Minuten ab, das heißt, wir müssen uns beeilen."),
    ("B1", "de hecho", "tatsächlich / eigentlich sogar", "Parece difícil al principio, pero ____ es bastante lógico.", "Am Anfang wirkt es schwierig, aber tatsächlich ist es ziemlich logisch."),
    ("B1", "en realidad", "in Wirklichkeit / eigentlich", "Dijo que estaba ocupado, pero ____ no quería venir.", "Er sagte, er sei beschäftigt, aber in Wirklichkeit wollte er nicht kommen."),
    ("B1", "por cierto", "übrigens", "____, ¿has recibido ya el correo del contable?", "Übrigens, hast du schon die E-Mail vom Buchhalter erhalten?"),
    ("B1", "sin embargo", "jedoch / allerdings", "El hotel era sencillo; ____, dormimos de maravilla.", "Das Hotel war schlicht; jedoch haben wir wunderbar geschlafen."),
    ("B1", "en cambio", "hingegen / im Gegensatz dazu", "A mí me gusta madrugar; mi hermano, ____, prefiere trasnochar.", "Ich stehe gern früh auf; mein Bruder hingegen bleibt lieber lange wach."),
    ("B1", "por lo tanto", "deshalb / folglich", "No encontramos pruebas suficientes; ____, cerramos el caso.", "Wir fanden keine ausreichenden Beweise; folglich schließen wir den Fall."),
    ("B1", "a pesar de", "trotz (+ Nomen/Infinitiv)", "Salimos a correr ____ la lluvia fría de esta mañana.", "Wir sind trotz des kalten Regens heute Morgen laufen gegangen."),
    ("B2", "no obstante", "nichtsdestotrotz / dennoch", "Hubo varios retrasos; ____, entregamos el proyecto a tiempo.", "Es gab mehrere Verzögerungen; dennoch lieferten wir das Projekt pünktlich ab."),
    ("B1", "sobre todo", "vor allem / besonders", "Me encanta viajar por España, ____ por el norte en verano.", "Ich reise sehr gern durch Spanien, vor allem im Sommer durch den Norden."),
    ("B1", "al menos", "zumindest / wenigstens", "Si no puedes quedarte a cenar, pasa ____ a saludar.", "Wenn du nicht zum Abendessen bleiben kannst, komm zumindest kurz Hallo sagen."),
    ("B2", "en absoluto", "überhaupt nicht / keineswegs", "No me molesta ____ que practiquemos español media hora más.", "Es stört mich überhaupt nicht, wenn wir noch eine halbe Stunde länger Spanisch üben."),
    ("B1", "sin duda", "zweifellos / ohne Zweifel", "Esta ha sido, ____, la mejor decisión del año.", "Das war ohne Zweifel die beste Entscheidung des Jahres."),
    ("B2", "más bien", "eher / vielmehr", "No es un problema técnico, sino ____ una cuestión de diseño.", "Es ist kein technisches Problem, sondern vielmehr eine Frage des Designs."),
    ("B1", "en primer lugar", "erstens / zunächst einmal", "____, quiero agradeceros a todos vuestra ayuda.", "Zunächst einmal möchte ich euch allen für eure Hilfe danken."),
    ("B1", "por un lado", "einerseits", "____ quiero vivir en el centro, pero por otro busco silencio.", "Einerseits möchte ich im Zentrum wohnen, andererseits suche ich Ruhe."),
    ("B1", "por otro lado", "andererseits", "El sueldo es bueno; ____, el horario es muy exigente.", "Das Gehalt ist gut; andererseits sind die Arbeitszeiten sehr anspruchsvoll."),
    ("B1", "de todas formas", "jedenfalls / sowieso / trotzdem", "No hace falta que traigas nada, pero gracias ____.", "Du musst nichts mitbringen, aber trotzdem danke."),
    ("B1", "en resumen", "zusammengefasst / kurz gesagt", "____, necesitamos simplificar el código antes de lanzarlo.", "Kurz gesagt: Wir müssen den Code vor dem Start vereinfachen."),
    ("B2", "al fin y al cabo", "schließlich / letzten Endes", "No te preocupes tanto; ____ todos cometemos errores.", "Mach dir nicht so viele Sorgen; schließlich machen wir alle Fehler."),
    ("B2", "a fin de cuentas", "unterm Strich / letztendlich", "____, lo único que importa es que el sistema sea estable.", "Unterm Strich zählt nur, dass das System stabil läuft."),
    ("B1", "por lo general", "im Allgemeinen / normalerweise", "____, los restaurantes en Madrid abren bastante tarde.", "Im Allgemeinen öffnen die Restaurants in Madrid ziemlich spät."),
    ("B2", "por lo visto", "anscheinend / offenbar", "____, la reunión de mañana se ha adelantado a las nueve.", "Anscheinend wurde das morgige Meeting auf neun Uhr vorverlegt."),
    ("B2", "a decir verdad", "um ehrlich zu sein", "____, no había entendido esa regla hasta hoy.", "Um ehrlich zu sein, hatte ich diese Regel bis heute nicht verstanden."),
    ("B2", "en definitiva", "kurzum / letztlich", "____, la calidad de los datos decide el resultado del modelo.", "Letztlich entscheidet die Datenqualität über das Ergebnis des Modells."),
    ("A2", "por supuesto", "selbstverständlich / natürlich", "¿Puedo abrir la ventana un poco? — ¡Sí, ____!", "Kann ich das Fenster ein bisschen öffnen? — Ja, selbstverständlich!"),
    ("B1", "desde luego", "natürlich / allerdings / auf jeden Fall", "Es un restaurante caro, pero ____ se come increíble.", "Es ist ein teures Restaurant, aber man isst dort auf jeden Fall unglaublich gut."),
    ("B1", "ni hablar", "kommt überhaupt nicht infrage / auf keinen Fall", "¿Pagar el doble por lo mismo? ¡De eso ____!", "Das Doppelte für dasselbe zahlen? Das kommt überhaupt nicht infrage!"),
    ("A2", "en serio", "im Ernst / wirklich", "¿De verdad vas a correr una maratón? ¿Lo dices ____?", "Läufst du wirklich einen Marathon? Meinst du das im Ernst?"),
    ("B1", "menos mal", "zum Glück / ein Glück", "____ que trajiste el paraguas, porque empezó a llover fuerte.", "Zum Glück hast du den Regenschirm mitgebracht, denn es hat stark angefangen zu regnen."),
    ("B1", "a ver si", "mal sehen, ob / hoffentlich", "____ terminamos pronto para tomar un café fuera.", "Mal sehen, ob wir bald fertig werden, um draußen einen Kaffee zu trinken."),
    ("B1", "por si acaso", "für alle Fälle / sicherheitshalber", "Llevo una chaqueta en la mochila ____ refresca por la noche.", "Ich nehme sicherheitshalber eine Jacke im Rucksack mit, falls es abends kühl wird."),
    ("B1", "qué va", "ach wo / keineswegs (umgangssprachlich)", "¿Estás cansado ya? — ¡____, tengo mucha energía!", "Bist du schon müde? — Ach wo, ich habe noch jede Menge Energie!"),

    # --- 2. Time & Frequency Chunks ---
    ("B1", "a menudo", "oft / häufig", "Voy a caminar por el Retiro muy ____.", "Ich gehe sehr oft im Retiro spazieren."),
    ("A2", "a veces", "manchmal", "____ prefiero estudiar por la noche cuando hay silencio.", "Manchmal lerne ich lieber nachts, wenn alles still ist."),
    ("B1", "de vez en cuando", "ab und zu / hin und wieder", "____ salimos a cenar tapas con unos amigos.", "Ab und zu gehen wir mit ein paar Freunden Tapas essen."),
    ("B1", "de repente", "plötzlich / auf einmal", "Estábamos charlando tranquilos y ____ empezó a nevar.", "Wir plauderten ruhig, und plötzlich fing es an zu schneien."),
    ("B1", "de pronto", "auf einmal / unvermittelt", "____ se fue la luz en todo el edificio.", "Auf einmal fiel im ganzen Gebäude der Strom aus."),
    ("A2", "al principio", "am Anfang / anfangs", "____ me costaba entender la velocidad a la que hablan aquí.", "Am Anfang fiel es mir schwer, das Sprechtempo hier zu verstehen."),
    ("A2", "al final", "am Ende / schließlich", "Buscamos el libro por todas partes y ____ estaba en el coche.", "Wir suchten das Buch überall, und am Ende lag es im Auto."),
    ("B1", "mientras tanto", "währenddessen / inzwischen", "Tú prepara el café; ____, yo recojo la mesa.", "Mach du den Kaffee; währenddessen räume ich den Tisch ab."),
    ("B1", "a partir de", "ab / beginnend mit", "____ mañana empezamos con la nueva rutina de entrenamiento.", "Ab morgen beginnen wir mit der neuen Trainingsroutine."),
    ("B2", "a lo largo de", "im Laufe von / entlang", "Aprendimos muchísimas expresiones ____ todo el viaje.", "Wir haben im Laufe der ganzen Reise sehr viele Ausdrücke gelernt."),
    ("B1", "cuanto antes", "so schnell wie möglich / möglichst bald", "Tenemos que resolver este fallo ____.", "Wir müssen diesen Fehler so schnell wie möglich beheben."),
    ("B1", "lo antes posible", "baldmöglichst / so bald wie möglich", "Por favor, confírmame tu asistencia ____.", "Bitte bestätige mir deine Teilnahme so bald wie möglich."),
    ("B1", "en seguida", "sofort / gleich", "Siéntate ahí, que vuelvo ____ con dos vasos de agua.", "Setz dich dorthin, ich bin gleich mit zwei Gläsern Wasser zurück."),
    ("A2", "de nuevo", "wieder / erneut", "El sistema falló ____ justo después de reiniciar.", "Das System fiel direkt nach dem Neustart erneut aus."),
    ("A2", "otra vez", "noch einmal / wieder", "Explícamelo ____, por favor, que esta parte es clave.", "Erklär es mir bitte noch einmal, denn dieser Teil ist entscheidend."),
    ("B1", "hoy en día", "heutzutage", "____ casi todo el mundo lee las noticias en el móvil.", "Heutzutage liest fast jeder die Nachrichten auf dem Handy."),
    ("B1", "hasta ahora", "bisher / bis jetzt", "____ no hemos tenido ningún problema con la conexión.", "Bisher hatten wir keinerlei Probleme mit der Verbindung."),
    ("B1", "desde hace", "seit (+ Zeitspanne)", "Vivo en Madrid ____ más de dos años.", "Ich lebe seit mehr als zwei Jahren in Madrid."),
    ("B1", "en cuanto", "sobald", "Avísame ____ llegues a la estación.", "Sag mir Bescheid, sobald du am Bahnhof ankommst."),
    ("B2", "tan pronto como", "sobald wie / gleich nachdem", "Empezaremos la reunión ____ llegue todo el equipo.", "Wir beginnen das Meeting, sobald das ganze Team da ist."),
    ("B2", "tarde o temprano", "früher oder später", "Si practicas cada día, ____ hablarás con total fluidez.", "Wenn du jeden Tag übst, wirst du früher oder später völlig fließend sprechen."),
    ("B1", "de momento", "momentan / vorerst", "____ nos quedamos con la versión sencilla porque funciona bien.", "Vorerst bleiben wir bei der einfachen Version, weil sie gut funktioniert."),
    ("B1", "por ahora", "fürs Erste / aktuell", "____ no hace falta comprar otro servidor.", "Fürs Erste muss kein weiterer Server gekauft werden."),
    ("B1", "cada vez más", "immer mehr", "La gente usa ____ herramientas locales de inteligencia artificial.", "Die Leute nutzen immer mehr lokale KI-Werkzeuge."),
    ("B1", "a tiempo", "rechtzeitig / pünktlich", "Salimos con margen y llegamos ____ al aeropuerto.", "Wir sind mit Puffer losgefahren und kamen rechtzeitig am Flughafen an."),
    ("B1", "de inmediato", "unverzüglich / sofort", "Cuando recibas la alerta, responde ____.", "Wenn du die Warnung erhältst, reagiere unverzüglich."),

    # --- 3. High-Frequency Verbal Chunks & Collocations ---
    ("B1", "darse cuenta", "bemerken / sich klarwerden", "Es increíble lo rápido que uno puede ____ de sus propios errores.", "Es ist unglaublich, wie schnell man seine eigenen Fehler bemerken kann."),
    ("B1", "tener en cuenta", "berücksichtigen / im Blick behalten", "Hay que ____ los costes de transacción antes de operar.", "Man muss die Transaktionskosten vor dem Handeln berücksichtigen."),
    ("B1", "hacer falta", "nötig sein / fehlen / brauchen", "No te preocupes, no ____ que imprimas el contrato.", "Keine Sorge, es ist nicht nötig, dass du den Vertrag ausdruckst."),
    ("B1", "dar igual", "egal sein", "A mí me ____ si comemos pasta o arroz hoy.", "Mir ist es egal, ob wir heute Pasta oder Reis essen."),
    ("B1", "valer la pena", "sich lohnen", "Subir hasta el mirador cansa un poco, pero va a ____.", "Der Aufstieg zum Aussichtspunkt ist etwas anstrengend, aber es wird sich lohnen."),
    ("B1", "merecer la pena", "es wert sein / sich lohnen", "Aprender un idioma nuevo siempre ____.", "Eine neue Sprache zu lernen lohnt sich immer."),
    ("B1", "echar de menos", "vermissen", "Cuando viajo mucho, suelo ____ el café de mi barrio.", "Wenn ich viel reise, vermisse ich meistens den Kaffee aus meinem Viertel."),
    ("A2", "tener ganas", "Lust haben (mit de + Infinitiv)", "Hoy sí ____ de salir a cenar fuera.", "Heute habe ich richtig Lust, essen zu gehen."),
    ("B2", "llevar a cabo", "durchführen / umsetzen", "Vamos a ____ una auditoría completa de los datos.", "Wir werden ein vollständiges Audit der Daten durchführen."),
    ("B2", "poner en marcha", "in Gang setzen / starten", "Mañana piensan ____ el nuevo servicio en producción.", "Morgen wollen sie den neuen Dienst in Produktion starten."),
    ("B2", "dar por hecho", "als selbstverständlich voraussetzen", "No podemos ____ que el modelo funcione igual fuera de muestra.", "Wir können nicht als selbstverständlich voraussetzen, dass das Modell out-of-sample genauso funktioniert."),
    ("B2", "hacerse cargo", "übernehmen / sich kümmern um", "Mi socio va a ____ de la parte fiscal este trimestre.", "Mein Partner übernimmt dieses Quartal den steuerlichen Teil."),
    ("B2", "salir adelante", "zurechtkommen / sich durchbeißen", "Aunque fue un año duro, supimos ____ con disciplina.", "Obwohl es ein hartes Jahr war, haben wir es mit Disziplin geschafft."),
    ("B1", "caer bien", "sympathisch sein", "Tu amigo nuevo me va a ____ seguro.", "Dein neuer Freund wird mir bestimmt sympathisch sein."),
    ("B1", "llevarse bien", "sich gut verstehen (mit jemandem)", "Por suerte los compañeros del equipo suelen ____.", "Zum Glück verstehen sich die Kollegen im Team meistens gut."),
    ("B1", "hacer caso", "beachten / auf jemanden hören", "Si no te sientes bien, debes ____ al médico.", "Wenn du dich nicht wohlfühlst, musst du auf den Arzt hören."),
    ("B1", "prestar atención", "aufpassen / Aufmerksamkeit schenken", "Conviene ____ a los pequeños detalles del contrato.", "Es ist ratsam, auf die kleinen Details des Vertrags zu achten."),
    ("B1", "tener sentido", "Sinn ergeben", "Tu explicación empieza a ____ ahora que veo los datos.", "Deine Erklärung ergibt jetzt, wo ich die Daten sehe, Sinn."),
    ("B2", "tener que ver", "zu tun haben mit (+ con)", "El ruido del mercado no suele ____ con el valor real.", "Das Marktrauschen hat meistens nichts mit dem realen Wert zu tun."),
    ("B2", "pasar por alto", "übersehen / außer Acht lassen", "Un buen análisis no debe ____ ningún riesgo extremo.", "Eine gute Analyse darf kein Extremrisiko übersehen."),
    ("B1", "echar un vistazo", "einen Blick werfen auf (+ a)", "¿Puedes ____ a estas cifras antes de enviar el informe?", "Kannst du einen Blick auf diese Zahlen werfen, bevor du den Bericht schickst?"),
    ("B1", "echar una mano", "unter die Arme greifen / helfen", "Si vas muy apurado de tiempo, puedo ____ con las gráficas.", "Wenn du zeitlich sehr knapp bist, kann ich dir mit den Grafiken helfen."),
    ("B1", "estar de acuerdo", "einverstanden sein / zustimmen", "La mayoría suele ____ en reducir la complejidad.", "Die Mehrheit ist meistens damit einverstanden, die Komplexität zu verringern."),
    ("B1", "ponerse de acuerdo", "sich einigen", "Tardaron dos horas en ____ sobre el precio final.", "Sie brauchten zwei Stunden, um sich auf den Endpreis zu einigen."),
    ("B1", "estar a gusto", "sich wohlfühlen", "Me encanta este café porque siempre se puede ____ leyendo.", "Ich mag dieses Café, weil man sich dort beim Lesen immer wohlfühlt."),
    ("B1", "dejar claro", "klarstellen", "Antes de firmar quiero ____ todos los plazos.", "Vor der Unterschrift möchte ich alle Fristen klarstellen."),
    ("B2", "sacar provecho", "Nutzen ziehen / profitieren (de)", "Debemos ____ de cada error para mejorar el sistema.", "Wir müssen aus jedem Fehler Nutzen ziehen, um das System zu verbessern."),
    ("B2", "tomar el pelo", "auf den Arm nehmen / veräppeln", "¿Cien euros por un café? ¡Me debes de estar intentando ____!", "Hundert Euro für einen Kaffee? Du willst mich wohl auf den Arm nehmen!"),
    ("B1", "quedar en", "verabreden / sich einigen auf", "Al final logramos ____ vernos el jueves a las siete.", "Am Ende konnten wir uns darauf einigen, uns am Donnerstag um sieben zu treffen."),

    # --- 4. Logical, Prepositional & Structural Frames ---
    ("B1", "en vez de", "anstatt (+ Infinitiv/Nomen)", "Prefiero caminar ____ coger el taxi cuando hace sol.", "Ich gehe lieber zu Fuß, anstatt bei Sonne ein Taxi zu nehmen."),
    ("B1", "en lugar de", "anstelle von", "____ quejarnos del problema, vamos a buscar una solución.", "Anstatt uns über das Problem zu beklagen, suchen wir eine Lösung."),
    ("B1", "a través de", "durch / über / mittels", "Aprendí muchísimo vocabulario ____ la lectura diaria.", "Ich habe durch das tägliche Lesen sehr viel Wortschatz gelernt."),
    ("B2", "a causa de", "aufgrund von / wegen", "El partido se suspendió ____ la tormenta eléctrica.", "Das Spiel wurde wegen des Gewitters abgesagt."),
    ("A2", "gracias a", "dank", "____ tu consejo evité cometer un error muy caro.", "Dank deines Rats habe ich vermieden, einen sehr teuren Fehler zu machen."),
    ("B2", "respecto a", "bezüglich / hinsichtlich", "¿Qué opinas ____ la nueva propuesta de diseño?", "Was hältst du bezüglich des neuen Design-Vorschlags?"),
    ("B2", "en cuanto a", "was ... angeht / hinsichtlich", "____ la memoria, la GPU funciona mucho más rápido ahora.", "Was den Speicher angeht, läuft die GPU jetzt viel schneller."),
    ("B1", "de acuerdo con", "laut / gemäß / im Einklang mit", "____ el informe, las ventas subieron en el tercer trimestre.", "Laut dem Bericht stiegen die Verkäufe im dritten Quartal."),
    ("B2", "en torno a", "rund um / etwa / ungefähr", "La temperatura en julio suele rondar ____ los treinta grados.", "Die Temperatur im Juli liegt normalerweise bei rund dreißig Grad."),
    ("B1", "alrededor de", "um ... herum / ungefähr", "Nos reunimos ____ la mesa para revisar los planos.", "Wir versammelten uns um den Tisch, um die Pläne durchzusehen."),
    ("B1", "a favor de", "zugunsten / für", "Casi todo el equipo votó ____ simplificar la interfaz.", "Fast das ganze Team stimmte für die Vereinfachung der Oberfläche."),
    ("B1", "en contra de", "gegen", "No tengo nada ____ trabajar temprano si terminamos antes.", "Ich habe nichts dagegen, früh zu arbeiten, wenn wir früher fertig sind."),
    ("B2", "a cambio de", "im Gegenzug für / gegen", "Te paso mis apuntes de economía ____ tus notas de español.", "Ich gebe dir meine Wirtschaftsnotizen im Gegenzug für deine Spanischnotizen."),
    ("B2", "con tal de", "unter der Bedingung, dass / solange nur", "Acepto el cambio ____ que mantengamos los atajos de teclado.", "Ich akzeptiere die Änderung, solange wir die Tastaturkürzel behalten."),
    ("B2", "siempre que", "sofern / immer wenn", "Podemos salir a correr mañana, ____ no llueva fuerte.", "Wir können morgen laufen gehen, sofern es nicht stark regnet."),
    ("B2", "a menos que", "es sei denn (+ Subjuntivo)", "Salimos puntuales a las ocho, ____ haya un imprevisto.", "Wir fahren pünktlich um acht los, es sei denn, es kommt etwas dazwischen."),
    ("B2", "antes de que", "bevor (+ Subjuntivo)", "Guarda los cambios ____ se apague el portátil.", "Speichere die Änderungen, bevor sich der Laptop abschaltet."),
    ("B2", "sin que", "ohne dass (+ Subjuntivo)", "El sistema se actualizó ____ nadie notara el corte.", "Das System aktualisierte sich, ohne dass jemand die Unterbrechung bemerkte."),
    ("B1", "ni siquiera", "nicht einmal / noch nicht mal", "Estaba tan cansado que ____ cenó antes de acostarse.", "Er war so müde, dass er vor dem Schlafengehen nicht einmal zu Abend aß."),
    ("B1", "en caso de", "im Falle von / falls", "____ emergencia, pulsa el botón rojo de la derecha.", "Im Notfall drück den roten Knopf rechts."),
    ("B2", "el hecho de", "die Tatsache, dass", "____ que practiques diez minutos diarios marca la diferencia.", "Die Tatsache, dass du täglich zehn Minuten übst, macht den Unterschied."),
    ("B1", "lo que pasa", "was passiert / die Sache ist die, dass", "____ es que no tenemos suficientes datos todavía.", "Die Sache ist die, dass wir noch nicht genug Daten haben."),
    ("B1", "el caso es", "Tatsache ist / auf jeden Fall", "____ que hoy terminamos el trabajo antes de comer.", "Auf jeden Fall beenden wir heute die Arbeit vor dem Mittagessen."),
    ("B1", "a lo mejor", "vielleicht / möglicherweise (+ Indikativ)", "____ vamos este sábado a dar una vuelta por la sierra.", "Vielleicht fahren wir diesen Samstag für einen Ausflug in die Berge."),
    ("B1", "puede que", "es kann sein, dass (+ Subjuntivo)", "____ llegue diez minutos tarde por el tráfico.", "Es kann sein, dass ich wegen des Verkehrs zehn Minuten zu spät komme."),
    ("B1", "como mucho", "höchstens / maximal", "El archivo pesa ____ dos megabytes, así que carga al instante.", "Die Datei ist höchstens zwei Megabyte groß, sie lädt also sofort."),
    ("B1", "por suerte", "zum Glück / glücklicherweise", "____ teníamos una copia de seguridad en el disco externo.", "Zum Glück hatten wir ein Backup auf der externen Festplatte."),
    ("B1", "sin querer", "aus Versehen / unabsichtlich", "Borré la última línea ____ al pulsar una tecla equivocada.", "Ich habe aus Versehen die letzte Zeile gelöscht, als ich eine falsche Taste drückte."),

    # --- 5. Tim Ferriss 12 Golden Sentences Structural Patterns ---
    ("B1", "se la da", "gibt es ihr/ihm (Doppelpronomen Dativ->se + Akk.)", "Él tiene la llave y ____ a María antes de salir.", "Er hat den Schlüssel und gibt ihn María vor dem Rausgehen."),
    ("B1", "dárselo", "es ihm/ihr geben (Infinitiv + angehängtes Doppelpronomen)", "Mañana tengo que ____ personalmente en la oficina.", "Morgen muss ich es ihm/ihr persönlich im Büro geben."),
    ("B1", "dársela", "sie/es ihr/ihm geben (fem. Objekt angehängt)", "Si encuentras mi chaqueta, puedes ____ a mi hermano.", "Wenn du meine Jacke findest, kannst du sie meinem Bruder geben."),
    ("A2", "es la de", "ist die von ... (Besitzanzeige mit Artikel)", "Esta mochila azul ____ Juan, no la mía.", "Dieser blaue Rucksack ist der von Juan, nicht meiner."),
]

# Top-1000/1200 spoken Spanish words confirmed missing as DB targets by frequency diff
TOP1000_CARDS: list[tuple[str, str, str, str, str]] = [
    ("A2", "vida", "Leben", "Lleva una ____ muy tranquila desde que vive cerca del mar.", "Er führt ein sehr ruhiges Leben, seit er am Meer wohnt."),
    ("A2", "cosa", "Ding / Sache", "Solo falta una ____ antes de cerrar la maleta.", "Es fehlt nur noch eine Sache, bevor wir den Koffer schließen."),
    ("A2", "tipo", "Typ / Art", "¿Qué ____ de música escuchas cuando trabajas?", "Welche Art von Musik hörst du, wenn du arbeitest?"),
    ("A2", "idea", "Idee", "Tuve una ____ excelente para simplificar la aplicación.", "Ich hatte eine hervorragende Idee, um die App zu vereinfachen."),
    ("A2", "amor", "Liebe", "Cocinan cada plato con mucho ____ y paciencia.", "Sie kochen jedes Gericht mit viel Liebe und Geduld."),
    ("A2", "familia", "Familie", "Toda mi ____ se reúne el domingo para comer paella.", "Meine ganze Familie kommt am Sonntag zum Paella-Essen zusammen."),
    ("A2", "cabeza", "Kopf", "Después de tantas horas frente a la pantalla me duele la ____.", "Nach so vielen Stunden vor dem Bildschirm tut mir der Kopf weh."),
    ("B1", "forma", "Form / Art und Weise", "Esa no es ____ de hablarle a un compañero de equipo.", "Das ist keine Art, mit einem Teamkollegen zu sprechen."),
    ("B1", "manera", "Art / Weise", "Encontramos una ____ más rápida de calcular el resultado.", "Wir fanden eine schnellere Art, das Ergebnis zu berechnen."),
    ("A2", "camino", "Weg / Pfad", "El ____ hasta el refugio cruza un bosque muy bonito.", "Der Weg bis zur Hütte führt durch einen sehr schönen Wald."),
    ("A2", "rápido", "schnell", "Este ordenador procesa los datos mucho más ____.", "Dieser Computer verarbeitet die Daten viel schneller."),
    ("A2", "juntos", "zusammen / gemeinsam", "Vamos a revisar el ejercicio ____ después de comer.", "Wir schauen uns die Übung nach dem Essen gemeinsam an."),
    ("A2", "feliz", "glücklich / froh", "Se puso muy ____ al recibir la carta de aceptación.", "Sie wurde sehr glücklich, als sie das Zulassungsschreiben erhielt."),
    ("B1", "muerte", "Tod", "La novela trata sobre la vida y la ____ en el siglo diecinueve.", "Der Roman handelt von Leben und Tod im neunzehnten Jahrhundert."),
    ("A2", "corazón", "Herz", "Escucha a tu ____ antes de tomar una decisión importante.", "Hör auf dein Herz, bevor du eine wichtige Entscheidung triffst."),
    ("A2", "jefe", "Chef / Vorgesetzter", "Nuestro ____ aprobó las vacaciones de agosto sin problemas.", "Unser Chef hat den August-Urlaub problemlos genehmigt."),
    ("A2", "ojos", "Augen", "Cerró los ____ un minuto para descansar la vista.", "Er schloss für eine Minute die Augen, um die Sehkraft auszuruhen."),
    ("A2", "cara", "Gesicht", "Tiene la ____ roja después de correr bajo el sol.", "Sie hat ein rotes Gesicht nach dem Laufen in der Sonne."),
    ("A2", "viejo", "alt", "Este edificio ____ tiene más de doscientos años de historia.", "Dieses alte Gebäude hat über zweihundert Jahre Geschichte."),
    ("A2", "clase", "Klasse / Unterricht", "Hoy en ____ aprendimos a usar el subjuntivo con ejemplos.", "Heute im Unterricht haben wir gelernt, den Subjuntivo mit Beispielen zu nutzen."),
    ("B1", "guerra", "Krieg", "El museo conserva cartas escritas durante la ____.", "Das Museum bewahrt Briefe auf, die während des Krieges geschrieben wurden."),
    ("B1", "sangre", "Blut", "El análisis de ____ confirmó que todo está en orden.", "Die Blutuntersuchung bestätigte, dass alles in Ordnung ist."),
    ("A2", "cuerpo", "Körper", "Dormir ocho horas ayuda al ____ a recuperarse mejor.", "Acht Stunden zu schlafen hilft dem Körper, sich besser zu erholen."),
    ("A2", "malo", "schlecht / böse", "No es un ____ plan si salimos antes del tráfico.", "Es ist kein schlechter Plan, wenn wir vor dem Verkehr losfahren."),
    ("A2", "par", "Paar / paar", "Solo necesito un ____ de minutos para terminar este correo.", "Ich brauche nur ein paar Minuten, um diese E-Mail zu beenden."),
    ("A2", "luz", "Licht", "Enciende la ____ del pasillo porque ya está oscuro.", "Mach das Flurlicht an, weil es schon dunkel ist."),
    ("A2", "sitio", "Ort / Platz", "Conozco un ____ tranquilo donde hacen el mejor café.", "Ich kenne einen ruhigen Ort, wo sie den besten Kaffee machen."),
    ("A2", "perdón", "Entschuldigung / Verzeihung", "____, ¿sabe si este tren para en Nuevos Ministerios?", "Entschuldigung, wissen Sie, ob dieser Zug in Nuevos Ministerios hält?"),
    ("A2", "calle", "Straße", "Vivimos en una ____ peatonal muy cerca de la plaza.", "Wir wohnen in einer Fußgängerstraße ganz nah am Platz."),
    ("B1", "orden", "Ordnung / Befehl", "Mantener cierto ____ en la mesa ayuda a concentrarse.", "Eine gewisse Ordnung auf dem Tisch zu halten hilft bei der Konzentration."),
    ("B1", "duro", "hart / schwierig", "Fue un entrenamiento ____, pero valió el esfuerzo.", "Es war ein hartes Training, aber die Anstrengung hat sich gelohnt."),
    ("A2", "perro", "Hund", "Sacamos a pasear al ____ todas las mañanas por el parque.", "Wir gehen jeden Morgen mit dem Hund durch den Park spazieren."),
    ("A2", "cielo", "Himmel", "Hoy no hay ni una nube en el ____ azul.", "Heute ist keine einzige Wolke am blauen Himmel."),
    ("B1", "extraño", "seltsam / fremd", "Qué ____, la puerta estaba abierta cuando llegamos.", "Wie seltsam, die Tür war offen, als wir ankamen."),
    ("B1", "raro", "seltsam / selten", "Es bastante ____ que nieve en Madrid en abril.", "Es ist ziemlich selten, dass es im April in Madrid schneit."),
    ("A2", "noticias", "Nachrichten / Neuigkeiten", "Escucho las ____ de la mañana mientras desayuno.", "Ich höre die Morgennachrichten beim Frühstück."),
    ("B1", "control", "Kontrolle / Steuerung", "Es importante no perder el ____ cuando hay presión.", "Es ist wichtig, unter Druck nicht die Kontrolle zu verlieren."),
    ("B1", "odio", "Hass / ich hasse", "____ quedarme atascado en el tráfico los lunes.", "Ich hasse es, montags im Stau stecken zu bleiben."),
    ("B1", "frente", "Stirn / Vorderseite (gegenüber: ... a)", "La farmacia está justo ____ a la salida del metro.", "Die Apotheke liegt genau gegenüber dem Metro-Ausgang."),
    ("A2", "divertido", "lustig / unterhaltsam", "El viaje en coche con ellos fue súper ____.", "Die Autofahrt mit ihnen war super lustig."),
    ("A2", "boca", "Mund", "No hables con la ____ llena mientras cenas.", "Sprich nicht mit vollem Mund beim Abendessen."),
    ("A2", "largo", "lang", "Tuvimos un viaje muy ____ hasta la costa norte.", "Wir hatten eine sehr lange Reise bis zur Nordküste."),
    ("B1", "voz", "Stimme", "Tiene una ____ tan suave que resulta fácil escucharla.", "Sie hat eine so ruhige Stimme, dass man ihr leicht zuhört."),
    ("B1", "ambos", "beide", "____ hermanos estudiaron ingeniería en la misma universidad.", "Beide Brüder haben an derselben Universität Ingenieurwesen studiert."),
    ("A2", "edad", "Alter", "A esa ____ ya hablaba tres idiomas con soltura.", "In diesem Alter sprach sie schon drei Sprachen fließend."),
    ("A2", "pie", "Fuß", "Fuimos a ____ desde el hotel hasta el museo.", "Wir gingen zu Fuß vom Hotel bis zum Museum."),
    ("A2", "negro", "schwarz", "Siempre llevo un abrigo ____ cuando hace frío.", "Ich trage immer einen schwarzen Mantel, wenn es kalt ist."),
    ("A2", "aire", "Luft", "Abrimos la ventana para que entre ____ fresco.", "Wir öffnen das Fenster, damit frische Luft hereinkommt."),
    ("B1", "mente", "Geist / Verstand", "Hacer deporte temprano despeja la ____ para todo el día.", "Früh Sport zu treiben macht den Kopf für den ganzen Tag frei."),
    ("A2", "campo", "Land / Feld", "Los fines de semana vamos al ____ a desconectar.", "Am Wochenende fahren wir aufs Land, um abzuschalten."),
    ("B2", "tras", "nach / hinter", "____ analizar los datos, descartamos la primera hipótesis.", "Nach der Analyse der Daten verwarfen wir die erste Hypothese."),
    ("A2", "hotel", "Hotel", "Reservamos un ____ pequeño cerca de la estación.", "Wir haben ein kleines Hotel in der Nähe des Bahnhofs gebucht."),
    ("A2", "foto", "Foto", "Envíame esa ____ de la pizarra para repasar el vocabulario.", "Schick mir dieses Foto von der Tafel, um die Vokabeln zu wiederholen."),
    ("B1", "abogado", "Anwalt / Rechtsanwalt", "Consultamos con un ____ antes de firmar el alquiler.", "Wir haben einen Anwalt konsultiert, bevor wir den Mietvertrag unterschrieben."),
    ("B1", "compañía", "Firma / Gesellschaft", "Fundó una ____ tecnológica hace cinco años.", "Er gründete vor fünf Jahren ein Technologieunternehmen."),
    ("B1", "relación", "Beziehung / Zusammenhang", "No hay ninguna ____ entre ambas variables.", "Es gibt keinen Zusammenhang zwischen den beiden Variablen."),
    ("B1", "montón", "Haufen / jede Menge (umgangssprachlich)", "Hoy tengo un ____ de trabajo pendiente.", "Heute habe ich eine Menge Arbeit vor mir."),
    ("A2", "cena", "Abendessen", "La ____ de bienvenida será a las nueve en el centro.", "Das Willkommens-Abendessen findet um neun im Zentrum statt."),
    ("B1", "sentir", "fühlen / bedauern", "Vas a ____ mucha diferencia con la pantalla calibrada.", "Du wirst mit dem kalibrierten Bildschirm einen großen Unterschied spüren."),
    ("A2", "caja", "Kiste / Schachtel / Kasse", "Guardamos los cables viejos en una ____ de cartón.", "Wir bewahren die alten Kabel in einem Pappkarton auf."),
    ("A2", "bonito", "hübsch / schön", "Qué sitio tan ____ para ver la puesta de sol.", "Was für ein schöner Ort, um den Sonnenuntergang zu sehen."),
    ("A2", "línea", "Linie / Zeile", "Coge la ____ cuatro del metro hasta Argüelles.", "Nimm die Metrolinie vier bis Argüelles."),
    ("A2", "tienda", "Laden / Geschäft", "Compré el aceite de oliva en la ____ de la esquina.", "Ich habe das Olivenöl im Laden an der Ecke gekauft."),
    ("A2", "centro", "Zentrum / Mitte", "Quedamos en el ____ para dar una vuelta.", "Wir treffen uns im Zentrum für einen Spaziergang."),
    ("B2", "salvo", "außer / abgesehen von", "Todos asistieron a clase ____ dos compañeros enfermos.", "Alle nahmen am Unterricht teil, außer zwei kranken Kollegen."),
    ("A2", "mes", "Monat", "El próximo ____ viajamos una semana a Lisboa.", "Nächsten Monat reisen wir für eine Woche nach Lissabon."),
    ("A2", "sol", "Sonne", "Hace un ____ estupendo para desayunar en la terraza.", "Es scheint eine herrliche Sonne, um auf der Terrasse zu frühstücken."),
    ("A2", "normal", "normal", "Es ____ equivocarse al aprender palabras nuevas.", "Es ist normal, beim Lernen neuer Wörter Fehler zu machen."),
    ("B1", "traje", "Anzug", "Llevaba un ____ azul oscuro para la entrevista.", "Er trug einen dunkelblauen Anzug für das Vorstellungsgespräch."),
    ("B1", "placer", "Vergnügen / Freude", "Ha sido un verdadero ____ trabajar juntos en este proyecto.", "Es war eine echte Freude, zusammen an diesem Projekt zu arbeiten."),
    ("A2", "barco", "Schiff / Boot", "Cruzamos la bahía en ____ al atardecer.", "Wir überquerten die Bucht bei Sonnenuntergang mit dem Boot."),
    ("A2", "blanco", "weiß", "Prefiero el papel en ____ antes que un diseño recargado.", "Mir ist schlichtes weißes Papier lieber als ein überladenes Design."),
    ("A2", "programa", "Programm / Sendung", "Instalamos un ____ ligero para medir el rendimiento.", "Wir installierten ein schlankes Programm, um die Leistung zu messen."),
    ("A2", "cumpleaños", "Geburtstag", "Celebramos su ____ con una cena en casa.", "Wir feierten seinen Geburtstag mit einem Abendessen zu Hause."),
    ("A2", "canción", "Lied / Song", "Esa ____ suena todos los días en la radio.", "Dieses Lied läuft jeden Tag im Radio."),
    ("A2", "hermosa", "wunderschön (fem.)", "Desde aquí arriba hay una vista ____ de toda la sierra.", "Von hier oben hat man eine wunderschöne Aussicht auf das ganze Gebirge."),
    ("B1", "boda", "Hochzeit", "Invitaron a toda la familia a su ____ en Sevilla.", "Sie luden die ganze Familie zu ihrer Hochzeit in Sevilla ein."),
    ("B1", "cualquiera", "irgendein / jeder beliebige", "____ que practique cada día notará avances rápidos.", "Jeder, der jeden Tag übt, wird schnelle Fortschritte bemerken."),
    ("A2", "sala", "Saal / Raum / Wohnzimmer", "La conferencia empieza en la ____ principal en cinco minutos.", "Die Konferenz beginnt in fünf Minuten im Hauptsaal."),
    ("B1", "silencio", "Stille / Ruhe", "Por la noche reina un ____ absoluto en el barrio.", "Nachts herrscht im Viertel eine absolute Stille."),
    ("A2", "avión", "Flugzeug", "Nuestro ____ aterriza en Madrid a las diez de la noche.", "Unser Flugzeug landet um zehn Uhr abends in Madrid."),
    ("B1", "investigación", "Forschung / Untersuchung", "Publicaron los resultados de la ____ en una revista científica.", "Sie veröffentlichten die Forschungsergebnisse in einer Fachzeitschrift."),
    ("B1", "mantener", "aufrechterhalten / behalten", "Cuesta menos ____ un hábito diario que empezar desde cero.", "Es kostet weniger Mühe, eine tägliche Gewohnheit beizubehalten, als bei null anzufangen."),
    ("A2", "papel", "Papier / Rolle", "Anoté la dirección en un trozo de ____.", "Ich notierte die Adresse auf ein Stück Papier."),
    ("B1", "gracioso", "lustig / witzig", "Contó un chiste tan ____ que no podíamos parar de reír.", "Er erzählte einen so witzigen Witz, dass wir nicht aufhören konnten zu lachen."),
    ("B1", "deseo", "Wunsch / ich wünsche", "Mi mayor ____ es hablar español con naturalidad.", "Mein größter Wunsch ist es, natürlich Spanisch zu sprechen."),
    ("B1", "contacto", "Kontakt", "Seguimos en ____ por mensaje para coordinar la semana.", "Wir bleiben per Nachricht in Kontakt, um die Woche zu koordinieren."),
    ("B1", "verdadero", "wahr / echt", "Un ____ amigo te dice la verdad aunque duela.", "Ein wahrer Freund sagt dir die Wahrheit, auch wenn sie wehtut."),
    ("B1", "alma", "Seele", "Pusieron toda el ____ en restaurar la casa antigua.", "Sie steckten ihre ganze Seele in die Restaurierung des alten Hauses."),
    ("A2", "disculpa", "Entschuldigung", "____, ¿puedes repetir el número de teléfono?", "Entschuldigung, kannst du die Telefonnummer wiederholen?"),
    ("B1", "matrimonio", "Ehe / Ehepaar", "Llevan veinte años de ____ feliz.", "Sie führen eine zwanzig Jahre lange glückliche Ehe."),
    ("A2", "oro", "Gold", "El precio del ____ subió tras los datos de inflación.", "Der Goldpreis stieg nach den Inflationszahlen."),
    ("B1", "permiso", "Erlaubnis", "Pedimos ____ para grabar la charla en vídeo.", "Wir baten um Erlaubnis, den Vortrag auf Video aufzunehmen."),
    ("B1", "peligro", "Gefahr", "No hay ningún ____ si respetas las señales de la ruta.", "Es besteht keine Gefahr, wenn du die Wegweiser beachtest."),
    ("A2", "derecha", "rechts / Rechte", "Gira a la ____ justo después del semáforo.", "Bieg direkt nach der Ampel nach rechts ab."),
    ("B1", "maravilloso", "wunderbar / herrlich", "Pasamos un fin de semana ____ en la costa.", "Wir verbrachten ein wunderbares Wochenende an der Küste."),
    ("B1", "ninguno", "keiner / keines", "De todos esos archivos, ____ está dañado.", "Von all diesen Dateien ist keine einzige beschädigt."),
    ("B1", "crimen", "Verbrechen", "La novela policíaca resuelve el ____ en el último capítulo.", "Der Kriminalroman löst das Verbrechen im letzten Kapitel auf."),
    ("B1", "escena", "Szene / Schauplatz", "Repite la ____ cinco veces con el audio para memorizar el ritmo.", "Wiederhole die Szene fünfmal mit dem Audio, um dir den Rhythmus einzuprägen."),
    ("B1", "señal", "Signal / Zeichen", "En el sótano casi no llega la ____ del móvil.", "Im Keller kommt das Handysignal kaum an."),
    ("B1", "honor", "Ehre", "Es un ____ colaborar con investigadores tan rigurosos.", "Es ist eine Ehre, mit so gewissenhaften Forschern zusammenzuarbeiten."),
    ("A2", "cocina", "Küche", "El olor a café recién hecho llena toda la ____.", "Der Duft von frisch gebrühtem Kaffee erfüllt die ganze Küche."),
    ("A2", "vestido", "Kleid", "Llevaba un ____ verde muy elegante para la cena.", "Sie trug ein sehr elegantes grünes Kleid für das Abendessen."),
    ("A2", "caballo", "Pferd", "Aprendió a montar a ____ durante su estancia en Andalucía.", "Er lernte während seines Aufenthalts in Andalusien reiten."),
    ("B1", "agradable", "angenehm / nett", "Hace una brisa muy ____ esta tarde en la terraza.", "Heute Nachmittag weht eine sehr angenehme Brise auf der Terrasse."),
    ("A2", "carne", "Fleisch", "En ese restaurante asan la ____ a la brasa.", "In diesem Restaurant grillen sie das Fleisch über Holzkohle."),
    ("A2", "mar", "Meer", "Dormir escuchando las olas del ____ relaja muchísimo.", "Beim Einschlafen die Meereswellen zu hören entspannt enorm."),
    ("A2", "luna", "Mond", "Esta noche la ____ llena ilumina todo el valle.", "Heute Nacht erleuchtet der Vollmond das ganze Tal."),
    ("B1", "energía", "Energie", "Después de dormir bien tengo ____ para todo el día.", "Nach gutem Schlaf habe ich Energie für den ganzen Tag."),
    ("A2", "izquierda", "links / Linke", "La estación queda a mano ____ al cruzar la avenida.", "Der Bahnhof liegt links, sobald man die Allee überquert."),
    ("A2", "simple", "einfach / schlicht", "Buscamos una solución ____ que no falle nunca.", "Wir suchen eine einfache Lösung, die niemals ausfällt."),
    ("A2", "temprano", "früh", "Me gusta levantarme ____ para aprovechar el silencio.", "Ich stehe gern früh auf, um die Stille zu nutzen."),
    ("B1", "tema", "Thema", "Cambiamos de ____ porque ya resolvimos ese punto.", "Wir wechseln das Thema, weil wir diesen Punkt schon geklärt haben."),
    ("B1", "salvar", "retten / bewahren", "La copia diaria logró ____ todos los datos del proyecto.", "Die tägliche Sicherung konnte alle Projektdaten retten."),
    ("A2", "caliente", "heiß / warm", "Toma la sopa ____ antes de que se enfríe.", "Iss die Suppe warm, bevor sie kalt wird."),
    ("B1", "existe", "existiert / gibt es", "Todavía no ____ una respuesta definitiva para esa pregunta.", "Es existiert noch keine endgültige Antwort auf diese Frage."),
    ("B1", "zona", "Zone / Gebiet / Gegend", "Vivimos en una ____ muy tranquila cerca del parque.", "Wir wohnen in einer sehr ruhigen Gegend nahe dem Park."),
    ("B1", "destino", "Ziel / Reiseziel / Schicksal", "Nuestro próximo ____ de viaje será Valencia.", "Unser nächstes Reiseziel wird Valencia sein."),
    ("B1", "solía", "pflegte zu (Gewohnheit Vergangenheit)", "De joven ____ leer dos horas antes de dormir.", "Als junger Mensch pflegte ich vor dem Schlafen zwei Stunden zu lesen."),
    ("B1", "cliente", "Kunde", "Enviamos el informe actualizado al ____ esta mañana.", "Wir schickten den aktualisierten Bericht heute Morgen an den Kunden."),
    ("A2", "norte", "Norden", "En el ____ de España llueve bastante más que en el sur.", "Im Norden Spaniens regnet es deutlich mehr als im Süden."),
    ("B1", "peligroso", "gefährlich", "Adelantar en esa curva sin visibilidad es muy ____.", "In dieser unübersichtlichen Kurve zu überholen ist sehr gefährlich."),
    ("B1", "excepto", "außer / ausgenommen", "Abren todos los días ____ los lunes por descanso.", "Sie haben jeden Tag geöffnet außer montags wegen Ruhetag."),
    ("B2", "juicio", "Urteil / Gerichtsverfahren / Verstand", "No conviene emitir un ____ sin ver toda la evidencia.", "Man sollte kein Urteil fällen, ohne alle Belege zu sehen."),
    ("B1", "equivocado", "falsch / im Unrecht", "Estaba ____ sobre la fecha; la reunión es el jueves.", "Ich lag mit dem Datum falsch; das Treffen ist am Donnerstag."),
    ("B1", "espalda", "Rücken", "Ajusta la altura de la silla para cuidar la ____.", "Stell die Stuhlhöhe ein, um den Rücken zu schonen."),
    ("B2", "especie", "Art / Spezies / eine Art von", "En ese valle habita una ____ de águila protegida.", "In diesem Tal lebt eine geschützte Adlerart."),
    ("B1", "calma", "Ruhe / Gelassenheit", "Lo mejor es revisar el problema con ____ y método.", "Am besten prüft man das Problem mit Ruhe und System."),
    ("B1", "humano", "menschlich / Mensch", "El error ____ se reduce cuando automatizamos la comprobación.", "Menschliche Fehler sinken, wenn wir die Prüfung automatisieren."),
    ("A2", "planeta", "Planet", "Debemos cuidar el ____ reduciendo el desperdicio de energía.", "Wir müssen auf den Planeten achten, indem wir Energieverschwendung reduzieren."),
    ("B1", "regreso", "Rückkehr", "El vuelo de ____ sale el domingo por la tarde.", "Der Rückflug geht am Sonntagnachmittag."),
    ("A2", "parar", "anhalten / aufhören", "Tenemos que ____ un momento a echar gasolina.", "Wir müssen kurz anhalten, um zu tanken."),
    ("B1", "pista", "Hinweis / Spur / Bahn / Piste", "Dame una ____ más antes de mirar la traducción.", "Gib mir noch einen Hinweis, bevor ich auf die Übersetzung schaue."),
    ("A2", "estrella", "Stern", "Desde la montaña se veía cada ____ con claridad.", "Vom Berg aus sah man jeden Stern ganz klar."),
    ("A2", "enfermo", "krank", "Hoy se quedó en casa porque está un poco ____.", "Heute blieb er zu Hause, weil er ein wenig krank ist."),
    ("A2", "duele", "tut weh", "Me ____ la espalda después de caminar diez kilómetros.", "Mir tut der Rücken weh nach zehn Kilometern Laufen."),
    ("B1", "sueños", "Träume", "Perseguir tus ____ exige constancia todos los días.", "Seinen Träumen zu folgen erfordert jeden Tag Ausdauer."),
    ("B1", "confiar", "vertrauen", "Podemos ____ en el algoritmo si medimos bien el error.", "Wir können dem Algorithmus vertrauen, wenn wir den Fehler sauber messen."),
    ("B1", "nivel", "Niveau / Ebene / Level", "Con este ritmo subirás de ____ mucho más rápido.", "Mit diesem Tempo wirst du viel schneller ein höheres Niveau erreichen."),
    ("A2", "zapatos", "Schuhe", "Compré unos ____ cómodos para caminar por la ciudad.", "Ich habe bequeme Schuhe zum Laufen durch die Stadt gekauft."),
    ("A2", "próximo", "nächster", "El ____ mes empezamos un tema nuevo en clase.", "Nächsten Monat beginnen wir ein neues Thema im Unterricht."),
    ("A2", "arte", "Kunst", "El museo de ____ contemporáneo abre hasta las nueve.", "Das Museum für zeitgenössische Kunst hat bis neun geöffnet."),
    ("A2", "sur", "Süden", "En el ____ hace calor casi todo el año.", "Im Süden ist es fast das ganze Jahr über warm."),
    ("B1", "culpable", "schuldig", "Se sintió ____ por haber llegado tarde a la cita.", "Er fühlte sich schuldig, weil er zu spät zum Termin gekommen war."),
    ("A2", "diferentes", "verschiedene / unterschiedliche", "Probamos tres enfoques ____ antes de elegir el mejor.", "Wir testeten drei verschiedene Ansätze, bevor wir den besten wählten."),
    ("B1", "reglas", "Regeln", "Si entiendes las ____ básicas, el resto sale solo.", "Wenn du die Grundregeln verstehst, kommt der Rest von allein."),
    ("B1", "obra", "Werk / Theaterstück / Baustelle", "La ____ de teatro dura noventa minutos sin descanso.", "Das Theaterstück dauert neunzig Minuten ohne Pause."),
    ("B1", "molesta", "stört / lästig", "¿Te ____ si dejo la ventana abierta mientras trabajamos?", "Stört es dich, wenn ich das Fenster beim Arbeiten offen lasse?"),
]


def norm_es(s: str) -> str:
    return re.sub(r"[^\wáéíóúüñÁÉÍÓÚÜÑ]+", " ", s.strip().lower()).strip()


def reconstruct_spanish(target: str, sent: str) -> str:
    if sent.startswith("Spanisch für „"):
        return target.strip()
    if "____" in sent:
        return sent.replace("____", target.strip(), 1)
    return target.strip()


def slugify(s: str) -> str:
    ascii_ish = (
        s.lower()
        .replace("á", "a")
        .replace("é", "e")
        .replace("í", "i")
        .replace("ó", "o")
        .replace("ú", "u")
        .replace("ü", "u")
        .replace("ñ", "n")
    )
    return re.sub(r"[^a-z0-9]+", "_", ascii_ish).strip("_")


def insert_deck(
    conn: sqlite3.Connection,
    seen_slugs: set[str],
    seen_full_es: set[str],
    items: list[tuple[str, str, str, str, str]],
    category: str,
    prefix: str,
    now_ts: float,
) -> tuple[int, int]:
    added = 0
    skipped = 0
    for idx, (cefr, target, hint, sentence, translation) in enumerate(items):
        target = target.strip()
        sentence = sentence.strip()
        hint = hint.strip()
        translation = translation.strip()
        if not target or len(target) > 40 or sentence.count("____") != 1 or not hint or not translation:
            skipped += 1
            continue

        full_norm = norm_es(sentence.replace("____", target, 1))
        if full_norm in seen_full_es:
            skipped += 1
            continue

        slug = f"{prefix}_{idx:03d}_{slugify(target)}"
        if slug in seen_slugs:
            skipped += 1
            continue

        seen_slugs.add(slug)
        seen_full_es.add(full_norm)
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO concepts
            (slug, category, cefr, target, hint, prompt_goal, fsrs_json, due_ts, default_sentence, default_translation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                slug,
                category,
                cefr,
                target,
                hint,
                f"{category}: {target}",
                json.dumps(Card().to_dict()),
                now_ts,
                sentence,
                translation,
            ),
        )
        added += cur.rowcount
    return added, skipped


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    existing = conn.execute("SELECT slug, target, default_sentence FROM concepts").fetchall()
    seen_slugs = {r["slug"] for r in existing}
    seen_full_es = {
        norm_es(reconstruct_spanish(r["target"], r["default_sentence"] or ""))
        for r in existing
    }
    before_total = len(existing)
    now_ts = datetime.now(timezone.utc).timestamp()

    chunks_added, chunks_skipped = insert_deck(
        conn, seen_slugs, seen_full_es, CHUNK_CARDS, "Satzbausteine (Chunks)", "chunk", now_ts
    )
    freq_added, freq_skipped = insert_deck(
        conn, seen_slugs, seen_full_es, TOP1000_CARDS, "Top-1000 Kernwortschatz", "freq", now_ts
    )

    conn.commit()
    after_total = conn.execute("SELECT COUNT(*) FROM concepts").fetchone()[0]
    learned = conn.execute("SELECT COUNT(*) FROM concepts WHERE reps > 0").fetchone()[0]
    revs = conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
    conn.close()

    print(
        f"Before: {before_total} | Chunks: +{chunks_added} (skipped {chunks_skipped}) | "
        f"Top-1000: +{freq_added} (skipped {freq_skipped}) | After TOTAL: {after_total}"
    )
    print(f"FSRS preserved: {learned} learned cards, {revs} reviews")


if __name__ == "__main__":
    main()
