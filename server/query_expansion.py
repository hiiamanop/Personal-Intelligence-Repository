"""Query shaping and a small bilingual lexicon for Indonesian queries over English records."""

from __future__ import annotations

import re

_TOKEN_PATTERN = re.compile(r"[a-z0-9_]+")

# The vault is written in English. These mappings let common Indonesian query
# terms reach the same records without adding an embedding model.
BILINGUAL_TERMS: dict[str, tuple[str, ...]] = {
    "karier": ("career",),
    "profil": ("profile",),
    "identitas": ("identity",),
    "latar": ("background",),
    "pekerjaan": ("work", "job"),
    "lokasi": ("location", "based"),
    "tujuan": ("goal", "purpose", "objective"),
    "keputusan": ("decision",),
    "memutuskan": ("decide", "decision"),
    "belajar": ("learn", "learning"),
    "pembelajaran": ("learning",),
    "berpikir": ("thinking", "think"),
    "pemikiran": ("thinking",),
    "fokus": ("focus",),
    "gaya": ("style",),
    "kebiasaan": ("habit",),
    "progres": ("progress",),
    "kemajuan": ("progress",),
    "komunikasi": ("communication",),
    "bahasa": ("language",),
    "tulisan": ("writing",),
    "menulis": ("writing", "write"),
    "komentar": ("comment", "comments"),
    "dokumentasi": ("documentation",),
    "format": ("format", "formatting"),
    "preferensi": ("preference", "preferences"),
    "alat": ("tool", "tools"),
    "integrasi": ("integration",),
    "infrastruktur": ("infrastructure",),
    "dependensi": ("dependency", "dependencies"),
    "umpan": ("feedback",),
    "balik": ("feedback",),
    "koreksi": ("correction", "feedback"),
    "keluhan": ("complaint", "feedback"),
    "mengganggu": ("annoying", "disruptive"),
    "proyek": ("project",),
    "arsitektur": ("architecture",),
    "layanan": ("service",),
    "fase": ("phase",),
    "siklus": ("lifecycle",),
    "implementasi": ("implementation",),
    "standar": ("standard", "standards"),
    "integritas": ("integrity",),
    "filosofi": ("philosophy",),
    "kualitas": ("quality",),
    "pola": ("pattern", "patterns"),
    "akar": ("root",),
    "masalah": ("problem", "issue"),
    "bukti": ("evidence",),
    "sumber": ("source", "sources"),
    "riset": ("research",),
    "kutipan": ("citation", "citations"),
    "referensi": ("reference", "references"),
    "memori": ("memory",),
    "ingatan": ("memory",),
    "kandidat": ("candidate",),
    "usulan": ("proposal", "propose"),
    "persetujuan": ("approval", "approve"),
    "validasi": ("validation", "validate"),
    "konflik": ("conflict",),
    "duplikat": ("duplicate",),
    "keamanan": ("security",),
    "izin": ("permission", "permissions"),
    "akses": ("access",),
    "rahasia": ("secret", "secrets"),
    "kredensial": ("credential", "credentials"),
    "terbatas": ("restricted",),
    "sistem": ("system",),
    "data": ("data",),
    "pribadi": ("personal", "private"),
    "agen": ("agent",),
    "konteks": ("context",),
    "pencarian": ("search", "retrieval"),
    "pengambilan": ("retrieval",),
    "penjelasan": ("explanation", "explain"),
    "alasan": ("reason", "reasoning"),
    "pilihan": ("option", "choice"),
    "risiko": ("risk",),
    "batasan": ("constraint", "limit"),
    "contoh": ("example",),
    "solusi": ("solution",),
    "manfaat": ("benefit",),
    "biaya": ("cost",),
    "cepat": ("fast",),
    "lambat": ("slow",),
    "besar": ("large",),
    "kecil": ("small",),
    "baru": ("new",),
    "lama": ("old",),
    "sekarang": ("current", "now"),
    "depan": ("future",),
    "penting": ("important",),
    "utama": ("main",),
    "umum": ("general",),
    "khusus": ("specific",),
    "teknis": ("technical",),
    "sederhana": ("simple",),
    "kompleks": ("complex",),
    "portofolio": ("portfolio",),
    "optimalisasi": ("optimize", "optimization"),
    "optimasi": ("optimize", "optimization"),
    "informasi": ("information",),
    "ambil": ("retrieve", "retrieval"),
    "tepat": ("accurate", "precision"),
    "sasaran": ("target", "goal"),
    "nyimpen": ("store", "save"),
    "simpan": ("store", "save"),
    "menyimpan": ("store", "save"),
    "tinggal": ("live", "based", "location"),
    "edukasi": ("educational", "education"),
    "konten": ("content",),
    "kode": ("code",),
    "suka": ("prefer", "prefers", "preference", "preferences"),
    "nulis": ("write", "writing"),
    "aturan": ("rule", "rules", "standard"),
    "status": ("status",),
    "judul": ("title",),
    "terhubung": ("connect",),
    "konek": ("connect",),
    "tesis": ("thesis",),
    "lokal": ("local",),
    "jelasin": ("explain", "explanation"),
    "jelaskan": ("explain", "explanation"),
    "rangkum": ("summarize", "summary"),
    "ubah": ("change",),
    "ngubah": ("change",),
    "mulai": ("start",),
    "cari": ("search", "find"),
}

BILINGUAL_PHRASES: dict[tuple[str, ...], tuple[str, ...]] = {
    ("tanda", "baca"): ("punctuation",),
    ("umpan", "balik"): ("feedback",),
    ("akar", "masalah"): ("root", "cause"),
    ("latar", "belakang"): ("background",),
    ("gaya", "penulisan"): ("writing", "style"),
    ("komentar", "kode"): ("comment", "comments", "code"),
    ("kode", "komentar"): ("code", "comment", "comments"),
}

ENGLISH_STOPWORDS = frozenset(
    """
a about above after again against all also am an and any are as at be because
been before being below between both but by can could did do does doing during
each few for from further get got had has have having he her here hers him his
how i if in into is it its just let lets like make me more most my need no nor
not now of off on once only or other our ours out over own please said same say
she should so some such tell than that the their theirs them then there these
they this those through to too under until up us use used using very want was
we were what when where which while who whom why will with would you your yours
""".split()
)

INDONESIAN_STOPWORDS = frozenset(
    """
ada adalah agar aja akan aku anda apa apakah bagi banget begitu berikut berikutnya
bikin bisa bisakah boleh buat bukan cara coba cuma dalam dan dapat dari deh dengan
di dia dimana dong gak ga ngga nggak enggak gimana halo hai hi hello inget ingat
itu ini jadi kalau kalo kami kamu kan karena kapan ke kenapa kerjain kita kok lagi
lah lalu lanjut lanjutkan lihat liat makasih masih maka mana mau melainkan memang
mengenai mereka merupakan mohon nya oleh pada pakai para per pernah saat saja sama
sambil sebagai secara sedang sejak semua semuanya sih silakan siap soal sudah
supaya tapi tetapi tidak tolong untuk atau wah ya yah yang
bisa ingin pengen pingin perlu harus mungkin juga hanya lebih paling sangat agak
tetap selalu sering kadang sekarang nanti kemarin hari begini begitu gitu gini
sebenarnya sebenernya kah pun task
baca ulang catatan tentang siap gas oke ok lanjut next continue
""".split()
)

STOPWORDS = ENGLISH_STOPWORDS | INDONESIAN_STOPWORDS


_PROTECTED_SINGULAR_ENDINGS = ("ss", "us", "is", "as", "os")
_NON_PLURAL_S_WORDS = frozenset(
    {"does", "goes", "news", "series", "species", "always", "perhaps"}
)


def singular_variant(token: str) -> str | None:
    """Return one conservative English singular variant for an s-ending token."""
    if len(token) < 4 or not token.isascii() or not token.isalpha():
        return None
    if token in _NON_PLURAL_S_WORDS or token.endswith(_PROTECTED_SINGULAR_ENDINGS):
        return None
    if token.endswith("ies"):
        return None
    if token.endswith(("sses", "ches", "shes", "xes", "zes")):
        return token[:-2]
    if token.endswith("s"):
        return token[:-1]
    return None


def plural_variants(token: str) -> list[str]:
    """Return a token with conservative singular/plural English variants."""
    # Bilingual keys are Indonesian source terms and must not be stemmed as English.
    if token in BILINGUAL_TERMS:
        return [token]
    singular = singular_variant(token)
    if singular is not None and singular != token:
        return [token, singular]
    if (
        len(token) < 4
        or not token.isascii()
        or not token.isalpha()
        or token in _NON_PLURAL_S_WORDS
        or token.endswith(_PROTECTED_SINGULAR_ENDINGS)
        or token.endswith("s")
    ):
        return [token]
    if token.endswith(("x", "z", "ch", "sh")):
        return [token, f"{token}es"]
    if token.endswith("y") and token[-2] not in "aeiou":
        return [token, f"{token[:-1]}ies"]
    return [token, f"{token}s"]


def expand_tokens(tokens: list[str]) -> list[str]:
    expanded: list[str] = []
    for token in tokens:
        expanded.extend(token_variants(token))
    return list(dict.fromkeys(expanded))


def raw_tokens(text: str) -> list[str]:
    return _TOKEN_PATTERN.findall(text.lower())


def token_variants(token: str) -> list[str]:
    if token in BILINGUAL_TERMS:
        variants = [token]
        for translated in BILINGUAL_TERMS[token]:
            variants.extend(plural_variants(translated))
        return list(dict.fromkeys(variants))
    return plural_variants(token)


def _merge_overlapping_groups(groups: list[list[str]]) -> list[list[str]]:
    merged = [list(dict.fromkeys(group)) for group in groups if group]
    changed = True
    while changed:
        changed = False
        for index, group in enumerate(merged):
            for other_index in range(index + 1, len(merged)):
                other = merged[other_index]
                if set(group) & set(other):
                    merged[index] = list(dict.fromkeys(group + other))
                    del merged[other_index]
                    changed = True
                    break
            if changed:
                break
    return merged


def query_term_groups(text: str) -> list[tuple[str, ...]]:
    """Return query concept groups after stopword removal, phrases, and expansion."""
    tokens = raw_tokens(text)
    longest_phrase = max((len(key) for key in BILINGUAL_PHRASES), default=1)
    groups: list[list[str]] = []
    index = 0
    while index < len(tokens):
        matched_phrase = False
        for length in range(min(longest_phrase, len(tokens) - index), 1, -1):
            phrase = tuple(tokens[index : index + length])
            if phrase in BILINGUAL_PHRASES:
                variants: list[str] = []
                for translated in BILINGUAL_PHRASES[phrase]:
                    variants.extend(plural_variants(translated))
                groups.append(list(dict.fromkeys(variants)))
                index += length
                matched_phrase = True
                break
        if matched_phrase:
            continue
        token = tokens[index]
        index += 1
        if len(token) < 2 or token.isdigit() or token in STOPWORDS:
            continue
        groups.append(token_variants(token))
    return [tuple(group) for group in _merge_overlapping_groups(groups)]
