"""What the site's page builders share."""

import html


def esc(value):
    return html.escape(str(value), quote=True)


def link(url, text):
    return f'<a href="{esc(url)}">{text}</a>'


def num(n):
    return f"{n:,}"


def listed(names):
    *most, last = names
    return f"{', '.join(most)} and {last}" if most else last


def need(counts, key, where):
    """counts[key], or an error that names what results.json lacks."""
    if key not in counts:
        raise ValueError(f"{where} in results.json has nothing for {key}")
    return counts[key]
