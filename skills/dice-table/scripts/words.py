"""Reads a player's lines for two faults a table can't see by itself: a secret written in the line everyone reads, and
a voice that repeats itself. It compares words, so it isn't perfect: a secret told in quite different words gets
through. Used by table.py. Python standard library only."""
import re
import unicodedata

# Long words too common to give anything away, in the languages the kit has been played in.
COMMON = set("""about after again against almost alone along already although always another anyone anything around because
become before behind being below between bring brought could didn doesn during either enough every everyone everything first
found front going hands having hasn himself herself instead inside itself keeps knows large later least leave little longer
looked maybe might moment never nobody nothing often other others outside people place point quite quick quickly rather really
right round shall should since slowly small something somewhere still their there these thing things think third those though
three through tonight towards under until where which while without whole whose would wouldn yours
agora ainda alguém algum alguma algumas alguns antes aquela aquele aquilo assim baixo casa cedo certo coisa coisas como
começa começar consegue contra dentro depois desde devagar deixa deixar direita durante enquanto então entre esquerda essa
esse esses estar estava estão fazer ficar ficou frente junto lado lugar maior mais menos mesma mesmo minha momento muito
muita nada naquele ninguém nunca outra outras outro outros para pela pelo pessoa pessoas perto pode porque pouco precisa
primeiro qualquer quando quase quem querer quer rápido sempre sobre também tentando tentar tinha tirar todas todo todos
trás vezes você senhor senhora embaixo dona algo alguien ahora antes aquel aunque cosas cuando delante dentro desde despacio después detrás donde
entonces mientras mismo mucho nadie nunca otra otras otro otros porque primero puede siempre sobre también tiene todos""".split())


def tokens(text):
    return re.findall(r"[^\W_]+", str(text).lower())


def stem(word):
    plain = unicodedata.normalize("NFKD", word).encode("ascii", "ignore").decode() or word
    return plain[:5]


def telling(text):
    """Words that carry a fact: five letters or more, or a number."""
    return {stem(w): w for w in tokens(text) if w.isdigit() and len(w) > 1 or len(w) >= 5 and not w.isdigit() and w not in COMMON}


def leaks(line, secret, public):
    """Words of the line that come from the secret and that nobody else could have read or heard."""
    mine, known = telling(secret), telling(public)
    return [w for s, w in telling(line).items() if s in mine and s not in known]


def silent(text):
    return " ".join(tokens(text)) in ("", "nothing", "none", "no", "nada", "não", "n a")


def runs(words, n):
    return [tuple(words[i:i + n]) for i in range(len(words) - n + 1)]


def repeated(line, before, n=5):
    """The first run of n words this person has already said, or an empty text."""
    old = {x for b in before for x in runs(tokens(b), n)}
    return next((" ".join(x) for x in runs(tokens(line), n) if x in old), "")


def worn(said, names=(), most=6):
    """Pairs of words, and openings, that turn up in two or more of this person's lines."""
    called = {w for n in names for w in tokens(n)}
    lines = [tokens(x) for x in said if not silent(x)]
    count, first = {}, {}
    for words in lines:
        for pair in dict.fromkeys(runs(words, 2)):
            if not called & set(pair) and any(len(w) >= 5 and w not in COMMON for w in pair):
                count[pair] = count.get(pair, 0) + 1
        if words and words[0] not in called:
            first[words[0]] = first.get(words[0], 0) + 1
    out = [f'"{" ".join(p)}"' for p, c in sorted(count.items(), key=lambda x: -x[1]) if c > 1]
    return [f'opening with "{w}"' for w, c in first.items() if c > 1] + out[:most]
