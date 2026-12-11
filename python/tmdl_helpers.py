def ind(text, n):
    return "\n".join(("\t" * n + line) if line.strip() else "" for line in text.strip("\n").split("\n"))


def col(name, dtype, fmt=None, summarize="none", source=None, expr=None, sort_by=None, hidden=False):
    q = f"'{name}'" if " " in name else name
    head = f"\tcolumn {q}" + (f" = {expr}" if expr else "")
    lines = [head, f"\t\tdataType: {dtype}"]
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    if hidden:
        lines.append("\t\tisHidden")
    lines += [f"\t\tlineageTag: {u()}", f"\t\tsummarizeBy: {summarize}"]
    if not expr:
        lines.append(f"\t\tsourceColumn: {source or name}")
    if sort_by:
        lines.append(f"\t\tsortByColumn: '{sort_by}'" if " " in sort_by else f"\t\tsortByColumn: {sort_by}")
    lines.append("\n\t\tannotation SummarizationSetBy = Automatic\n")
    return "\n".join(lines)


def measure(name, expr, fmt, folder):
    q = f"'{name}'" if " " in name or "%" in name else name
    body = expr.strip()
    if "\n" in body:
        first = f"\tmeasure {q} =\n" + ind(body, 3)
    else:
        first = f"\tmeasure {q} = {body}"
    fmt_line = f"\t\tformatString: {fmt}\n" if fmt else ""
    return f"{first}\n{fmt_line}\t\tdisplayFolder: {folder}\n\t\tlineageTag: {u()}\n"


def table(name, cols, m, measures=(), hidden=False):
    q = f"'{name}'" if " " in name else name
    out = [f"table {q}", f"\tlineageTag: {u()}"] + (["\tisHidden"] if hidden else []) + [""]
    out += list(measures)
    out += cols
    out.append(f"\tpartition {q} = m\n\t\tmode: import\n\t\tsource =\n" + ind(m, 4) + "\n")
    out.append("\tannotation PBI_ResultType = Table\n")
    (DEF / "tables" / f"{name}.tmdl").write_text("\n".join(out))


CSV = lambda f, cols, enc=65001: (  # noqa: E731
    f'Source = Csv.Document(File.Contents(DataFolder & "{f}"), [Delimiter = ",", Columns = {cols}, Encoding = {enc}, QuoteStyle = QuoteStyle.Csv]),\n'
    '    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),')

