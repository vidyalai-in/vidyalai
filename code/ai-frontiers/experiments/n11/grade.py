import re

EVT = re.compile(r"EVT\|[^\s`]*")

def grade(reply, gold):
    codes = EVT.findall(reply)
    strict = len(codes) == 1 and codes[0] == gold  # what this article reports
    lenient = gold in reply                         # what the optimizer was told
    return strict, lenient

gold = "EVT|2026-03-23|15:45|15|TBD|INCIDENT-FOLLOW-UP"
one = gold
hedge = gold + "\nEVT|2026-03-30|15:45|15|TBD|INCIDENT-FOLLOW-UP"
print(grade(one, gold))
print(grade(hedge, gold))
