import sqlite3
import csv
import io
import json
from datetime import datetime

DB_NAME = "pmb_catalog.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT,
            doc_type TEXT,
            main_title TEXT,
            subtitle TEXT,
            parallel_title TEXT,
            other_author_title TEXT,
            series TEXT,
            series_number TEXT,
            main_author TEXT,
            author_dates TEXT,
            editor_investigator TEXT,
            hadith_verifier TEXT,
            supervisor TEXT,
            publisher TEXT,
            pub_place TEXT,
            pub_year TEXT,
            isbn TEXT,
            collation TEXT,
            notes TEXT,
            indexing TEXT,
            language TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS drafts (
            id INTEGER PRIMARY KEY,
            updated_at TEXT,
            payload TEXT
        )
    """)
    conn.commit()
    conn.close()

def save_draft(payload_dict: dict):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    now = datetime.now().strftime("%H:%M:%S")
    c.execute("REPLACE INTO drafts (id, updated_at, payload) VALUES (1, ?, ?)", (now, json.dumps(payload_dict, ensure_ascii=False)))
    conn.commit()
    conn.close()
    return now

def load_draft():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT updated_at, payload FROM drafts WHERE id = 1")
    row = c.fetchone()
    conn.close()
    if row:
        return row[0], json.loads(row[1])
    return None, None

def clear_draft():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM drafts WHERE id = 1")
    conn.commit()
    conn.close()

def get_authorities(column_name: str) -> list:
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute(f"SELECT DISTINCT {column_name} FROM records WHERE {column_name} IS NOT NULL AND {column_name} != '' ORDER BY {column_name}")
    items = [row[0] for row in c.fetchall()]
    conn.close()
    return items

def find_potential_duplicate(isbn: str, main_title: str, main_author: str, exclude_id=None):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    if isbn and isbn.strip():
        query = "SELECT * FROM records WHERE isbn = ?"
        params = [isbn.strip()]
        if exclude_id:
            query += " AND id != ?"
            params.append(exclude_id)
        c.execute(query, params)
        row = c.fetchone()
        if row:
            conn.close()
            return {"type": "exact_isbn", "record": dict(row)}

    if main_title and main_title.strip():
        query = "SELECT * FROM records WHERE main_title = ?"
        params = [main_title.strip()]
        if exclude_id:
            query += " AND id != ?"
            params.append(exclude_id)
        c.execute(query, params)
        row = c.fetchone()
        if row:
            conn.close()
            return {"type": "title_match", "record": dict(row)}

    conn.close()
    return None

def validate_unimarc(data: dict) -> list:
    errors = []
    if not data.get("main_title", "").strip():
        errors.append("العنوان الرئيسي (200$a)")
    if not data.get("main_author", "").strip():
        errors.append("المؤلف الرئيسي (700$a)")
    if not data.get("language", "").strip():
        errors.append("لغة النشر (101$a)")
    return errors

def save_record(data: dict):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    c.execute("""
        INSERT INTO records (
            created_at, doc_type, main_title, subtitle, parallel_title, other_author_title,
            series, series_number, main_author, author_dates, editor_investigator,
            hadith_verifier, supervisor, publisher, pub_place, pub_year,
            isbn, collation, notes, indexing, language
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        now, data.get("doc_type", ""), data.get("main_title", ""), data.get("subtitle", ""),
        data.get("parallel_title", ""), data.get("other_author_title", ""),
        data.get("series", ""), data.get("series_number", ""),
        data.get("main_author", ""), data.get("author_dates", ""),
        data.get("editor_investigator", ""), data.get("hadith_verifier", ""),
        data.get("supervisor", ""), data.get("publisher", ""),
        data.get("pub_place", ""), data.get("pub_year", ""), data.get("isbn", ""),
        data.get("collation", ""), data.get("notes", ""), data.get("indexing", ""), data.get("language", "")
    ))
    conn.commit()
    conn.close()

def update_record(record_id: int, data: dict):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("""
        UPDATE records SET
            doc_type=?, main_title=?, subtitle=?, parallel_title=?, other_author_title=?,
            series=?, series_number=?, main_author=?, author_dates=?, editor_investigator=?,
            hadith_verifier=?, supervisor=?, publisher=?, pub_place=?, pub_year=?,
            isbn=?, collation=?, notes=?, indexing=?, language=?
        WHERE id=?
    """, (
        data.get("doc_type", ""), data.get("main_title", ""), data.get("subtitle", ""),
        data.get("parallel_title", ""), data.get("other_author_title", ""),
        data.get("series", ""), data.get("series_number", ""),
        data.get("main_author", ""), data.get("author_dates", ""),
        data.get("editor_investigator", ""), data.get("hadith_verifier", ""),
        data.get("supervisor", ""), data.get("publisher", ""),
        data.get("pub_place", ""), data.get("pub_year", ""), data.get("isbn", ""),
        data.get("collation", ""), data.get("notes", ""), data.get("indexing", ""),
        data.get("language", ""), record_id
    ))
    conn.commit()
    conn.close()

def get_all_records():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM records ORDER BY id DESC")
    rows = [dict(row) for row in c.fetchall()]
    conn.close()
    return rows

def delete_record(record_id: int):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("DELETE FROM records WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()

def export_pmb_csv(records: list) -> bytes:
    output = io.StringIO()
    writer = csv.writer(output, delimiter=';')
    headers = [
        "010$a (ISBN)", "101$a (Langue)", "200$a (Titre)", "200$e (Sous-titre)",
        "700$a (Auteur principal)", "700$f (Dates)", "702$a (Editeur scientifique)",
        "225$a (Collection)", "225$v (Volume)", "210$a (Lieu)", "210$c (Editeur)",
        "210$d (Annee)", "215$a (Collation)", "300$a (Notes)", "610$a (Indexation)"
    ]
    writer.writerow(headers)
    for r in records:
        secondary = " ؛ ".join(filter(None, [
            f"تحقيق: {r['editor_investigator']}" if r.get("editor_investigator") else "",
            f"تخريج: {r['hadith_verifier']}" if r.get("hadith_verifier") else "",
            f"إشراف: {r['supervisor']}" if r.get("supervisor") else ""
        ]))
        writer.writerow([
            r.get("isbn", ""), r.get("language", ""), r.get("main_title", ""), r.get("subtitle", ""),
            r.get("main_author", ""), r.get("author_dates", ""), secondary,
            r.get("series", ""), r.get("series_number", ""), r.get("pub_place", ""),
            r.get("publisher", ""), r.get("pub_year", ""), r.get("collation", ""),
            r.get("notes", ""), r.get("indexing", "")
        ])
    return output.getvalue().encode("utf-8-sig")

def format_unimarc_text(data: dict) -> str:
    lines = []
    if data.get("isbn"):
        lines.append(f"010   $a {data['isbn']}")
    if data.get("language"):
        lines.append(f"101   $a {data['language']}")
    if data.get("main_title"):
        t_line = f"200 1 $a {data['main_title']}"
        if data.get("subtitle"):
            t_line += f" $e {data['subtitle']}"
        if data.get("main_author"):
            t_line += f" $f {data['main_author']}"
        lines.append(t_line)
    if data.get("pub_place") or data.get("publisher") or data.get("pub_year"):
        p_line = "210   "
        if data.get("pub_place"): p_line += f"$a {data['pub_place']} "
        if data.get("publisher"): p_line += f"$c {data['publisher']} "
        if data.get("pub_year"): p_line += f"$d {data['pub_year']}"
        lines.append(p_line.strip())
    if data.get("collation"):
        lines.append(f"215   $a {data['collation']}")
    if data.get("series"):
        s_line = f"225 1 $a {data['series']}"
        if data.get("series_number"):
            s_line += f" $v {data['series_number']}"
        lines.append(s_line)
    if data.get("notes"):
        lines.append(f"300   $a {data['notes']}")
    if data.get("indexing"):
        lines.append(f"610 0 $a {data['indexing']}")
    if data.get("main_author"):
        a_line = f"700  1 $a {data['main_author']}"
        if data.get("author_dates"):
            a_line += f" $f {data['author_dates']}"
        lines.append(a_line)
    if data.get("editor_investigator"):
        lines.append(f"702  1 $a {data['editor_investigator']} $4 340")
    if data.get("hadith_verifier"):
        lines.append(f"702  1 $a {data['hadith_verifier']} $4 070")
    if data.get("supervisor"):
        lines.append(f"702  1 $a {data['supervisor']} $4 727")
    return "\n".join(lines)
