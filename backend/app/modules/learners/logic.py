REQUIRED_DOC_KINDS = ("id_proof", "address_proof", "photo")

def format_learner_code(seq: int) -> str:
    return f"FG-{seq:04d}"

def compute_doc_checklist(uploaded_kinds: set[str]) -> dict:
    missing = [k for k in REQUIRED_DOC_KINDS if k not in uploaded_kinds]
    return {
        "required": list(REQUIRED_DOC_KINDS),
        "uploaded": sorted(uploaded_kinds),
        "missing": missing,
        "complete": len(missing) == 0,
    }

def compute_lessons_remaining(lessons_total: int, lessons_used: int, per_lesson: bool = False) -> int | None:
    if per_lesson:
        return None
    return max(0, lessons_total - lessons_used)
