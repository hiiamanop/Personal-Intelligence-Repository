"""Small bilingual query expansion for Indonesian queries over English records."""

from __future__ import annotations

# The vault is written in English. These mappings let common Indonesian query
# terms reach the same records without adding an embedding model.
BILINGUAL_TERMS: dict[str, tuple[str, ...]] = {
    "karier": ("career",),
    "profil": ("profile",),
    "identitas": ("identity",),
    "latar": ("background",),
    "pekerjaan": ("work", "job"),
    "lokasi": ("location", "based"),
    "tujuan": ("goal", "purpose"),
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
}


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
    """Return the original token and a conservative singular variant when safe."""
    # Bilingual keys are Indonesian source terms and must not be stemmed as English.
    if token in BILINGUAL_TERMS:
        return [token]
    singular = singular_variant(token)
    if singular is None or singular == token:
        return [token]
    return [token, singular]


def expand_tokens(tokens: list[str]) -> list[str]:
    expanded: list[str] = []
    for token in tokens:
        expanded.append(token)
        expanded.extend(BILINGUAL_TERMS.get(token, ()))
    return list(dict.fromkeys(expanded))
