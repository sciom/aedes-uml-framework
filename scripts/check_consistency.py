"""Lexical consistency check of the UML sources: python3 check_consistency.py [directory]

1. every identifier in a guard, condition, entry/do action or combined fragment, and every
   operation called in the state machine, activity and sequence diagrams, is declared in the class diagram;
2. every lifeline is a class, and every message is an operation of its receiver (own or inherited);
3. every state that is a source of a transition is also a target;
4. activity and sequence diagrams process the stages in the same order.
The check is lexical: it does not show that the diagrams mean the same or are biologically correct.
Exit status: 0 = consistent, 1 = at least one problem."""
import re, sys
from pathlib import Path

D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "plantuml"
src = {k: (D / f"Aedes{k}.puml").read_text() for k in ("ClassDiagram", "StateMachine", "ActivityDiagram", "SequenceDiagram")}
WORDS = {"AND", "OR", "NOT", "true", "false"}
DRIVERS = {"temp", "photoperiod"}  # values passed to operations as parameters

attrs, ops, enums = {}, {}, set()
for kind, name, body in re.findall(r"^(?:abstract )?(class|enum) (\w+) \{\n(.*?)^\}", src["ClassDiagram"], re.S | re.M):
    attrs[name] = set(re.findall(r"^\s*- (\w+):", body, re.M))
    ops[name] = set(re.findall(r"^\s*\+ (\w+)\(", body, re.M))
    if kind == "enum": enums |= set(re.findall(r"^\s*(\w+)\s*$", body, re.M))
parent = {c: p for p, c in re.findall(r"^(\w+) <\|-- (\w+)", src["ClassDiagram"], re.M)}
params = set(re.findall(r"[(,]\s*(\w+):", src["ClassDiagram"]))
all_ops = set().union(*ops.values())
known = set().union(*attrs.values()) | all_ops | enums | WORDS | DRIVERS
problems, n = [], dict(identifiers=0, operations=0, messages=0)

def expression(where, text):
    for i in re.findall(r"[A-Za-z_]\w*", text.replace(r"\n", " ")):
        n["identifiers"] += 1
        if i not in known: problems.append(f"{where}: '{i}' is not declared")
def calls(where, text):
    for i, args in re.findall(r"(\w+)\(([^()]*)\)", text):
        if i in set().union(*attrs.values()): continue  # indexed attribute
        n["operations"] += 1
        if i not in all_ops: problems.append(f"{where}: operation '{i}' is not declared")
def has(cls, op):
    while cls:
        if op in ops.get(cls, ()): return True
        cls = parent.get(cls)
    return False

s = src["StateMachine"]
for g in re.findall(r"\[([^\]*]+)\]", s): expression("state machine", g)
for a in re.findall(r"(?:entry|do) / (\w+)(?!\w*\()", s):
    if a not in all_ops: expression("state machine", a)
calls("state machine", re.sub(r"\[[^\]]*\]", "", s))
edges = re.findall(r"^\s*(\S+) --> (\S+)", s, re.M)
for state in {a for a, _ in edges} - {b for _, b in edges} - {"[*]"}: problems.append(f"state machine: '{state}' is never entered")

a = src["ActivityDiagram"]
for c in re.findall(r"if \((.*?)\?\) then", a): expression("activity", c); calls("activity", c)

q = src["SequenceDiagram"]
life = {alias: cls for cls, alias in re.findall(r"^participant (\w+) as (\w+)", q, re.M)}
problems += [f"sequence: lifeline '{c}' is not a class" for c in life.values() if c not in ops]
for c in re.findall(r"^\s*(?:alt|else|opt|loop) (.+)", q, re.M): expression("sequence", c)
for to, op, args in re.findall(r"^\s*(?:\w+|\[)\s?-> (\w+) : (\w+)\((.*?)\)", q, re.M):
    n["messages"] += 1
    if not has(life.get(to), op): problems.append(f"sequence: {life.get(to)} has no operation '{op}'")
    for x in re.findall(r"\w+", args):
        if x not in known | params: problems.append(f"sequence: argument '{x}' is not declared")
other = [l for l in re.findall(r"^\s*(?:\w+|\[)\s?-> .*", q, re.M) if not re.search(r": \w+\(.*\)$", l)]
problems += [f"sequence: message is not an operation call: {l.strip()}" for l in other]

order_a = [x for x in re.findall(r"=== (\w+) Dynamics", a)]
order_q = [x for x in re.findall(r"== (\w+) Stage", q)]
if order_a != order_q: problems.append(f"stage order differs: {order_a} / {order_q}")

print("\n".join(sorted(set(problems))) or "Consistent.")
print("checked:", n, "distinct problems:", len(set(problems)))
sys.exit(bool(problems))
