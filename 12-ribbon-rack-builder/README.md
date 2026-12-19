# 12-ribbon-rack-builder

The web UI. Consumes the final ribbons and awards data. Do not generate ribbons here.

Future work may add verified foreign-award candidates and medal suspension
drapes. Keep the candidate registry separate from production award data until
its sources and applicable authorization are checked. Build drapes from two
independent inputs: a verified ribbon recipe and a suitable medal-blank shape.
The six supplied blanks cover common cases, not every medal silhouette; use
explicit exceptions rather than broad string filters or forced shape matches.
