"""
Assemble la page de résultats : injecte le JSON des résultats dans simulation/page_template.html.

    python3 build_page.py <donnees.json> <sortie/index.html>
"""
import sys

tpl = open(__file__.replace("build_page.py", "page_template.html"), encoding="utf-8").read()
data = open(sys.argv[1], encoding="utf-8").read().replace("</", "<\\/")
open(sys.argv[2], "w", encoding="utf-8").write(tpl.replace("__DATA__", data))
print("page écrite :", sys.argv[2])
