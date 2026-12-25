# Following the two figure leads

These are post hoc readings of two publicly posted digests. The earlier review in examples/phrases/inspection.csv flagged captions and left both image versions unresolved. We preserve those observations. This follow-up adds a comparison, without assigning the newsroom a particular source version. The [analysis note](visual-plan.md) records what was known before tabulation. Observations and source inspection were AI-assisted. No third-party figure is reproduced here.

## Map evidence in G117

Compare [Muser Press, 24 September 2025](https://www.muser.press/2025/09/24/climate-science-digest-sept-24-2025/), [Bourhis et al., Nature Communications 16, 8131 (2025)](https://doi.org/10.1038/s41467-025-63093-y), [figure 5 at PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC12398571/figure/Fig5/) and [the correction](https://doi.org/10.1038/s41467-025-64720-4). The notice describes character rendering. The main-record figure shows directional arrows in ten legend entries where the inspected digest picture shows small marks. The two items with no arrow label are the residual categories. This is a visual transcription with no independent recoding.

Both captions give examples for increasing urban cover and decreasing broadleaf forest. In both images the corresponding panel B legend uses different percentages. The notice does not identify these percentages as the subject of the correction. In a separate descriptive check, the deposited plotting script maps `cause` to the fill of equal-coordinate tiles. We counted that field for all 243,215 distinct grid locations in each of source_data/figure_5A.csv and source_data/figure_5B.csv inside the article's [source data](https://pmc-oa-opendata.s3.amazonaws.com/PMC12398571.1/41467_2025_63093_MOESM4_ESM.zip). The two selected B categories have 34,521 and 7,526 locations. Dividing each by 243,215 gives 14.19% and 3.09%. This is consistent with the displayed 14% and 3%. The caption says 17% and 5%. The appropriate denominator or authors’ intended calculation cannot be reconstructed from that discrepancy alone. This check does not establish a reason, fault or causal editorial influence.

The source data were provided with the paper by Bourhis and colleagues under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Only aggregate tabulations, minimal field labels and measurements are redistributed. The R file was read for the plotted column, without executing it.

## Phylogenetic panels in G017

See [Muser Press, 6 February 2025](https://www.muser.press/2025/02/06/climate-science-digest-february-05-2025/), [Knighton et al.](https://doi.org/10.1038/s41597-024-04254-4), [the main PMC figure](https://pmc.ncbi.nlm.nih.gov/articles/PMC11655663/figure/Fig2/) and the [correction](https://doi.org/10.1038/s41597-025-05244-w). The plant-trait images are not distributed. We recorded only numeric summaries. The main PMC record and the correction provide two accessible files, without a complete chronology of images.

Three equal-width panels are used without changes to the original JPEG files. At each of four scales we assigned native pixel centres to bins within the panel. We computed cell means of 255 minus the arithmetic mean of the red, green and blue channel values. With x the digest means and y one of the reference means, the six stored summaries are n, sum x, sum y, sum x², sum y² and sum xy. The check computes the Pearson correlation from these summaries for each grid. All twelve paired comparisons are retained. For specific leaf area the comparison changes order between 6 by 6 and finer grids. Spatial correlation in plots with similar circles, labels, compression and blank areas cannot identify image provenance. This is an exploratory source check, with no claim about general graphical similarity.

## Reproduction

Run `python3 validation/visual_check.py --rows visual.csv` in the software root. For G017 the last two columns are correlations with the main and correction records, respectively. For G117 the last column contains the calculated percentage on legend rows and the number of cells on the two rows with percentage examples in the caption. See [legends.csv](../examples/visual/legends.csv) for the observed direction marks, [measurements.json](../examples/visual/measurements.json) for counts and sufficient sums and [receipts.json](../examples/visual/receipts.json) for URLs and checksums.

New extraction is optional. It requires lawful access to the same files, Pillow 13.0.0, NumPy 2.3.5 and lxml 6.1.1. For each entry in receipts.json save the content locally under its exact key with suffix .raw. In the same folder place the archived news pages listed as G017 and G117 in examples/digest/manifest.csv under their specified filenames. The script requires matching digests. A changed web resource is a new measurement.

```sh
python3 validation/visual_inputs.py local-sources --out measurements.json
```

Do not redistribute web captures with this project. The digest checks ensure that these are the files used for the measurements. The helper never edits or exports any image. Legend readings require separate inspection. The program makes no determination about which version was correct or what changes should be made in a story.

