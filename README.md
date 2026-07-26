# wordfreq-cli

Counts word frequencies across text files and prints the top N rows. Ties keep the order in which words first appeared in the input, so repeated runs over the same files always produce the same table.

Source: https://github.com/truckie47/wordfreq-cli

## Quick start

```sh
python wordfreq.py notes/*.txt --top 20
```

A console script is available after a local install:

```sh
pip install .
wordfreq notes/*.txt --top 5
```

## Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `--top N` | `20` | Rows to print. Values below 1 are rejected. |
| `--min-length N` | `1` | Drop tokens shorter than N characters. |
| `--case-sensitive` | off | Keep original casing instead of folding to lowercase. |
| `--json` | off | Print a compact JSON document instead of the table. |

Positional arguments accept plain files, directories (searched recursively for `*.txt`) and shell or Python glob patterns.

## Sample input and output

`notes/hosts.txt`:

```text
Host web1
  HostName web1.internal
Host db1
  HostName db1.internal
```

```sh
$ python wordfreq.py notes/hosts.txt --top 4
word      count  share
host          2   20.0%
web1          2   20.0%
hostname      2   20.0%
internal      2   20.0%
```

Every word appears twice here, so the rows follow first-seen order: `host`, `web1`, `hostname`, `internal`. Dotted host names are split on the dots because tokens are letters, digits, underscores and apostrophes.

## JSON output

```sh
$ python wordfreq.py notes/hosts.txt --top 1 --json
{"total_words": 10, "unique_words": 5, "results": [{"word": "host", "count": 2, "share": 0.2}]}
```

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Rows were printed. |
| `2` | Invalid flag value, or no input file matched. |

## Tests

```sh
python -m unittest discover -s tests -v
```
