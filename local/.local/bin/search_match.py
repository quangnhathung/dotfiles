"""Accent-insensitive matching shared by wheel-launcher and radial-menu."""
import unicodedata


def fold(text):
    """Lower-case and drop Vietnamese accents so 'tep' finds 'Tệp'."""
    text = unicodedata.normalize('NFD', text.casefold().replace('đ', 'd'))
    return ''.join(c for c in text if not unicodedata.combining(c))


def match_rank(name, query):
    """0 prefix, 1 word start, 2 substring, 3 letters in order, None no match."""
    name, query = fold(name), fold(query.strip())
    if name.startswith(query):
        return 0
    if any(word.startswith(query) for word in name.split()):
        return 1
    if query in name:
        return 2
    letters = iter(name)
    return 3 if all(c in letters for c in query.replace(' ', '')) else None
