from wtf import duckdb, spark

spark("""
    SELECT get_json_object('{"a": null}', '$.a') IS NULL,
           get_json_object('[null]', '$[0]') IS NULL,
           get_json_object('[null]', '$[0]')
""")
duckdb("""SELECT ('{"a": null}'::JSON ->> '$.a') IS NULL, ('[null]'::JSON ->> '$[0]') IS NULL""")
