"""Feed a JSON Lines log and a large array through the parsers in small chunks."""
import json
import random

from jsonstream import JSONStreamParser, parse_array_stream

rng = random.Random(4)
records = [
    {"id": i, "level": rng.choice(["info", "warn", "error"]), "latency_ms": rng.randint(1, 900),
     "path": rng.choice(["/search", "/index", "/health"]), "note": 'quote " and brace } inside'}
    for i in range(200)
]
lines = "".join(json.dumps(record) + "\n" for record in records)

parser = JSONStreamParser()
seen = 0
largest_buffer = 0
chunk = 37
for start in range(0, len(lines), chunk):
    values = parser.feed(lines[start:start + chunk])
    seen += len(values)
    largest_buffer = max(largest_buffer, len(parser.buffer))
parser.close()

print(f"json lines: {len(lines)} chars fed in {chunk}-char chunks")
print(f"values parsed: {seen}, matches whole-text json: {seen == len(records)}")
print(f"largest held-back buffer: {largest_buffer} chars")
print(f"errors: {sum(1 for r in records if r['level'] == 'error')}")

# one big top-level array, elements handed over as they complete
batch = [{"row": i, "payload": {"nested": [i, i * 2], "text": "x" * 40}} for i in range(50)]
encoded = json.dumps(batch)
stream = parse_array_stream(encoded[i:i + 101] for i in range(0, len(encoded), 101))
arrived = []
per_chunk = []
for element in stream:
    arrived.append(element)
    per_chunk.append(len(arrived))

print()
print(f"array of {len(batch)} objects, {len(encoded)} chars fed in 101-char chunks")
print(f"elements emitted: {len(arrived)}, all equal to the source: {arrived == batch}")
print(f"running count after chunks 1, 5, 10, 20: {[per_chunk[i] for i in (0, 4, 9, 19)]}")

try:
    list(parse_array_stream(['[{"a": 1}, {"b": ']))
except ValueError as exc:
    print(f"truncated stream raises: {type(exc).__name__}: {exc}")
