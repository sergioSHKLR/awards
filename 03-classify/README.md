# 03-classify

Tag each ribbon with its pattern category: horizontal, vertical, diagonal,
irregular, framed, or devices. Output a classification JSON.

For future suspension-drape work, keep ribbon pattern classification separate
from medal-blank geometry. The drape uses the ribbon design; the medal blank
uses a shape template. Crosses, stars, hearts/shields, and special suspensions
must remain explicit geometry exceptions rather than being forced into a
nearest generic template. Do not drop awards through a name-only `medal` filter.
