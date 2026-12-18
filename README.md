# json-streaming-parser

Parse JSON that arrives in pieces. One mode handles a stream of concatenated values (JSON Lines, log dumps); the other hands over the elements of one large top-level array as each element completes. Values are cut at their boundaries with a depth counter that knows about strings and escapes, then each complete value goes to the standard `json` module.

## Layout

```
jsonstream/parser.py    JSONStreamParser, ArrayStreamParser, parse_stream, parse_array_stream
tests/test_parser.py    9 tests
demo.py                 the run below
```

## Run it

```
pip install -r requirements.txt
python demo.py
python -m pytest -q
```

## Real output

`python demo.py`:

```
json lines: 21052 chars fed in 37-char chunks
values parsed: 200, matches whole-text json: True
largest held-back buffer: 104 chars
errors: 56

array of 50 objects, 4875 chars fed in 101-char chunks
elements emitted: 50, all equal to the source: True
running count after chunks 1, 5, 10, 20: [1, 5, 10, 20]
truncated stream raises: ValueError: array stream ended before the closing bracket
```

`python -m pytest -q`:

```
.........                                                                [100%]
9 passed in 0.01s
```

## What the numbers say

- 200 JSON Lines records (21,052 characters) fed in 37-character chunks produced 200 values, identical to parsing the whole text at once.
- The largest partial value held back between chunks was 104 characters, so memory tracks the biggest single value, not the stream.
- A 50-element array fed in 101-character chunks emitted elements as they completed: 1 after the first chunk, 5 after five, 10 after ten, 20 after twenty.
- A stream that stops mid-array raises `ValueError` instead of returning a partial result.

## Limits

- Whole values are handed to `json.loads`, so a single 500 MB value still costs 500 MB. This splits a stream, it does not make one value cheap.
- Text only. `bytes` chunks raise `TypeError`; decoding is the caller's job.
- The boundary scanner tracks quotes and escapes but does not validate tokens, so a malformed value surfaces as the `json` module's error when the value closes.
- No comments, no trailing commas, no `NaN`: this reads JSON, not a lenient variant of it.
- `ArrayStreamParser` expects exactly one top-level array and nothing after it.
