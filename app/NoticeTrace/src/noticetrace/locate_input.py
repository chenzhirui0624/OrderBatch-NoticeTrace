"""Validate reduced input consistently across queries referring to the same passage."""

from .locate import validated


def restore(features):
    source = validated(features)
    if set(features) != {"schema", "queries"} or any(
        set(q) != {"story_id", "article_doi", "title", "candidates"}
        or any(set(c) != {"passage_id", "length", "tf"} for c in q["candidates"])
        for q in features["queries"]
    ):
        raise ValueError("Unrecognized fields in passage counts. Omit labels and source text.")
    pooled = {}
    for (story, _), (_, words, records) in source.items():
        for pid, length, tf in records:
            known = pooled.setdefault((story, pid), {})
            for word, value in zip(words, tf):
                if known.setdefault(word, value) != value:
                    raise ValueError(
                        "One passage has inconsistent counts for a repeated title term"
                    )
            if sum(known.values()) > length:
                raise ValueError("Distinct title terms exceed passage length")
    return features
