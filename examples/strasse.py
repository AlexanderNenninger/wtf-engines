from wtf import spark

t = "(SELECT s COLLATE de_AI AS s FROM VALUES ('Straße'), ('Strasse') t(s))"
spark(f"SELECT a.s, b.s, a.s = b.s FROM {t} a JOIN {t} b ON a.s = b.s ORDER BY ALL")
spark(f"SELECT count(DISTINCT s) FROM {t}")
