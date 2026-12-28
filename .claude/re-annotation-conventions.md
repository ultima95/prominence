# RE Annotation Conventions

Every file recovered from binary decompile must carry this header:

```python
# module: prominence.core.memory.example
# RE source: runtime.dll, module init VA 0x181...
# Confidence: [C] class name, all method names, all constants; [I] method bodies
```

## Confidence tags

| Tag | Meaning | Rule |
|---|---|---|
| `[C]` | Confirmed from Ghidra decompile, binary strings, or annotated output | **Never change without new RE evidence** |
| `[I]` | Inferred — best guess from context, call patterns, or partial decompile | May be improved; mark improvements as `[C]` only with evidence |
| `[C/S]` | Confirmed from string pool (not full decompile) | High confidence on names, lower on exact values |

## Inline annotation

```python
class Foo:  # line 24 [C]       ← line number from binary + confidence
    x: int = 0                  # [C] field name confirmed; default [I]
    y: str = ''                 # [I]

def bar(self, a: int) -> bool:  # line 31 [C]; body 0x181... [C]
    return True  # [I]          ← body is stub
```

## Adding new decompiled code

1. Add `# RE source:` and `# Confidence:` header
2. Mark every class, method, field, constant with `[C]` or `[I]` inline
3. For confirmed body: add `# body 0x<VA> [C]` on the def line
4. For stub body: comment `# [I]` or raise `NotImplementedError`
5. Never silently change a `[C]` value — add a comment if you must override

## Finding RE sources

- `Prominence-re/ghidra_project/prominence.gpr` — Ghidra 12.2 project
- `Prominence-re/extracted/` — static text extracts from previous sessions
- `Prominence-re/rea_evidence_new/` — REA JSON evidence bundles
- `Prominence-re/cli_out/` — annotated C output from decompiler
- `Prominence-re/READ_CODE.md` — full RE workflow guide
