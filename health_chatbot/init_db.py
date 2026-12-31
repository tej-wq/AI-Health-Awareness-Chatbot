"""Create tables and load the awareness data.   Usage: python init_db.py [--reset]"""
import re, sys
import config, db
from seed_data import DISEASES, MYTHS


def load_schema():
    sql = open("schema.sql", encoding="utf8").read()
    if config.DB_TYPE == "sqlite":
        sql = re.sub(r"(?im)^(CREATE DATABASE|USE) .*?;\s*$", "", sql)
        sql = sql.replace("INT AUTO_INCREMENT PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT")
        sql = sql.replace("ENGINE=InnoDB", "")
        statements = [s.strip() for s in sql.split(";") if s.strip()]
        conn = db.get_conn()
        for s in statements:
            conn.execute(s)
        conn.commit(); conn.close()
    else:
        import mysql.connector
        root = {k: v for k, v in config.MYSQL.items() if k != "database"}
        conn = mysql.connector.connect(**root)
        cur = conn.cursor()
        for s in [x.strip() for x in sql.split(";") if x.strip()]:
            cur.execute(s)
        conn.commit(); conn.close()


def seed(reset=False):
    if reset:
        for t in ["feedback", "chat_logs", "myths", "disease_symptom_map", "symptoms", "diseases"]:
            db.query(f"DELETE FROM {t}", commit=True)
    if db.query("SELECT COUNT(*) AS c FROM diseases")[0]["c"] > 0:
        print("Data already present (use --reset to reload)."); return
    sym_ids = {}
    for d in DISEASES:
        did = db.query(
            "INSERT INTO diseases (name,category,aliases,description,prevention,when_to_see_doctor,season,source) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
            (d["name"], d["category"], d["aliases"], d["description"], d["prevention"],
             d["when_to_see_doctor"], d["season"], d["source"]), commit=True)
        for s in d["symptoms"]:
            if s not in sym_ids:
                sym_ids[s] = db.query("INSERT INTO symptoms (name) VALUES (%s)", (s,), commit=True)
            db.query("INSERT INTO disease_symptom_map (disease_id,symptom_id) VALUES (%s,%s)",
                     (did, sym_ids[s]), commit=True)
    for m, f, s in MYTHS:
        db.query("INSERT INTO myths (myth,fact,source) VALUES (%s,%s,%s)", (m, f, s), commit=True)
    print(f"Loaded {len(DISEASES)} diseases, {len(sym_ids)} symptoms, {len(MYTHS)} myths.")


if __name__ == "__main__":
    load_schema()
    seed("--reset" in sys.argv)
    print("Database ready ->", config.DB_TYPE)
