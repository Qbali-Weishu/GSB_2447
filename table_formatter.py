from typing import List, Any


def create_table(
    headers: List[str],
    rows: List[List[Any]],
    title: str = None,
    align: List[str] = None
) -> str:
    if not headers:
        return ""
    
    if align is None:
        align = ['<'] * len(headers)
    
    col_widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            if i < len(col_widths):
                col_widths[i] = max(col_widths[i], len(str(cell)))
    
    top_border = "┌" + "┬".join("─" * (w + 2) for w in col_widths) + "┐"
    header_separator = "├" + "┼".join("─" * (w + 2) for w in col_widths) + "┤"
    bottom_border = "└" + "┴".join("─" * (w + 2) for w in col_widths) + "┘"
    
    def format_row(cells):
        formatted = []
        for i, (cell, w, a) in enumerate(zip(cells, col_widths, align)):
            cell_str = str(cell)
            if a == '>':
                formatted.append(f" {cell_str:>{w}} ")
            elif a == '^':
                formatted.append(f" {cell_str:^{w}} ")
            else:
                formatted.append(f" {cell_str:<{w}} ")
        return "│" + "│".join(formatted) + "│"
    
    lines = []
    if title:
        lines.append(title)
    lines.append(top_border)
    lines.append(format_row(headers))
    lines.append(header_separator)
    for row in rows:
        padded_row = row + [''] * (len(headers) - len(row))
        lines.append(format_row(padded_row))
    lines.append(bottom_border)
    
    return "\n".join(lines)


def create_markdown_table(
    headers: List[str],
    rows: List[List[Any]],
    align: List[str] = None
) -> str:
    if not headers:
        return ""
    
    if align is None:
        align = ['<'] * len(headers)
    
    lines = []
    lines.append("| " + " | ".join(str(h) for h in headers) + " |")
    
    separator = []
    for a in align:
        if a == '>':
            separator.append("---:")
        elif a == '^':
            separator.append(":---:")
        else:
            separator.append(":---")
    lines.append("| " + " | ".join(separator) + " |")
    
    for row in rows:
        padded_row = row + [''] * (len(headers) - len(row))
        lines.append("| " + " | ".join(str(c) for c in padded_row) + " |")
    
    return "\n".join(lines)


def create_csv(
    headers: List[str],
    rows: List[List[Any]]
) -> str:
    if not headers:
        return ""
    
    def escape_csv(value):
        s = str(value)
        if ',' in s or '"' in s or '\n' in s:
            s = '"' + s.replace('"', '""') + '"'
        return s
    
    lines = []
    lines.append(",".join(escape_csv(h) for h in headers))
    for row in rows:
        padded_row = row + [''] * (len(headers) - len(row))
        lines.append(",".join(escape_csv(c) for c in padded_row))
    
    return "\n".join(lines)
