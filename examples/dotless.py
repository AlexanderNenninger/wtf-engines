from wtf import duckdb, session, spark

query = "SELECT lower('CITY'), lower('CITÉ'), lower('CITÉ') = 'cité'"
Locale = session()._jvm.java.util.Locale
before = Locale.getDefault()
for language in ("en", "tr"):
    Locale.setDefault(Locale.forLanguageTag(language))  # as java -Duser.language=... does
    spark(query, label=language)
Locale.setDefault(before)
duckdb(query)
