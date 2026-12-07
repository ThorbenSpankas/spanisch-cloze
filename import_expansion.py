#!/usr/bin/env python3
"""
Add curated Haushalt & Privatleben, Madrid Smalltalk, Business & Verhandlung,
and C1-Grammatik Cloze cards to spanisch_fsrs.db.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fsrs import Card

DB_PATH = Path("/home/ts/Projects/spanisch_trainer/spanisch_fsrs.db")

EXPANSION_CARDS: list[tuple[str, str, str, str, str]] = [
    # --- Haushalt & Privatleben ---
    ("Haushalt & Alltag", "B1", "enchufe", "Steckdose", "¿Sabes si hay un ____ libre cerca de la mesa para cargar el portátil?"),
    ("Haushalt & Alltag", "B1", "lavavajillas", "Spülmaschine", "Antes de acostarme siempre pongo el ____ para tener la cocina limpia."),
    ("Haushalt & Alltag", "B1", "mudanza", "Umzug", "La ____ al piso nuevo fue agotadora, pero ahora tenemos mucha más luz."),
    ("Haushalt & Alltag", "B1", "vecinos", "Nachbarn", "Por suerte nuestros ____ son muy tranquilos y casi no hacen ruido."),
    ("Haushalt & Alltag", "B1", "calefacción", "Heizung", "En enero en Madrid hace falta encender la ____ por la noche."),
    ("Haushalt & Alltag", "B1", "persiana", "Rollladen", "Baja un poco la ____ porque entra demasiado sol en la pantalla."),
    ("Haushalt & Alltag", "B1", "basura", "Müll", "Bajo un momento a tirar la ____ antes de que pase el camión."),
    ("Haushalt & Alltag", "B1", "receta", "Rezept (Kochen / Arzt)", "Me encantó la tortilla, ¿me pasas la ____ para probarla en casa?"),
    ("Haushalt & Alltag", "B1", "cita", "Termin (z.B. Arzt/Amt)", "Tuve que pedir ____ previa para renovar el certificado digital."),
    ("Haushalt & Alltag", "B2", "avería", "Defekt / Störung", "Llamamos al técnico por una ____ en la caldera de agua caliente."),
    ("Haushalt & Alltag", "B1", "llaves", "Schlüssel", "Siempre compruebo si llevo las ____ antes de cerrar la puerta."),
    ("Haushalt & Alltag", "B1", "compra", "Einkauf", "Vamos al mercado a hacer la ____ de la semana con fruta fresca."),

    # --- Madrid & Smalltalk ---
    ("Smalltalk & Madrid", "B1", "quedar", "sich verabreden", "¿Te apetece ____ esta tarde a tomar algo por Chamberí?"),
    ("Smalltalk & Madrid", "B2", "sobremesa", "gemütliches Zusammensitzen nach dem Essen", "Lo mejor de comer con amigos en España es la larga ____ con café."),
    ("Smalltalk & Madrid", "B1", "cae", "sympathisch sein (caer bien)", "Tu compañero nuevo me ____ muy bien, es súper cercano."),
    ("Smalltalk & Madrid", "B1", "pasarlo", "Spaß haben (pasarlo bien)", "Espero que vayáis a ____ genial este fin de semana en la sierra."),
    ("Smalltalk & Madrid", "B2", "merece", "sich lohnen (merecer la pena)", "Ese restaurante pequeño ____ mucho la pena aunque haya que esperar."),
    ("Smalltalk & Madrid", "B1", "cuenta", "Rechnung (Restaurant)", "Perdone, cuando pueda, ¿nos trae la ____, por favor?"),
    ("Smalltalk & Madrid", "B2", "agobies", "sich stressen (no te agobies)", "No te ____ con el tráfico, llegamos cuando lleguemos."),
    ("Smalltalk & Madrid", "B2", "suena", "bekannt vorkommen (sonar)", "Ese nombre me ____ muchísimo, pero ahora mismo no caigo quién es."),
    ("Smalltalk & Madrid", "B2", "echamos", "vermissen (echar de menos)", "Cuando viajamos mucho, siempre ____ de menos la comida de casa."),
    ("Smalltalk & Madrid", "B1", "tal", "Wie geht's? (¿Qué tal?)", "¡Hola! ¿Qué ____ te fue la semana con el proyecto nuevo?"),

    # --- Business & E-Mail ---
    ("Business & E-Mail", "B2", "adjunto", "anbei / ich füge bei", "Te ____ el informe actualizado con las cifras del último trimestre."),
    ("Business & E-Mail", "B2", "seguimiento", "Follow-up / Nachverfolgung", "Hacemos una llamada de ____ el jueves para revisar los avances."),
    ("Business & E-Mail", "B2", "aplazar", "verschieben (Termin)", "Si no te importa, tendremos que ____ la reunión media hora."),
    ("Business & E-Mail", "B2", "proveedor", "Anbieter / Lieferant", "Estamos comparando ofertas para elegir el mejor ____ de datos."),
    ("Business & E-Mail", "B2", "alcance", "Umfang / Scope", "Antes de firmar conviene definir con precisión el ____ del contrato."),
    ("Business & E-Mail", "B2", "disponibilidad", "Verfügbarkeit", "Indícame tu ____ para la próxima semana y bloqueo el hueco."),
    ("Business & E-Mail", "B2", "rentable", "profitabel / rentabel", "A largo plazo esta solución resulta mucho más ____ que la anterior."),
    ("Business & E-Mail", "B2", "compromiso", "Zusage / Verpflichtung", "Agradezco vuestro ____ para entregar los resultados a tiempo."),
    ("Business & E-Mail", "B2", "criterio", "Kriterium / Einschätzung", "En mi ____, deberíamos priorizar la estabilidad antes que añadir funciones."),
    ("Business & E-Mail", "B2", "conviene", "es ist ratsam / sinnvoll", "Para evitar malentendidos, ____ dejar todos los puntos por escrito."),

    # --- C1 Grammatik: Imperfecto & Pluscuamperfecto de Subjuntivo ---
    ("C1 Grammatik", "C1", "tuviera", "tener – Imp. Subjuntivo (si ___)", "Si ____ más tiempo libre esta semana, me escaparía dos días a la costa."),
    ("C1 Grammatik", "C1", "pudiera", "poder – Imp. Subjuntivo (ojalá ___)", "Ojalá ____ hablar español con la misma soltura que en alemán."),
    ("C1 Grammatik", "C1", "hubiera", "haber – Pluscuamperfecto Subj. (si ___ sabido)", "Si ____ sabido que llovía tanto, habría traído otra chaqueta."),
    ("C1 Grammatik", "C1", "fuera", "ser – Imp. Subjuntivo (como si ___)", "Hablaba del mercado como si ____ imposible que hubiera una caída."),
    ("C1 Grammatik", "C1", "supiera", "saber – Imp. Subjuntivo (si ___)", "Si yo ____ exactamente cuándo llega el crash, no necesitaría cobertura."),
    ("C1 Grammatik", "C1", "haya", "haber – Pret. Perf. Subjuntivo", "Me alegra mucho que el experimento ____ salido bien a la primera."),
    ("C1 Grammatik", "C1", "hubiese", "haber – Pluscuamperfecto Subj. (Variante)", "Aunque me lo ____ advertido antes, probablemente habría probado igual."),

    # --- C1 Grammatik: Perífrasis verbales ---
    ("C1 Grammatik", "C1", "llevo", "seit X Zeit tun (llevar + gerundio)", "Ya ____ tres años viviendo en Madrid y cada día me gusta más."),
    ("C1 Grammatik", "C1", "acabo", "gerade eben (acabar de + inf.)", "____ de terminar el análisis y los números cuadran perfectamente."),
    ("C1 Grammatik", "C1", "dejó", "aufhören zu (dejar de + inf.)", "En cuanto optimizamos la caché, el servidor ____ de quedarse colgado."),
    ("C1 Grammatik", "C1", "vuelve", "wieder tun (volver a + inf.)", "Si el modelo ____ a fallar en la validación, revisamos los datos."),
    ("C1 Grammatik", "C1", "sigue", "weiterhin tun (seguir + gerundio)", "A pesar del ruido, la estrategia ____ funcionando de forma estable."),

    # --- C1 Grammatik: Konnektoren & Pasiva refleja ---
    ("C1 Grammatik", "C1", "pesar", "trotzdem / obwohl (a ___ de que)", "A ____ de que el mercado estaba nervioso, mantuvimos la disciplina."),
    ("C1 Grammatik", "C1", "cuando", "vorausgesetzt dass (siempre y ___)", "Aceptamos el proyecto siempre y ____ los plazos sean realistas."),
    ("C1 Grammatik", "C1", "obstante", "nichtsdestotrotz (no ___)", "Los datos iniciales son prometedores; no ____, falta la prueba fuera de muestra."),
    ("C1 Grammatik", "C1", "puesto", "da / weil (___ que)", "Cancelamos la reunión ____ que todos los puntos ya están resueltos."),
    ("C1 Grammatik", "C1", "cuanto", "sobald (en ___)", "En ____ reciba la confirmación del banco, te envío el justificante."),
    ("C1 Grammatik", "C1", "requiere", "Pasiva refleja (se ___)", "Para acceder a esa plataforma se ____ autenticación en dos pasos."),
]


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    now_ts = datetime.now(timezone.utc).timestamp()
    added = 0
    for idx, (cat, cefr, target, hint, sent) in enumerate(EXPANSION_CARDS):
        slug = f"exp_{idx:02d}_{target.lower()}"
        card = Card()
        cur = conn.execute(
            """
            INSERT OR IGNORE INTO concepts
            (slug, category, cefr, target, hint, prompt_goal, fsrs_json, due_ts, default_sentence, default_translation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (slug, cat, cefr, target, hint, f"{cat}: {target}", json.dumps(card.to_dict()), now_ts, sent, hint),
        )
        added += cur.rowcount
    conn.commit()
    total = conn.execute("SELECT COUNT(*) FROM concepts").fetchone()[0]
    conn.close()
    print(f"Added +{added} expansion cards | TOTAL concepts: {total}")


if __name__ == "__main__":
    main()
