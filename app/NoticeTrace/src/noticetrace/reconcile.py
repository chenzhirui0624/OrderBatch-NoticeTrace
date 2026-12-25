"""Put notices missing a MED PMID into a separate candidate table."""

from .audit import TYPES, audit
from .collect import doi


def candidates(snapshot, xml):
    if snapshot["meta"].get("mode") == "pairs":
        raise ValueError("Requires a notice-based snapshot")
    records = xml["records"]
    if set(records) != set(snapshot["notices"]) | set(snapshot["articles"]):
        raise ValueError("XML and MED identifier lists differ")
    _, excluded = audit(snapshot)
    for rec in excluded:
        key, n = rec["notice_pmid"], rec["notice_doi"]
        source = records[key]
        if n and {doi(d) for d in source.get("doi", [])} != {n}:
            raise ValueError(f"Conflicting identifier for notice {key}")
        text_ids = {
            doi(d) for ref in source.get("ErratumFor_without_pmid", []) for d in ref["doi_hints"]
        } - {"", n}
        cr_record = snapshot["crossref"].get(n, {})
        usable = bool(
            n
            and cr_record.get("status") == 200
            and doi(cr_record.get("DOI")) == n
            and isinstance(cr_record.get("update-to"), list)
            and all(isinstance(entry, dict) for entry in cr_record.get("update-to", []))
        )
        links = cr_record["update-to"] if usable else []
        cr_ids = {
            doi(e.get("DOI")) for e in links if str(e.get("type", "")).strip().lower() in TYPES
        } - {"", n}
        if text_ids and cr_ids:
            label = "agreement" if text_ids == cr_ids else "conflict"
        else:
            label = "xml_only" if text_ids else "crossref_only" if cr_ids else "no_hint"
        for d in sorted(text_ids | cr_ids) or [""]:
            yield dict(
                notice_pmid=key,
                notice_doi=n,
                candidate_article_doi=d,
                via_xml=str(d in text_ids),
                via_crossref=str(d in cr_ids),
                cr_usable=str(usable),
                evidence=label,
                disposition="review_required",
            )
