"""The bits of HTML that the site's page builders share."""

import html


def esc(value):
    return html.escape(str(value), quote=True)


def link(url, text):
    return f'<a href="{esc(url)}">{text}</a>'


def num(n):
    return f"{n:,}"
