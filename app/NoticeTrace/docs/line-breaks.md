# Secondary inspection of split DOI tokens

The general PDF check marked five differences in 74 files and two in the other 334. Of the 74, four DOI fragments (F006, M036, M052, M054) were incomplete. The fixed format check removed them. In the other files it removed two discrepancies. Both R006 and R010 were split after the journal code. For R006 the resolver rectangles over both lines returned the notice's own DOI, even though the two printed pieces together form the article DOI. R010 led to the printed article. These observations motivated an exploratory check after all PDF results were known. They are development examples, not a validation set for joining lines.

Consider only an initial token ending 10.3389/ plus letters and a full stop and the very next Poppler token consisting of a four-digit year, a dot and digits, allowing terminal punctuation. Check a lower baseline, a leftward wrap and a gap of at most three token heights. Use exactly the pre-existing first segment position and require matching single resolver destinations at the two centres to count a comparison. Treat different or missing evidence on either half as unresolved. Keep the original output. Do not apply the join to other suffix formats. Analyse all the available projections, retaining separate totals. Verify the candidate conflicts with an independent PDF implementation where available.

A positive flag concerns the PDF in this snapshot. It may reflect typesetting, a publisher-supplied identifier, a registration error, or other processes that cannot be separated from the projections.

