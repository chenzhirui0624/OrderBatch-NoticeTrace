# Links missed by both routes in five journals

This post hoc exercise follows the [title study](title-screen.md). It does not enlarge the 28 initial pairs, the 72 proposed pairs, the 23 additional links or the Figure 3 samples. It examines potential failures.

## Selection

Of 42 titles starting with the relevant label in the five additional journals, 26 received a title proposal. Eight of the other 16 had a structured Crossref update link. We inspected the remaining eight, retaining their positions in the sorted list of 131 prefixed records. In each case we looked for **explicit DOI references to an item being corrected** in indexed publisher text, including notices with multiple targets. A matching title, an issue link or the notice's own DOI was insufficient. We did not reconstruct unlisted identifiers from pagination or author names. Page-level identification was AI-assisted and unblinded. Some observations rely on indexed extracts. Direct access to Oxford Academic was restricted in this environment. The evidence can be incomplete or change. Blank target lists cannot rule out other links.

## Eight observations

| Position | Publisher source | Explicit target DOIs | What requires attention |
| --- | --- | ---: | --- |
| 13 | [Joint notice](https://academic.oup.com/ccc/article/15/2/298/6594330) | 2 | The notice changes title prefixes. A different notice for one of these papers appears at T014. |
| 23 | [Item category](https://academic.oup.com/ccc/article/8/4/635/3979326) | 1 | Category changed from review to article. |
| 24 | [Name](https://academic.oup.com/ccc/article/3/1/130/4067446?searchresult=1) | 0 observed | The indexed text names an article. |
| 25 | [Affiliation](https://academic.oup.com/ccc/article/4/4/422/4054325?searchresult=1) | 0 observed | The indexed notice uses an abbreviated article title. |
| 35 | [Pagination](https://academic.oup.com/hcr/article/46/2-3/355/5816765) | 5 | Covers an entire issue, including an earlier corrigendum. |
| 38 | [Table](https://academic.oup.com/hcr/article-abstract/43/4/573/4670714) | 1 | The extract gives a DOI and discusses the number of observations. |
| 39 | [Attribution](https://academic.oup.com/hcr/article/37/2/293/4107529) | 1 | A notice corrects citations. |
| 40 | [Acknowledgement](https://academic.oup.com/hcr/article-abstract/37/3/463/4107532) | 0 observed | The indexed text supplies the article title and authors. |

Five notices identify ten items in the same catalogues. Nine are non-prefixed records. One is a [corrigendum](https://doi.org/10.1093/hcr/hqz021). Excluding the pagination notice leaves five links in four notices. A fresh query on the ten target DOIs produced zero candidates. All ten Crossref records were available. No MED record was returned. Multiplicity is part of the finding. Dividing by the combined number of observed links would not estimate sensitivity, since non-prefixed notices and other documents may still be missing.

## Audit trail

[Observations](../examples/abstentions/observations.csv) record eight positions and access paths. The targets column separates explicit DOIs with a vertical bar. [Evidence](../examples/abstentions/evidence.csv) expands them to ten ordered pairs with source URLs and case identifiers. [Reference](../examples/abstentions/reference.csv) contains the same two DOI columns alone. The validation script reconstructs the selection from the catalogues, checks membership, expands the observations, checks every known pair and compares the independent article-only scan with the stored results. It cannot revalidate the publisher text. To inspect the original observations offline:

    python3 validation/verify_v3.py
    noticetrace evaluate examples/abstentions/follow.json examples/abstentions/evidence.csv --out missed

For a new online query, use the same input file with a new cache:

    noticetrace follow examples/abstentions/origins.txt --cache new-cache --out new-lookup.json
    noticetrace evaluate new-lookup.json examples/abstentions/evidence.csv --out new-results
