"""Compact Gemini requests while preserving scene structure and grounding generated copy."""

from __future__ import annotations

import hashlib
import io
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CACHE_PATH = PROJECT_ROOT / ".cache" / "ai_token_cache.json"
MAX_CACHE_ENTRIES = 256

# Schema JSON enxuto para o Gemini: chaves de 1 letra reduzem tokens de saída e evitam chaves inventadas
COMPACT_SCRIPT_RESPONSE_SCHEMA: Dict[str, Any] = {
    "type": "ARRAY",
    "items": {
        "type": "OBJECT",
        "required": ["h", "w", "n"],
        "properties": {
            "h": {"type": "STRING"},
            "w": {"type": "STRING"},
            "n": {"type": "STRING"},
        },
    },
}

COMPACT_VISION_RESPONSE_SCHEMA: Dict[str, Any] = {
    "type": "OBJECT",
    "required": ["s", "c"],
    "properties": {
        "s": {"type": "STRING"},
        "c": {"type": "NUMBER"},
    },
}

_NUMERIC_CLAIM_RE = re.compile(
    r"(?:\b\d+(?:[.,]\d+)?\s*(?:%|x|vezes|dias|horas|minutos|segundos|anos|meses|mil|milhoes|milhões)\b|R\$\s*\d+|\$\s*\d+)",
    re.IGNORECASE,
)

_URL_OR_HANDLE_RE = re.compile(r"(?:https?://\S+|www\.\S+|@[A-Za-z0-9_.-]{2,})", re.IGNORECASE)

_BANNED_SUPERLATIVES_RE = re.compile(
    r"\b(?:"
    r"100%\s*garantid[oa]|"
    r"garantia\s+total|"
    r"comprovado\s+cientificamente|"
    r"milhares\s+de\s+clientes|"
    r"milh[õo]es\s+de\s+clientes|"
    r"sem\s+esfor[çc]o|"
    r"resultado\s+imediato|"
    r"milagros[oa]|"
    r"melhor\s+do\s+mundo|"
    r"n[úu]mero\s+1\s+do\s+mercado"
    r")\b",
    re.IGNORECASE,
)


class DeterministicTokenCache:
    """Cache JSON local endereçado por SHA-256 para evitar chamadas repetidas à API."""

    def __init__(self, cache_path: Path = DEFAULT_CACHE_PATH) -> None:
        self.cache_path = cache_path

    def _load(self) -> Dict[str, Any]:
        if not self.cache_path.exists():
            return {}
        try:
            data = json.loads(self.cache_path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _save(self, store: Dict[str, Any]) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        if len(store) > MAX_CACHE_ENTRIES:
            keys_to_keep = list(store.keys())[-MAX_CACHE_ENTRIES:]
            store = {k: store[k] for k in keys_to_keep}
        self.cache_path.write_text(
            json.dumps(store, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    @staticmethod
    def make_key(namespace: str, payload: Any) -> str:
        serialized = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256(f"{namespace}:{serialized}".encode("utf-8")).hexdigest()[:24]
        return f"{namespace}:{digest}"

    def get(self, key: str) -> Optional[Any]:
        return self._load().get(key)

    def set(self, key: str, value: Any) -> None:
        store = self._load()
        store[key] = value
        self._save(store)


def extract_grounded_facts_from_brief(brief: Dict[str, Any]) -> List[str]:
    """Extrai apenas fatos textuais úteis à copy, descartando paths, cores hex e metadados pesados."""
    facts: List[str] = []
    for scalar_key in ("objective", "product", "myth", "correction", "cta"):
        val = brief.get(scalar_key)
        if isinstance(val, str) and val.strip():
            facts.append(f"{scalar_key}:{val.strip()}")

    for list_key in ("key_points", "benefits", "proof_points", "before_points", "after_points"):
        items = brief.get(list_key)
        if isinstance(items, list):
            cleaned = [str(x).strip() for x in items[:5] if str(x).strip()]
            if cleaned:
                facts.append(f"{list_key}:{' | '.join(cleaned)}")
    return facts


def build_compact_script_prompt(
    topic: str,
    aspect_ratio: str,
    target_duration: int,
    template: str,
    base_beats: Sequence[Dict[str, Any]],
    brief: Optional[Dict[str, Any]] = None,
) -> str:
    """Constrói um prompt de baixíssimo custo de tokens e estritamente ancorado aos fatos fornecidos."""
    brief = brief or {}
    tone = str(brief.get("tone") or "direto").strip()
    audience = str(brief.get("audience") or "geral").strip()
    facts = extract_grounded_facts_from_brief(brief)

    beat_skeleton = [
        {
            "r": str(b.get("role", "scene")),
            "h": str(b.get("headline", "")),
            "n": str(b.get("narration", "")),
        }
        for b in base_beats
    ]

    lines = [
        f"PT-BR copy {aspect_ratio} ~{target_duration}s tpl={template} tom={tone} pub={audience}",
        f"Tema:{topic}",
    ]
    if facts:
        lines.append("Fatos:" + "; ".join(facts))
    lines.append("Base:" + json.dumps(beat_skeleton, ensure_ascii=False, separators=(",", ":")))
    lines.append(
        f"Regras: preserve ordem/função das {len(base_beats)} cenas; use SO fatos fornecidos; "
        "não invente números/preços/%/garantias; sem emojis. "
        "JSON com exatamente uma entrada por cena: "
        "[{h:CAIXA ALTA <=5 palavras, w:1 palavra de h, n:1-2 frases curtas}]."
    )
    return "\n".join(lines)


def compute_max_output_tokens_for_script(scene_count: int) -> int:
    """Calcula teto enxuto de tokens de saída proporcional ao número de cenas."""
    return max(180, min(900, scene_count * 85))


def _ensure_highlight_word_in_headline(headline: str, candidate_word: str, fallback_word: str) -> str:
    words = [re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", w).upper() for w in headline.split()]
    words = [w for w in words if w]
    cand_clean = re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", candidate_word or "").upper()
    if cand_clean and any(cand_clean in w or w in cand_clean for w in words):
        return cand_clean
    fb_clean = re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", fallback_word or "").upper()
    if fb_clean and any(fb_clean in w for w in words):
        return fb_clean
    # Escolhe a palavra mais expressiva do próprio headline (evitando preposições curtas)
    significant = [w for w in words if len(w) >= 4]
    return significant[0] if significant else (words[0] if words else "FOCO")


def validate_single_beat_grounding(
    headline: str,
    narration: str,
    allowed_numbers: set[str],
    allowed_handles_urls: set[str],
    allowed_blob_lower: str,
    max_narration_words: int = 44,
) -> Tuple[bool, List[str]]:
    """Valida se uma cena reescrita não contém alucinações numéricas, superlativos, URLs ou estouro de texto."""
    reasons: List[str] = []
    combined = f"{headline} {narration}".strip()

    if not headline.strip() or not narration.strip():
        return False, ["texto vazio"]

    # 1. Números, porcentagens, multiplicadores, prazos e moedas não presentes na fonte
    for match in _NUMERIC_CLAIM_RE.finditer(combined):
        claim = match.group(0)
        nums = re.findall(r"\d+(?:[.,]\d+)?", claim)
        if any(n not in allowed_numbers for n in nums):
            reasons.append(f"alegação numérica não fornecida: '{claim}'")

    # Qualquer número isolado de >=2 dígitos ausente da fonte também é bloqueado
    for raw_num in re.findall(r"\b\d{2,}(?:[.,]\d+)?\b", combined):
        if raw_num not in allowed_numbers:
            reasons.append(f"número não ancorado no briefing: '{raw_num}'")

    # 2. URLs ou @handles inventados
    for handle_match in _URL_OR_HANDLE_RE.finditer(combined):
        tok = handle_match.group(0).lower()
        if tok not in allowed_handles_urls:
            reasons.append(f"link/handle não autorizado: '{tok}'")

    # 3. Superlativos/garantias comerciais fabricadas (a menos que literalmente no briefing)
    for sup_match in _BANNED_SUPERLATIVES_RE.finditer(combined):
        phrase = sup_match.group(0).lower()
        if phrase not in allowed_blob_lower:
            reasons.append(f"promessa/superlativo não verificado: '{phrase}'")

    # 4. Orçamento de palavras para manter ritmo do vídeo e TTS enxuto
    word_count = len(re.findall(r"\S+", narration))
    if word_count > max_narration_words:
        reasons.append(f"narração longa demais ({word_count} > {max_narration_words} palavras)")

    return len(reasons) == 0, reasons


def sanitize_and_ground_llm_beats(
    base_beats: Sequence[Dict[str, Any]],
    llm_items: Sequence[Dict[str, Any]],
    allowed_source_texts: Sequence[str],
    max_narration_words: int = 44,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Mescla itens do LLM cena a cena, revertendo cirurgicamente qualquer cena com alucinação."""
    allowed_blob = " ".join(t for t in allowed_source_texts if t)
    allowed_blob_lower = allowed_blob.lower()
    allowed_numbers = set(re.findall(r"\d+(?:[.,]\d+)?", allowed_blob_lower))
    allowed_handles = {m.group(0).lower() for m in _URL_OR_HANDLE_RE.finditer(allowed_blob)}

    if len(llm_items) != len(base_beats):
        return [dict(beat) for beat in base_beats], {
            "total_scenes": len(base_beats),
            "accepted_scenes": 0,
            "reverted_scenes": [
                {
                    "scene_id": beat.get("id", f"scene_{idx + 1}"),
                    "reasons": ["quantidade de cenas inválida"],
                }
                for idx, beat in enumerate(base_beats)
            ],
        }

    merged: List[Dict[str, Any]] = []
    accepted_count = 0
    reverted_scenes: List[Dict[str, Any]] = []

    for idx, (orig, item) in enumerate(zip(base_beats, llm_items)):
        if not isinstance(item, dict):
            merged.append(dict(orig))
            reverted_scenes.append({"scene_id": orig.get("id"), "reasons": ["formato inválido"]})
            continue

        raw_h = str(item.get("h") or item.get("headline") or "").strip().upper()
        raw_w = str(item.get("w") or item.get("highlight_word") or "").strip().upper()
        raw_n = str(item.get("n") or item.get("narration") or "").strip()

        # Limita headline a no máximo 6 palavras e 48 chars para leitura mobile sem corte
        h_words = raw_h.split()[:6]
        clean_h = " ".join(h_words)[:48].strip()

        ok, reasons = validate_single_beat_grounding(
            headline=clean_h,
            narration=raw_n,
            allowed_numbers=allowed_numbers,
            allowed_handles_urls=allowed_handles,
            allowed_blob_lower=allowed_blob_lower,
            max_narration_words=max_narration_words,
        )

        if not ok:
            merged.append(dict(orig))
            reverted_scenes.append({"scene_id": orig.get("id", f"scene_{idx + 1}"), "reasons": reasons})
            continue

        updated = dict(orig)
        updated["headline"] = clean_h
        updated["highlight_word"] = _ensure_highlight_word_in_headline(
            clean_h, raw_w, str(orig.get("highlight_word", ""))
        )
        updated["narration"] = raw_n
        merged.append(updated)
        accepted_count += 1

    report = {
        "total_scenes": len(base_beats),
        "accepted_scenes": accepted_count,
        "reverted_scenes": reverted_scenes,
    }
    return merged, report


def downscale_image_for_vision(
    image_path: Path,
    max_side: int = 512,
    jpeg_quality: int = 76,
) -> Tuple[bytes, str]:
    """Reduz a imagem a um único tile <=512px em memória (~80% de economia em tokens multimodais)."""
    with Image.open(image_path) as img:
        rgb = img.convert("RGB")
        rgb.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=jpeg_quality, optimize=True)
        return buf.getvalue(), "image/jpeg"
