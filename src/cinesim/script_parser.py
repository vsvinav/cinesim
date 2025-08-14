from __future__ import annotations
import re
from pathlib import Path
from typing import List, Tuple, Dict, Optional
from models import ScriptDoc, Scene, Line

SCENE_RE = re.compile(r"^(INT\.|EXT\.|INT/EXT\.|I/E\.).*$")
SPEAKER_RE = re.compile(r"^[A-Z][A-Z0-9 .\-()']{2,}$")
PAREN_RE = re.compile(r"^\((.*?)\)$")

class ScriptParser:
    """Parse plain-text screenplay into Scenes and Lines.
    Assumptions:
      - Scene headings start with INT., EXT., INT/EXT., or I/E.
      - Speaker lines are ALL CAPS (tolerate spaces, hyphens, parentheses).
      - Parentheticals are lines in parentheses immediately under a speaker.
    It's robust for many scripts but not all. For PDFs, convert to text first.
    """

    def __init__(self, script_id: str, title: str):
        self.script_id = script_id
        self.title = title

    def parse_text(self, text: str) -> ScriptDoc:
        lines = [l.rstrip() for l in text.splitlines()]
        scenes: List[Scene] = []
        dialog_lines: List[Line] = []
        characters: Dict[str, int] = {}

        current_scene_id: Optional[str] = None
        current_scene_heading: Optional[str] = None
        current_scene_order = 0
        line_order = 0

        i = 0
        pending_speaker: Optional[str] = None
        pending_parenthetical: Optional[str] = None

        while i < len(lines):
            raw = lines[i].strip("\ufeff\xad ")  # strip BOM/soft hyphens/spaces
            if not raw:
                i += 1
                continue

            # Scene heading
            if SCENE_RE.match(raw):
                current_scene_order += 1
                current_scene_id = f"scene_{current_scene_order:04d}"
                current_scene_heading = raw
                loc, tod = self._extract_loc_time(raw)
                scenes.append(Scene(
                    script_id=self.script_id,
                    scene_id=current_scene_id,
                    heading=raw,
                    location=loc,
                    time_of_day=tod,
                    order=current_scene_order,
                ))
                pending_speaker = None
                pending_parenthetical = None
                i += 1
                continue

            # Speaker line
            if SPEAKER_RE.match(raw) and len(raw.split()) <= 7 and len(raw) <= 40:
                pending_speaker = raw.replace("(V.O.)", "").replace("(O.S.)", "").strip()
                characters[pending_speaker] = characters.get(pending_speaker, 0) + 1
                # lookahead for parenthetical
                j = i + 1
                if j < len(lines) and PAREN_RE.match(lines[j].strip()):
                    pending_parenthetical = PAREN_RE.match(lines[j].strip()).group(1)
                    i = j + 1
                else:
                    pending_parenthetical = None
                # next non-empty lines until blank or new speaker/scene are dialogue
                buf = []
                while i < len(lines):
                    candidate = lines[i].rstrip()
                    if not candidate.strip():
                        break
                    if SCENE_RE.match(candidate.strip()) or SPEAKER_RE.match(candidate.strip()):
                        break
                    buf.append(candidate.strip())
                    i += 1
                text_block = self._normalize_dialogue(" ".join(buf))
                if current_scene_id is None:
                    # Implicit scene 0000
                    current_scene_order += 1
                    current_scene_id = f"scene_{current_scene_order:04d}"
                    scenes.append(Scene(
                        script_id=self.script_id,
                        scene_id=current_scene_id,
                        heading="IMPLICIT SCENE",
                        location=None,
                        time_of_day=None,
                        order=current_scene_order,
                    ))
                line_order += 1
                dialog_lines.append(Line(
                    scene_id=current_scene_id,
                    line_id=f"line_{line_order:06d}",
                    character=pending_speaker,
                    text=text_block,
                    parenthetical=pending_parenthetical,
                    order=line_order,
                ))
                pending_speaker = None
                pending_parenthetical = None
                # Don't increment i here; loop controls it
                continue

            # Action/description line → we keep as narrator (None character)
            if raw:
                if current_scene_id is None:
                    current_scene_order += 1
                    current_scene_id = f"scene_{current_scene_order:04d}"
                    scenes.append(Scene(
                        script_id=self.script_id,
                        scene_id=current_scene_id,
                        heading="IMPLICIT SCENE",
                        location=None,
                        time_of_day=None,
                        order=current_scene_order,
                    ))
                line_order += 1
                dialog_lines.append(Line(
                    scene_id=current_scene_id,
                    line_id=f"line_{line_order:06d}",
                    character=None,
                    text=raw,
                    parenthetical=None,
                    order=line_order,
                ))
            i += 1

        character_list = [c for c,_ in sorted(characters.items(), key=lambda kv: (-kv[1], kv[0]))]
        return ScriptDoc(
            script_id=self.script_id,
            title=self.title,
            scenes=scenes,
            lines=dialog_lines,
            characters=character_list,
        )

    @staticmethod
    def _extract_loc_time(heading: str) -> Tuple[Optional[str], Optional[str]]:
        # Heuristic: split on ' - ' for time of day
        parts = [p.strip() for p in heading.split(" - ")]
        tod = parts[-1] if len(parts) > 1 else None
        # Location after INT./EXT.
        loc = re.sub(r"^(INT\.|EXT\.|INT/EXT\.|I/E\.)", "", parts[0]).strip(" -")
        return (loc or None, tod)

    @staticmethod
    def _normalize_dialogue(s: str) -> str:
        s = re.sub(r"\s+", " ", s)
        return s.strip()

    def save_jsonl(self, doc: ScriptDoc, out_dir: str) -> str:
        import json
        outp = Path(out_dir)
        outp.mkdir(parents=True, exist_ok=True)
        fp = outp / f"{doc.script_id}.jsonl"
        with fp.open("w", encoding="utf-8") as f:
            for sc in doc.scenes:
                pass  # scenes not exported separately yet
            for ln in doc.lines:
                rec = {
                    "script_id": doc.script_id,
                    "scene_id": ln.scene_id,
                    "line_id": ln.line_id,
                    "character": ln.character,
                    "text": ln.text,
                }
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return str(fp)

    def extract_styles(self, doc: ScriptDoc, top_k: int = 50):
        from collections import Counter
        import re
        styles = {}
        by_char: Dict[Optional[str], List[str]] = {}
        for ln in doc.lines:
            by_char.setdefault(ln.character, []).append(ln.text)
        for ch, texts in by_char.items():
            if ch is None:
                continue
            full = " ".join(texts)
            tokens = re.findall(r"[A-Za-z']+", full.lower())
            cnt = Counter(tokens)
            total = sum(cnt.values()) or 1
            token_freq = {t: c/total for t,c in cnt.items()}
            # punctuation rate
            punct = Counter([c for c in full if c in ",.!?;:"])
            punct_total = sum(punct.values()) or 1
            punctuation_rate = {p: punct[p]/punct_total for p in ",.!?;:"}
            # crude n-grams
            bigrams = Counter([" ".join(tokens[i:i+2]) for i in range(len(tokens)-1)])
            top_ngrams = [(k, v) for k, v in bigrams.most_common(top_k)]
            # sentence length
            sentences = re.split(r"[.!?]", full)
            lens = [len(re.findall(r"[A-Za-z']+", s)) for s in sentences if s.strip()]
            avg_len = sum(lens)/len(lens) if lens else 0.0
            styles[ch] = {
                "token_freq": dict(list(token_freq.items())[:5000]),
                "avg_sentence_len": avg_len,
                "punctuation_rate": punctuation_rate,
                "top_ngrams": top_ngrams,
            }
        return styles