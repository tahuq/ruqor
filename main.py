"""Central dir checks for archives (python, single file, no dependencies)"""
import sys

MAX_RATIO = 100


def parse_entry(item):
    parts = item.split()
    if len(parts) != 3:
        return None
    try:
        return parts[0], int(parts[1]), int(parts[2])
    except ValueError:
        return None


def is_unsafe(name):
    parts = name.replace("\\", "/").split("/")
    return ".." in parts or name.startswith(("/", "\\"))


def check(items):
    findings = []
    first_seen = {}
    for idx, item in enumerate(items, 1):
        entry = parse_entry(item)
        if entry is None:
            findings.append((idx, item, "format", "expected: name size compressed_size"))
            continue
        name, size, packed = entry
        if is_unsafe(name):
            findings.append((idx, item, "zip-slip", "entry would be written outside the target directory"))
        if packed > 0 and size / packed > MAX_RATIO:
            findings.append((idx, item, "bomb", f"expands {size // packed}x, limit is {MAX_RATIO}x"))
        if name in first_seen:
            findings.append((idx, item, "duplicate", f"name already listed at central directory entry {first_seen[name]}"))
        else:
            first_seen[name] = idx
    return findings


def read_items(text: str) -> list[str]:
    items = []
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith(('#',)):
            items.append(line)
    return items


def run(args: list[str]) -> int:
    path = None
    from_stdin = False
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in ("--from-stdin", "-"):
            from_stdin = True
        elif arg.startswith("-"):
            print(f"ruqor: unknown option {arg}", file=sys.stderr)
            return 2
        else:
            path = arg
        i += 1
    try:
        if from_stdin:
            text = sys.stdin.read()
        elif path is not None:
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
        else:
            print("ruqor: give a file or --from-stdin", file=sys.stderr)
            return 2
    except (OSError, UnicodeDecodeError) as exc:
        print(f"ruqor: cannot read input: {exc}", file=sys.stderr)
        return 2
    items = read_items(text)
    findings = check(items)
    findings.sort(key=lambda f: (f[0], f[2]))
    if findings:
        for idx, value, kind, message in findings:
            print(f"ruqor: member {idx}: [{kind}] {message} ({value})")
    else:
        print(f"ruqor: {len(items)} members ok")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1:]))
