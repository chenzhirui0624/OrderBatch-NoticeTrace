// Node.js, @oai/artifact-tool 2.8.266. Read study.json and write a native Excel data companion.
import {Workbook,SpreadsheetFile,FileBlob} from '@oai/artifact-tool';
import fs from 'node:fs/promises';
import assert from 'node:assert/strict';
const [input,output,proof]=process.argv.slice(2), d=JSON.parse(await fs.readFile(input,'utf8'));
const wb=Workbook.create(), ink='#1B2333', slate='#576277',blue='#204CA8', teal='#0C7480', rust='#B2461B',pale='#E6EDFB', light='#F0F4FD';
const T=(color=ink,size=10,bold=false)=>({name:'Arial',size,color,bold});
const L='ABCDEFGHIJKLMNOPQRSTUVWXYZ', names=[],plots=[],checks=[];
let s,R,w,n;
function line(y,last,msg,color=slate,sz=10,bold=false,from='B'){
 const b=R(`${from}${y}:${last}${y}`); b.merge();R(from+y).values=[[msg]]; b.format.font=T(color,sz,bold);
}
function section(y,msg,last='F'){line(y,last,msg,'#224481',11,true); R('B'+y+':'+last+y).format.rowHeight=24;}
function head(y,cells,offset=1){
 const a=R(L[offset]+y+':'+L[offset+cells.length-1]+y);a.values=[cells];a.format.fill=pale;a.format.font=T(ink,9.5,true); a.format.rowHeight=24;a.format.horizontalAlignment='center';
}
function inputRow(y,row,offset=1){const a=R(L[offset]+y+':'+L[offset+row.length-1]+y);a.values=[row];a.format.font=T(blue);if(y%2===0)a.format.fill='#F7F8FB';}
function eq(c,expr){R(c).formulas=[['='+expr]];}
function check(c,val){checks.push([s.name,c,val])}
function tab(name,title,note,maxrow,raw,reference){
 s=wb.worksheets.add(name);names.push(name);s.showGridLines=false;R=a=>s.getRange(a);
 const cell=R('A1:R'+maxrow);cell.format.font=T();cell.format.verticalAlignment='center';cell.format.rowHeight=18;cell.format.columnWidth=10.3;
 for(const [c,wd] of Object.entries({A:2.3,B:23.4,C:15.5,D:15.8,E:14.6,F:15.4,G:3,H:15.2,I:13.3,J:13.4,K:11.7,Q:12.5,R:2.3}))R(c+'1:'+c+maxrow).format.columnWidth=wd;
 R('A1:R1').format.rowHeight=8;R('A2:R2').format.rowHeight=29;R('A4:R4').format.rowHeight=7;
 line(2,'Q','NoticeTrace    /    '+title,ink,16,true);line(3,'Q',note,slate,10.5);
 section(19,raw,'Q');line(20,'Q','Source    '+reference+'     /     Blue text marks recorded values. Dark numbers are calculated.');
}
function chart(y,z,cols,colors,percent=false,labels=true,max=null,start='B',from='H5',end='Q17'){
 plots.push({sh:s,name:s.name,y,z,cols,colors,percent,labels,max,start,from,end});
}
function memo(row,x){line(row,'F',x,slate,9.5)}
function sum(row,t,last) {R('B'+row+':'+last+row).format.fill=light;R('B'+row+':'+last+row).format.font=T(ink,10,true);R('B'+row).values=[[t]];}
function guarded(r,n,ex){return `IF(COUNT(${r})=${n},${ex},"n.a.")`}
tab('Recovery','Figure 3   /   Recovery of specified pairs','A match requires the exact article and notice. The five samples have different selection rules and must be read separately.',36,
'Recorded route counts and the single-target comparison','study.json → samples and order. Each article DOI was queried without its known notice.');
section(5,'Share of reference pairs recovered');head(6,['Sample','MED','Crossref','Either','Pairs']);
head(21,['Sample','MED only','Crossref only','Both','Neither']);head(21,['One target','Reversed','Multiple','Changed','Lost','Gained'],7);
const os=['calendar_discovery','publisher','communication','cohort','prompts'];
d.samples.forEach((x,i)=>{
 const y=i+7,r=i+22,o=d.order[os[i]];inputRow(r,[x.name,x.med,x.crossref,x.both,x.neither]);inputRow(r,[x.one,o.reversed,o.multiple,o.changed,o.transitions.loss,o.transitions.gain],7);
 eq('B'+y,'B'+r);eq('F'+y,guarded('C'+r+':F'+r,4,'SUM(C'+r+':F'+r+')'));
 for(const [j,t]of [`C${r}+E${r}`,`D${r}+E${r}`,`F${y}-F${r}`].entries())eq(L[j+2]+y,`IF(AND(ISNUMBER(F${y}),F${y}>0),(${t})/F${y},"n.a.")`);
 check('F'+y,x.pairs);check('D'+y,x.all/x.pairs);
});
R('C7:E11').setNumberFormat('0.0%');
memo(12,'MED refers to PubMed records in Europe PMC. Either counts each pair once.');
memo(13,'The article cohort denominator is the 25 in-list links among 975 papers.');
memo(14,'Editorial records come from Ursić et al. (OSF mw3uh).');
memo(15,'Below, the single-target rule keeps one notice per correction code.');
memo(16,'Lost and gained count reference links after reversing the same input arrays.');
chart(7,11,['C','D','E'],['#93BECB',rust,teal],true,false,1.0);
section(27,'Effect of reversing the order of Crossref updates','Q');
head(28,['Sample','One target','Reversed','Net change','All targets']);head(28,['Extra links','Multiple','Changed','Share'],7);
for(let i=0;i<d.samples.length;i++){const r=22+i,j=29+i;
 for(const [c,e]of Object.entries({B:'B'+r,C:'H'+r,D:'I'+r,E:guarded('C'+j+':D'+j,2,'D'+j+'-C'+j),F:guarded('D'+r+':E'+r,2,'SUM(D'+r+':E'+r+')'),H:`IF(AND(ISNUMBER(F${j}),ISNUMBER(C${j})),F${j}-C${j},"n.a.")`,I:'J'+r,J:'K'+r,K:`IF(I${j}>0,J${j}/I${j},"n.a.")`}))eq(c+j,e);
 check('H'+j,d.samples[i].gains);
}
R('K29:K33').setNumberFormat('0.0%');line(34,'Q','Extra links compares all targets with one target in the received order. The share uses only papers with multiple targets. Zero denominators are marked n.a.');
tab('Catalogues','Figure 4   /   Overlap between two search routes','Five additional communication journals. The unit is a prefixed notice. A publisher-supported link is recorded separately from a proposed match.',39,
'Prefixes, title proposals and structured links by journal','study.json → journals, extension group. See Figure_4_journals.csv for the initial six journals.');
section(5,'Notices by retrieval route');head(6,['Route','Notices','Share','By title','By index']);
const routes=['Title only','Both','Index only','Neither'];
const js=d.journals.filter(x=>x.group==='extension');
head(21,['Journal code','Records','Prefixed','Title','Index']);head(21,['Both','Supported','Title only','Index only','Neither'],7);
js.forEach((x,i)=>{const r=22+i,id=['HCR','CCC','IJPOR','JP','JMCQ'][i];inputRow(r,[id,x.records,x.prefixed,x.leads,x.typed]);inputRow(r,[x.both,x.supported],7);
 eq('J'+r,guarded('E'+r+',H'+r,2,'E'+r+'-H'+r));eq('K'+r,guarded('F'+r+',H'+r,2,'F'+r+'-H'+r));eq('L'+r,guarded(`D${r}:F${r},H${r}`,4,`D${r}-E${r}-F${r}+H${r}`));
 line(30+i,'Q',id+'     '+x.journal);
});
sum(27,'Five journals','L');for(const c of 'CDEFHIJKL')eq(c+27,guarded(c+'22:'+c+'26',5,'SUM('+c+'22:'+c+'26)'));
routes.forEach((x,i)=>{const r=7+i;R('B'+r).values=[[x]];eq('C'+r,'JHKL'[i]+'27');eq('D'+r,`IF(AND(ISNUMBER(C${r}),ISNUMBER(D27),D27>0),C${r}/D27,"n.a.")`);R('E'+r+':F'+r).values=[[[1,1,0,0][i],[0,1,1,0][i]]];check('C'+r,[23,3,8,8][i]);});
sum(11,'Prefixed notices','D');eq('C11','D27');eq('D11',guarded('D7:D10',4,'SUM(D7:D10)'));R('D7:D11').setNumberFormat('0.0%');
memo(13,'The last two columns mark membership in each route.');memo(14,'A value of 1 means the notice was found using that route.');
memo(16,'The index count refers to the structured links in the catalogue.');memo(17,'Counts below retain the record for which the publisher page was unavailable.');
section(29,'Journal key','Q');line(36,'Q','Supported counts title matches backed by publisher material. Pages were inspected with AI assistance. Independent recoding is pending.');
chart(7,10,['C'],[teal]);
tab('Genres','Figure 5   /   Agreement across representations','Frontiers in Communication. Count each document once, including the commentary with two typed targets. The four observed combinations appear below.',74,
'Document identifiers and four binary indicators','study.json → documents. Figure_5_genres.csv provides the DOI, XML relation, displayed heading and target evidence.');
section(5,'Observed combinations of indicators');head(6,['Group','XML','Crossref','Title','Page']);head(21,['Document','XML','Crossref','Title','Page']);head(21,['DOI'],7);head(21,['Heading'],12);
d.documents.forEach((x,i)=>{const y=22+i;inputRow(y,[x.id,+!!x.typed_targets,+!!x.crossref,+!!x.title_leads,+['correction','erratum'].includes(x.html_type)]);
 line(y,'K',x.doi,blue,10,false,'H');line(y,'Q',x.html_type,blue,10,false,'M');});
head(12,['Group','Documents','Share']);['All four','XML and index','Title and page','None'].forEach((t,i)=>{
 R('B'+(7+i)+':F'+(7+i)).values=[[t,...[[1,1,1,1],[1,1,0,0],[0,0,1,1],[0,0,0,0]][i]]];const y=13+i;eq('B'+y,'B'+(7+i));const cond=Array.from('CDEF',c=>`${c}22:${c}71,${c}${7+i}`).join(',');
 eq('C'+y,guarded('C22:F71',200,`COUNTIFS(${cond})`));eq('D'+y,`IF(AND(ISNUMBER(C${y}),COUNTA(B22:B71)>0),C${y}/COUNTA(B22:B71),"n.a.")`);check('C'+y,[46,2,1,1][i]);
});
sum(17,'Observed','D');eq('C17',guarded('C13:C16',4,'SUM(C13:C16)'));eq('D17',guarded('D13:D16',4,'SUM(D13:D16)'));R('D13:D17').setNumberFormat('0.0%');
line(73,'Q','A value of 1 marks a typed XML pair, a Crossref link, a title proposal or a displayed correction or erratum, respectively. A value of 0 marks absence.');
chart(13,16,['C'],[teal]);
tab('Web links','Section 5, S1   /   Evidence in each direction','Each of 26 article–notice pairs contributes two observations. Unknown means evidence was insufficient to assess that direction.',51,
'Pair-level evidence codes','study.json → pages. Navigation_directions.csv records both DOIs, the sampling stratum and the two evidence codes.');
section(5,'Counts by evidence class');head(6,['Class','From paper','From notice','Both ways','Code']);
head(21,['Pair','Crossref','From paper','From notice']);line(21,'K','Article DOI',ink,10,true,'H');line(21,'Q','Notice DOI',ink,10,true,'M');
d.pages.forEach((x,i)=>{const y=i+22;inputRow(y,[x.id,x.cr,x.article,x.notice]);line(y,'K',x.source,blue,9.5,false,'H');line(y,'Q',x.target,blue,9.5,false,'M')});
['direct','indexed','mention','indirect','not_seen','unknown'].forEach((t,i)=>{
 const r=i+7;R('B'+r).values=[[['Direct HTML','Indexed copy','Text mention','Indirect','Not observed','Unknown'][i]]];R('F'+r).values=[[t]];
 for(const [c,b]of [['C','D'],['D','E']])eq(c+r,`IF(COUNTA(${b}22:${b}47)=26,COUNTIF(${b}22:${b}47,F${r}),"n.a.")`);
 eq('E'+r,guarded('C'+r+':D'+r,2,'SUM(C'+r+':D'+r+')'));check('E'+r,[14,8,1,22,4,3][i]);
});
sum(13,'Directions','E');for(const c of 'CDE')eq(c+13,guarded(c+'7:'+c+'12',6,'SUM('+c+'7:'+c+'12)'));
memo(15,'From paper looks for the notice. From notice looks for the paper.');memo(16,'The total counts observations, including the unknowns.');memo(17,'Only a subset of archived pages supported a second parser check.');R('E6').values=[['Total']];
chart(7,12,['C','D'],[teal,rust]);
tab('Runtime','Table S25   /   Title matching time','Elapsed milliseconds per run, including file input. The same nested samples were timed in alternating method order after one warm-up per method.',43,
'Individual wall-clock measurements in milliseconds','study.json → scale. Twelve runs per method and size. Memory was measured in a separate pass.');
section(5,'Median elapsed time by catalogue size');head(6,['Records','Scan (ms)','Index (ms)','Saved (ms)','Saved (%)']);
head(21,['Method','Records','Run 01','Run 02','Run 03']);head(21,Array.from({length:9},(_,i)=>'Run '+String(i+4).padStart(2,'0')),7);
d.scale.forEach((x,i)=>{const y=7+i;
 for(const [j,k] of ['nested','indexed'].entries()){const r=22+2*i+j,run=x[k].runs;inputRow(r,[j?'Index':'Scan',x.n,...run.slice(0,3)]);inputRow(r,run.slice(3),7);
 eq(L[j+2]+y,guarded('D'+r+':F'+r+',H'+r+':P'+r,12,'MEDIAN(D'+r+':F'+r+',H'+r+':P'+r+')'));check(L[j+2]+y,x[k].t);}
 eq('B'+y,'C'+(22+2*i));eq('E'+y,guarded('C'+y+':D'+y,2,'C'+y+'-D'+y));eq('F'+y,`IF(AND(ISNUMBER(E${y}),C${y}>0),E${y}/C${y},"n.a.")`);
});
R('C7:E12').setNumberFormat('0.0');R('F7:F12').setNumberFormat('0.0%');R('B7:B12').setNumberFormat('#,##0');R('D22:P33').setNumberFormat('0.0000');
memo(14,'Saved is scan time minus indexed time. Percentages use scan time.');memo(15,'A negative result means scanning was faster.');memo(16,'These are timed software runs. They do not measure editorial labour.');
section(35,'Peak traced allocations in MiB','Q');head(36,['Records','Scan','Index','Added MiB']);d.scale.forEach((x,i)=>{const y=37+i;eq('B'+y,'B'+(7+i));inputRow(y,[x.nested.mb,x.indexed.mb],2);eq('E'+y,guarded('C'+y+':D'+y,2,'D'+y+'-C'+y));});R('C37:E42').setNumberFormat('0.00');
chart(7,12,['C','D'],[rust,teal],false,false);
tab('Archive','Figure 2   /   Archived passages','Live Science, article ending 143319. The five early captures precede the first notice. Subsequent captures are split at the second MED date.',41,
'Observations in 17 captures   /   dates in UTC and exact occurrence counts','Figure_2_archive.csv and examples/archive/probes.csv. The archive file records the replay URL of every copy.');
section(5,'Copies with each observation');
head(6,['Period','Copies','Editor note','First link','Old estimate']);
head(21,['Capture','Day UTC','Period','Paper link','Editor note']);
head(21,['First link','Ref. prior','Ref. new','Link 2','Est. prior','Est. new'],7);
for(const c of ['K','L','M'])R(c+'21:'+c+'38').format.columnWidth=12.5;
d.captures.forEach((x,i)=>{
 const y=i+22;inputRow(y,[x.id,x.utc.slice(0,10),x.utc<'2024-12-15'?'Before 1':x.utc<'2025-07-03'?'Between':'After 2',+x.paper,+x.note]);
 inputRow(y,[+x.link1,+x.reference_before,+x.reference_after,+x.link2,+x.estimate_before,+x.estimate_after],7);
});
['Before 1','Between','After 2'].forEach((v,i)=>{
 const r=7+i;R('B'+r).values=[[v]];eq('C'+r,'COUNTIF(D22:D38,B'+r+')');
 for(const [a,b] of [['D','F'],['E','H'],['F','L']])eq(a+r,guarded(b+'22:'+b+'38',17,'COUNTIFS(D22:D38,B'+r+','+b+'22:'+b+'38,">0")'));
 check('C'+r,[5,9,3][i]);check('F'+r,[0,9,3][i]);
});
sum(10,'All captures','F');for(const c of 'CDEF')eq(c+10,guarded(c+'7:'+c+'9',3,'SUM('+c+'7:'+c+'9)'));check('D10',12);
memo(12,'The first link is counted twice in each of the later 12 copies.');
memo(13,'The chart counts copies with a hit, not individual occurrences.');
memo(15,'No capture contains the second link or the revised estimate.');
memo(16,'There can be unobserved edits between captures.');
line(40,'Q','Reference amount  42,000 → 420,000 ng/day     /     Transfer estimate  34,700 → 7,900 ng/day     /     Both values in each pair are searched.');
chart(7,9,['C','D','E','F'],[blue,teal,'#766397',rust]);
tab('External','Figure 3D   /   Published manual observations','Only records explicitly coded as showing several corrections are included below. A bare “yes” in the full dataset does not specify a count.',177,
'Article-level records   /   153 papers with more than one displayed correction','Adapted from W. Hepkema (2026), doi.org/10.5281/zenodo.21133475, CC BY 4.0. See Figure_3_marked.csv for all fields.');
section(5,'Distinct notice DOIs retrieved per paper');
head(6,['Index','At least two','Below two','Total','Share']);
head(21,['Observation','Crossref','MED','Union','Prior sample']);
line(21,'K','Article DOI',ink,10,true,'H');line(21,'Q','One specified notice',ink,10,true,'L');
for(const [i,x]of d.marked.entries()){
 const r=i+22;inputRow(r,[x.published_visibility,+x.crossref,+x.med,+x.union,+x.prior_overlap]);
 line(r,'K',x.article_doi,blue,9,false,'H');line(r,'Q',x.notice_doi,blue,9,false,'L');
}
for(const [i,k] of ['Crossref','MED','Union'].entries()){
 const r=i+7,c='CDE'[i],a=c+'22:'+c+'174';R('B'+r).values=[[k]];
 eq('C'+r,guarded(a,153,'COUNTIF('+a+',">=2")'));eq('D'+r,guarded(a,153,'COUNTIF('+a+',"<2")'));
 eq('E'+r,guarded('C'+r+':D'+r,2,'SUM(C'+r+':D'+r+')'));
 eq('F'+r,'IF(AND(ISNUMBER(E'+r+'),E'+r+'>0),C'+r+'/E'+r+',"n.a.")');
 check('C'+r,[130,115,133][i]);check('E'+r,153);
}
R('F7:F9').setNumberFormat('0.0%');section(11,'Union after removing prior query inputs');
head(12,['Subset','At least two','Below two','Papers','Share']);
R('B13').values=[['New to study']];
for(const [c,test] of [['C','>=2'],['D','<2']])eq(c+'13',guarded('E22:F174',306,'COUNTIFS(E22:E174,"'+test+'",F22:F174,0)'));
eq('E13',guarded('C13:D13',2,'SUM(C13:D13)'));eq('F13','IF(AND(ISNUMBER(E13),E13>0),C13/E13,"n.a.")');
check('C13',128);check('E13',148);R('F13').setNumberFormat('0.0%');
memo(15,'Earlier page counts and current DOI sets can differ in scope.');
memo(16,'Equal counts do not verify every notice identity.');
chart(7,9,['C','D'],[teal,rust]);
tab('Identifiers','Figure 5D   /   Conflicting destinations','Each of two corrections points to two distinct candidates. A one denotes support for that candidate from the specified representation.',40,
'Raw DOI values and comparisons   /   D057 and M040','Figure_5_identifiers.csv. The route and title checks require both candidate records. They do not adjudicate a true target.');
section(5,'Candidate supported by each field');
head(6,['Representation','Exercise','Adolescence','Riboflavin','Dialysis']);
['XML link','Index retrieval','PDF destination','PDF print','Page button','Embedded DOI','Normalized title'].forEach((t,i)=>R('B'+(7+i)).values=[[t]]); 
for(const [i,x]of d.forks.entries()){
 const base=21+i*9;
 line(base,'F',x.id+'    /    '+x.doi,teal,11,true);
 const values=[x.link,x.link_routes,x.annotation,x.printed,x.button,x.embedded,x.link_title];
 for(const [j,v]of values.entries()){
  const y=base+1+j;eq('B'+y,'B'+(7+j));line(y,'F',v,blue,9.8,false,'C');
  if(j===1||j===6)line(y,'L',j===1?x.object_routes:x.object_title,blue,10,false,'H');
 }
 line(base,'L','Embedded candidate',ink,10,true,'H');
 for(let q=0;q<=1;q++){
  const col='CDEF'[2*i+q],key='C'+(base+(q?6:1));
  for(let j=0;j<7;j++){
   const ref=(q&&(j===1||j===6)?'H':'C')+(base+1+j);
   const test=j===1?'"Crossref+MED"':j===6?'"equal"':key;
   eq(col+(7+j),'IF(OR('+ref+'="",'+key+'=""),"n.a.",IF('+ref+'='+test+',1,0))');
   check(col+(7+j),j===1?1-q:j===6?q:+(values[j]===(q?x.embedded:x.link)));
  }
 }
}
memo(15,'Each row represents evidence from a different field or route.');
memo(16,'Rows may share the same underlying metadata.');
chart(7,13,['C','D','E','F'],['#A04A11',teal,'#D99A54',blue],false,false);
tab('PDF links','Section 5, S1   /   Page geometry and two-line sensitivity','Counts describe printed non-self identifiers on the first page. “Joined” applies the full-format restriction after the post hoc line join.',446,
'Page counts and same-point checks in a second reader','Navigation_rules.csv and Navigation_reader.csv. The two groups are disjoint. Each original token contributes one point and each joined piece another.');
section(5,'Comparison of printed and linked DOIs by rule');
head(6,['Set and rule','Unequal','Equal','No link','Assessed']);
head(21,['Set and rule','Included','No link','Multiple','Equal']);head(21,['Unequal','Assessed','Documents'],7);
for(const [i,x]of d.screen.entries()){
 const r=7+i, y=22+i;
 inputRow(y,[x.set_size+' / '+['All','Format','Joined'][i%3],x.included,x.no_link,x.multiple,x.same]);
 inputRow(y,[x.different,x.assessed,x.documents],7);
 for(const [a,c]of [['B','B'],['C','H'],['D','F'],['E','D']])eq(a+r,'IF('+c+y+'="","n.a.",'+c+y+')');
 eq('F'+r,guarded('C'+r+':D'+r,2,'SUM(C'+r+':D'+r+')'));check('F'+r,x.assessed);check('C'+r,x.different);
}
section(29,'Resolver action observed at each tested centre','Q');
head(30,['File','Set','Word','Part','Comparison']);line(30,'K','Stored rectangles',ink,10,true,'H');line(30,'Q','Apple PDFKit',ink,10,true,'L');
for(const [i,x] of d.reader.entries()){
 const r=i+31;inputRow(r,[x.file,+x.group,+x.word,+x.part,x.result]);line(r,'K',x.projected||'—',blue,9.5,false,'H');line(r,'Q',x.pdfkit||'—',blue,9.5,false,'L');
}
head(15,['Sites checked','Same DOI','Both empty','Different','Total']);
R('B16').values=[['PDFKit comparison']];
for(const [c,key,n] of [['C','equal',401],['D','both_empty',11],['E','unequal',0]]){
 eq(c+16,'IF(COUNTA(F31:F442)=412,COUNTIF(F31:F442,"'+key+'"),"n.a.")');check(c+16,n)
}
eq('F16',guarded('C16:E16',3,'SUM(C16:E16)'));check('F16',412);
chart(7,12,['C'],[rust]);
tab('Digests','News   /   A worklist for published digests','The 25 retrieved notices come from 639 page–DOI items in 145 digests. A review candidate does not establish a reporting error.',64,
'Notice-level evidence   /   day precision is retained only when supplied','News_digest.csv, Notice_inspections.csv and Phrase_checks.csv. Figures and references require separate interpretation.');
section(5,'Candidates by discovery route');
head(6,['Index','Notices','Share']);
head(21,['Item','Route','Story date','MED date','Crossref']);head(21,['Source'],7);line(21,'K','Subject of change',ink,10,true,'I');line(21,'Q','Notice DOI',ink,10,true,'L');
R('C21:C46').format.columnWidth=18.9;R('H21:H46').format.columnWidth=22.6;
for(const [i,x] of d.checks.entries()){
 const y=i+22,j=d.alerts.find(v=>v.item_id===x.item_id);
 inputRow(y,[x.item_id,j.route,x.published,x.med_day||'—',x.cr_date]);
 inputRow(y,[x.source.replace('_',' ')],7);line(y,'K',x.change,blue,9.4,false,'I');line(y,'Q',x.notice_doi,blue,9.4,false,'L');
}
for(const [i,key]of ['Crossref+MED','Crossref','MED'].entries()){
 const r=i+7;R('B'+r).values=[[key]];eq('C'+r,'IF(COUNTA(C22:C46)=25,COUNTIF(C22:C46,B'+r+'),"n.a.")');
 eq('D'+r,'IF(AND(ISNUMBER(C10),C10>0),C'+r+'/C10,"n.a.")');check('C'+r,[16,7,2][i])
}
sum(10,'All routes','D');eq('C10',guarded('C7:C9',3,'SUM(C7:C9)'));check('C10',25);R('D7:D9').setNumberFormat('0.0%');
section(12,'Exact wording in saved paragraphs');head(13,['Status','Earlier','Revised','Neither','Both']);
head(49,['Item','Probe','Earlier','Revised','Nested']);head(49,['Outcome'],7);
for(const [i,p] of d.probes.entries()){const y=50+i;inputRow(y,[p.item_id,p.probe_id,+p.prior,+p.revised,+p.nested]);inputRow(y,[p.result],7)}
R('B14').values=[['Phrase checks']];
for(const [i,st] of ['before','after','neither','both'].entries()){
 const c='CDEF'[i];eq(c+14,'IF(COUNTA(H50:H59)=10,COUNTIF(H50:H59,"'+st+'"),"n.a.")');check(c+14,[1,1,8,0][i]);
}
memo(16,'Four notice texts were unavailable. All remain in the worklist.');
line(48,'Q','Ten probes on nine pages   /   a phrase inside the other phrase does not contribute an additional match.',teal,11,true);
chart(7,9,['C'],[teal]);
tab('Added links','Figure 3E   /   The cost of keeping every notice','The comparator retained one eligible DOI per alerted paper. Every row below is an additional pair from those same Crossref arrays, in received order.',252,
'229 additional candidate pairs   /   222 source papers','Added_pairs.csv. The reference names one notice per paper. An unlisted relation can still be valid.');
section(5,'Additional pairs and reciprocal evidence');
head(6,['Reference set','Added pairs','Crossref','Both indexes','MED']);
head(21,['Reference set','Position','Crossref','Both indexes','MED']);
line(21,'K','Article DOI',ink,10,true,'H');line(21,'Q','Additional notice DOI',ink,10,true,'L');
for(const [i,x] of d.added_pairs.entries()){
 const r=22+i;inputRow(r,[x.specified?'Specified':'Unlisted',x.received,+x.reciprocal_crossref,+x.reciprocal_both,+x.reciprocal_med]);
 line(r,'K',x.article_doi,blue,9,false,'H');line(r,'Q',x.notice_doi,blue,9,false,'L');
}
for(const [i,k] of ['Specified','Unlisted'].entries()){
 const r=i+7;R('B'+r).values=[[k]];
 eq('C'+r,guarded('C22:C250',229,'COUNTIF(B22:B250,B'+r+')'));
 for(const c of 'DEF')eq(c+r,guarded(c+'22:'+c+'250',229,'SUMIF(B22:B250,B'+r+','+c+'22:'+c+'250)'));
 check('C'+r,[90,139][i]);check('D'+r,[90,137][i]);check('E'+r,[85,91][i]);
}
sum(9,'All additions','F');for(const c of 'CDEF')eq(c+'9',guarded(c+'7:'+c+'8',2,'SUM('+c+'7:'+c+'8)'));
check('C9',229);check('E9',176);
section(11,'Position in the received list');
head(12,['Reference set','Second','Third or later','Total','Rows']);
for(const [i,k] of ['Specified','Unlisted'].entries()){
 const r=i+13;R('B'+r).values=[[k]];
 for(const [c,test]of [['C','=2'],['D','>2']])eq(c+r,guarded('C22:C250',229,'COUNTIFS(B22:B250,B'+r+',C22:C250,"'+test+'")'));
 eq('E'+r,guarded('C'+r+':D'+r,2,'SUM(C'+r+':D'+r+')'));
 eq('F'+r,'IF(AND(ISNUMBER(E'+r+'),E'+r+'=C'+(i+7)+'),"OK","Review")');
 check('C'+r,[89,133][i]);check('E'+r,[90,139][i]);
}
memo(16,'Reciprocal means both directions identify the same endpoints.');
memo(17,'The order test leaves the set of distinct pairs unchanged.');
chart(7,8,['C','D','E'],[ink,teal,rust]);
tab('Status','Tables S17 and S18   /   Checking the same two identifiers','The groups come from three MED queries. Both endpoints were given to the software. Counts measure recorded labels, without assuming a definitive status.',619,
'595 supplied pairs   /   grouped by the MED relation to the source paper','study.json → status_extension. Crossref can supply several labels on one pair. Consult status_check.py for row-level evidence.');
section(5,'Same-pair checks by publication type');
head(6,['MED group','Correction','Status','Pair flag','Pairs']);
head(21,['MED group','Correction','Status','Pair flag','Paper flag']);
line(21,'K','Article DOI',ink,10,true,'H');line(21,'Q','Notice DOI',ink,10,true,'L');
const showGroup={retraction:'Retraction',concern:'Concern',erratum:'Erratum'};
for(const [i,x]of d.status_extension.entries()){
 const r=i+22;inputRow(r,[showGroup[x.group],+x.cr_correction,+x.cr_status,+x.signal,+x.article_warning]);
 line(r,'K',x.article_doi,blue,9,false,'H');line(r,'Q',x.notice_doi,blue,9,false,'L');
}
for(const [i,[k,label]]of Object.entries(showGroup).entries()){
 const r=i+7;R('B'+r).values=[[label]];
 const z=d.status.extension.by_group[k];
 for(const [c,key] of [['C','cr_correction'],['D','cr_status'],['E','signal']]){
  eq(c+r,guarded(c+'22:'+c+'616',595,'SUMIF(B22:B616,B'+r+','+c+'22:'+c+'616)'));check(c+r,z[key]);
 }
 eq('F'+r,guarded('C22:C616',595,'COUNTIF(B22:B616,B'+r+')'));check('F'+r,z.n);
}
sum(10,'All groups','F');for(const c of 'CDEF')eq(c+'10',guarded(c+'7:'+c+'9',3,'SUM('+c+'7:'+c+'9)'));
check('F10',595);check('E10',d.status.extension.all.signal);
section(12,'How to read the labels');
memo(13,'Correction and Status refer to Crossref in either direction.');
memo(14,'A pair can contribute to both columns.');
memo(15,'Pair flag compares the labels on the same two records.');
memo(16,'Paper flag can refer to another notice about that article.');
memo(17,'An unmarked pair may have incomplete relation fields.');
chart(7,9,['C','D','E'],[ink,teal,rust]);
tab('Editorial','Table S19   /   Tracing an editorial prompt to its notice','A paper may have several notices. A pair may occur in several records. The two recovery rates below have different denominators.',38,
'Six methods using the same 186 article identifiers','Ursić et al. (2026), osf.io/mw3uh, CC BY-SA 4.0. Counts from prompt_check.py. NoticeTrace was not used by the original editors.');
section(5,'Specified notices retrieved');
head(6,['Method','Pair rate','Row rate','Missing','Unlisted']);
head(21,['Method','Alerts','Candidates','Pair hits','Row hits']);head(21,['Pairs','Rows','New pairs','Lost pairs','No overlap'],7);
const methods={single:'Single',reverse:'Reversed',two:'First two',crossref:'Crossref',med:'MED',union:'Union'};
for(const [i,r]of d.prompts.method.entries()){
 const y=7+i,x=22+i;
 inputRow(x,[methods[r.method],r.alert_articles,r.candidates,r.matched_pairs,r.represented_rows]);
 inputRow(x,[d.prompts.source_pairs,d.prompts.eligible,r.gained_vs_single,r.lost_vs_single,r.previously_unqueried_pairs],7);
 eq('B'+y,'B'+x);
 for(const [c,a,b] of [['C','E','H'],['D','F','I']]){
  const item=a+x,base=b+x;
  eq(c+y,'IF(AND(COUNT('+item+','+base+')=2,'+base+'>0),'+item+'/'+base+',"n.a.")');
 }
 eq('E'+y,guarded('H'+x+',E'+x,2,'H'+x+'-E'+x));
 eq('F'+y,guarded('D'+x+':E'+x,2,'D'+x+'-E'+x));
 check('C'+y,r.matched_pairs/d.prompts.source_pairs);check('D'+y,r.represented_rows/d.prompts.eligible);check('E'+y,r.missing);check('F'+y,r.unlisted);
}
R('C7:D12').setNumberFormat('0.0%');
memo(14,'Single and Reversed use the citecheck update classifier.');
memo(15,'First two and Crossref take two or all eligible targets.');
memo(16,'The union merges duplicate pairs across both sources.');
memo(17,'All six methods retrieved both notices followed by edits.');
section(29,'Reading the denominators','Q');
line(30,'Q','One row with a web link and one with the same DOI on both sides were excluded. The remaining 228 rows specify 196 distinct pairs.');
line(31,'Q','Alerts count article identifiers. Candidates count distinct pairs. New and lost pairs compare exact matches with the Single rule, using the same article DOIs.');
line(32,'Q','No overlap counts matches among 190 pairs after setting aside four articles included in earlier queries. This column uses the same search results.');
line(33,'Q','Unlisted candidates are absent from this reference set. Their relevance requires separate examination. Results are based on index records from 22 December 2026.');
line(34,'Q','The two recorded changes concerned a reference and the citing text. The study measures present retrieval of historical records, without observations of software use.');
line(35,'Q','OSF projections are adapted under CC BY-SA 4.0. See docs/editorial-prompts.md for source credits, eligibility, methods and the separate decision check.');
chart(7,12,['C','D'],[ink,teal],true,false,1.0);
tab('Mentions','Table S20   /   Research mentions in 400 science news stories',
'Fifty stories per outlet. Bars divide the recorded research mentions at each outlet by DOI eligibility and the original study link code.',39,
'News stories, research mentions and candidate notices','Fleerackers et al. (2022), Harvard Dataverse 10.7910/DVN/WNDOFL v2.1, CC0. Current lookup by NoticeTrace.');
section(5,'Shares of all mentions within each outlet');
head(6,['News outlet','DOI + link','DOI, no link','Other ID','Mentions']);
head(21,['News outlet','Stories','With mention','Mentions','DOI rows']);
head(21,['DOI + link','DOI, no link','Candidates','No link¹','Stories²','DOI stories'],7);
const coded=d.mentions.outlets;
for(const [i,v]of coded.entries()){
 const y=i+7,x=i+22;
 if(i===8){
  sum(x,'All outlets','M');
  for(const k of 'CDEFHIJKLM')eq(k+x,guarded(k+'22:'+k+'29',8,'SUM('+k+'22:'+k+'29)'));
  R('B15:F15').format.fill=light;R('B15:F15').format.font=T(ink,10,true);
 }else{
  inputRow(x,[v.outlet,v.stories,v.mention_stories,v.mentions,v.doi_mentions]);
  inputRow(x,[v.linked,v.unlinked,v.candidates,v.unlinked_candidates,v.candidate_stories,v.doi_stories],7);
 }
 eq('B'+y,'B'+x);
 eq('F'+y,guarded('E'+x,1,'E'+x));
 for(const [k,expr,expected]of [['C','H'+x,v.linked],['D','I'+x,v.unlinked],['E','E'+x+'-F'+x,v.mentions-v.doi_mentions]]){
  eq(k+y,'IF(AND(COUNT(E'+x+':F'+x+',H'+x+':I'+x+')=4,E'+x+'>0,F'+x+'=H'+x+'+I'+x+',E'+x+'>=F'+x+'),('+expr+')/E'+x+',"n.a.")');
  check(k+y,expected/v.mentions);
 }
 check('F'+y,v.mentions); check('J'+x,v.candidates);check('K'+x,v.unlinked_candidates);
}
R('C7:E15').setNumberFormat('0.0%');
memo(16,'Link refers to the published coding. A press release could qualify.');
memo(17,'Other ID includes identifiers outside the DOI intake rule.');
section(32,'How to read the comparison','Q');
line(33,'Q','¹ Candidate rows with no study link recorded. ² Distinct stories containing at least one candidate. Every candidate row in this sample has one notice.');
line(34,'Q','The chart uses all mentions. A single paper can occur in several stories. The 467 DOI rows identify 451 distinct papers, of which 99 occur only without coded links.');
line(35,'Q','The two earlier coders reconciled their records before publication. The 2026 lookup uses the recorded identifiers. No coding of notice relevance is assumed.');
line(36,'Q','Use mentions/coverage.html to inspect the four unlinked cases in the replay. No later HTML evidence enters this historical comparison.');
line(37,'Q','Data and field definitions in docs/coded-mentions.md. Outlet labels follow the public dataset. Values in the upper panel use the counts immediately below.');
chart(7,14,['C','D','E'],[blue,rust,'#9DB5C3'],true,false,1.0);
tab('Excerpts','Figure 6A    /    Finding the cited source within a story',
'The 339 searches each include competing excerpts. The same passage can be the published assignment for more than one paper.',39,
'Searches and candidates in the eight outlets','Fleerackers et al. (2022), CC0. Article titles from Crossref. Values in Figure_6_outlets.csv use all eligible searches.');
section(5,'Fraction assigned on the first choice');head(6,['News outlet','Uniform','Overlap','BM25','Queries']);
head(21,['News outlet','Stories','Queries','Choices','Expected']);head(21,['Overlap','Held','BM25','Held','In list','Shown','List share¹'],7);
let byOutlet=[...d.outlet_scores];
for(const [i,v]of [...byOutlet,d.passage_retrieval.strata[0]].entries()){
 const y=i+7,x=i+22;
 if(i===8){
  sum(x,'All outlets','N'); for(const k of 'CDEFHIJKLM')eq(k+x,guarded(k+'22:'+k+'29',8,'SUM('+k+'22:'+k+'29)'));
  R('B15:F15').format.fill=light; R('B15:F15').format.font=T(ink,10,true);
 }else{
  inputRow(x,[v.group,v.stories,v.queries,v.choices,v.uniform_hits]);inputRow(x,[v.overlap_assigned,v.overlap_withheld,v.bm25_assigned,v.bm25_withheld,v.bm25_second,v.bm25_opened],7);
 }
 eq('B'+y,'B'+x);
 eq('F'+y,guarded('D'+x,1,'D'+x));
 for(const [c,k]of [['C','F'],['D','H'],['E','J']])eq(c+y,'IF(AND(COUNT('+k+x+',D'+x+')=2,D'+x+'>0),'+k+x+'/D'+x+',"n.a.")');
 eq('N'+x,'IF(AND(COUNT(M'+x+',E'+x+')=2,E'+x+'>0),M'+x+'/E'+x+',"n.a.")');
 check('D'+y,v.overlap_assigned/v.queries);check('E'+y,v.bm25_assigned/v.queries);check('N'+x,v.bm25_opened/v.choices);
}
R('C7:E15').setNumberFormat('0.0%');R('N22:N30').setNumberFormat('0.0%');R('F22:F30').setNumberFormat('0.00');
memo(16,'Small outlets include as few as four searches. No outlet is ranked.');
memo(17,'Uniform is the expectation from a random choice within each story.');
section(32,'Interpretation of displayed positions','Q');
line(33,'Q','¹ Positions shown in lists of up to two, divided by the number of available positions across searches. This ratio does not measure labour or time.');
line(34,'Q','Held counts absent titles, zero scores and ties for each rule. In list counts queries with an assigned passage among the BM25 suggestions.');
line(35,'Q','Expected is the sum of uniform selection probabilities, rounded to four decimals by outlet. A second tab compares selections in the three distinct tasks.');
line(36,'Q','The source file is a projection of the previously published assignments. Passage text is omitted. See docs/passage-retrieval.md and Table S22.');
chart(7,14,['C','D','E'],['#94A3BC','#7549BC','#2759D6'],true,false,1.0);
tab('Choices','Table 4    /    Reading past the first candidate',
'Three separate comparisons use coded excerpts, linked sections and paragraphs with explicit citations. Each task has its own unit and reference.',38,
'Counts by method within each task','Table_4.csv, passage, section and Primer checks. First, Other and Held partition each set of searches.');
section(5,'Share of searches reaching the reference');
head(6,['Task and method','First','With ties¹','In list','Queries']);
head(21,['Task and method','First','Other','Held','With ties¹']);head(21,['In list','Shown','Possible','Additional','Extra read²','No match³'],7);
for(const [i,row]of d.tables['4'].slice(1).entries()){
 const y=i+7,x=i+22,[key,n,ok,no,hold,tie,inList,shown]=row;
 const info=i<2?d.passage_retrieval.strata[0]:i<4?d.section_retrieval.masked.strata[0]:d.primer_retrieval.strata[0];
 const label=['Excerpts · terms','Excerpts · BM25','Sections · terms','Sections · BM25','Primers · terms','Primers · BM25'][i];
 inputRow(x,[label,ok,no,hold,Number(tie)]);inputRow(x,[inList,shown,info.choices],7);
 eq('B'+y,'B'+x);eq('F'+y,guarded('C'+x+':E'+x,3,'SUM(C'+x+':E'+x+')'));
 for(const [c,k]of [['C','C'],['D','F'],['E','H']])eq(c+y,'IF(AND(COUNT('+k+x+',F'+y+')=2,F'+y+'>0),'+k+x+'/F'+y+',"n.a.")');
 eq('K'+x,guarded('C'+x+',H'+x,2,'H'+x+'-C'+x));
 eq('L'+x,guarded('C'+x+':D'+x+',I'+x,3,'I'+x+'-C'+x+'-D'+x));
 eq('M'+x,guarded('F'+y+',H'+x,2,'F'+y+'-H'+x));
 for(const [j,ref]of [['C'+y,ok/n],['D'+y,Number(tie)/n],['E'+y,inList/n],['K'+x,inList-ok],['L'+x,shown-ok-no],['M'+x,n-inList]])check(j,ref);
}
R('C7:E12').setNumberFormat('0.0%');R('F22:F27').setNumberFormat('0.0');
memo(13,'Terms counts the distinct title terms present in a passage.');
memo(14,'All six denominators include queries without a positive first choice.');
memo(15,'¹ Expected matches if positive ties are split uniformly, rounded to 0.1.');
memo(16,'In list retains entire tied groups within a two-position limit.');
memo(17,'A list may have fewer than two entries or remain empty.');
section(28,'What is gained by expanding the list?','Q');
line(29,'Q','Additional counts queries first reaching the reference in the expanded list. ² Extra read counts additional positions relative to showing a unique positive first choice.');
line(30,'Q','³ No match counts searches where the list misses the reference or remains empty. A different excerpt may still refer to the paper.');
line(31,'Q','See Tables S22, S23 and S26 for eligibility and subgroup comparisons. The three collections have different units, passages, outlets and selection procedures.');
section(32,'A closer look at one disagreement    /    F073','Q');
head(33,['Passage','Tokens','Overlap','BM25','Assigned']);
d.focus.forEach((v,i)=>inputRow(34+i,[v.passage_id,Number(v.tokens),Number(v.overlap),Number(v.bm25),Number(v.coded)]));
R('E34:E36').setNumberFormat('0.000');
line(34,'Q','Both rules prefer P003. The previously coded excerpt is P002, which remains in the list.',slate,10,false,'H');
line(35,'Q','These are the three candidates in story S043. The assignment is hidden during ranking.',slate,10,false,'H');
chart(7,12,['C','D','E'],['#2452C4','#A6B4CC','#097682'],true,false,1.0);
tab('Documents','Figure 6D    /    First choices within individual documents',
'Each query has equal weight in the first column of percentages. Each document has equal weight in the other two. The three tasks have different references.',302,
'BM25 outcomes for the 279 documents, ordered by share within each collection','Figure_6_documents.csv and Table_4.csv. Preserve each collection as a separate block.');
section(5,'Which denominator is appropriate?');
head(6,['Collection','Per query','Per document','All matched','Documents']);
head(11,['Collection','Queries','Matches','Complete¹','Held']);
head(21,['Collection','Document','Queries','Matches','Other']);
head(21,['Held','Match rate','Complete¹'],7);
R('I22:I300').setNumberFormat('0.0%');
const families=['Stories','Digests','Primers'];
let startAt=22;
for(const [i,k] of families.entries()){
 const docs=d.within_document.filter(r=>r.sample===k).sort((u,v)=>v.matched/v.queries-u.matched/u.queries||(u.document<v.document?-1:1));
 const n=docs.length,u=i+7,v=i+12;
 assert.equal(n,[90,145,44][i]);
 const end=startAt+n-1, range=c=>c+startAt+':'+c+end;
 const valid='COUNT('+range('I')+')='+n;
 const total=c=>docs.reduce((a,b)=>a+b[c],0);
 for(const [j,r] of docs.entries()){
  const y=startAt+j;
  inputRow(y,[k,r.document,r.queries,r.matched,r.other]);
  inputRow(y,[r.held],7);
  eq('I'+y,'IF(AND(COUNT(D'+y+':F'+y+',H'+y+')=4,D'+y+'>0,D'+y+'=SUM(E'+y+':F'+y+',H'+y+')),E'+y+'/D'+y+',"n.a.")');
  eq('J'+y,'IF(COUNT(I'+y+')=1,IF(I'+y+'=1,1,0),"n.a.")');
  check('I'+y,r.matched/r.queries);
 }
 R('B'+u).values=[[k]];R('B'+v).values=[[k]];
 for(const [out,col] of [['C','D'],['D','E'],['E','J'],['F','H']])eq(out+v,'IF('+valid+',SUM('+range(col)+'),"n.a.")');
 eq('C'+u,'IF('+valid+',D'+v+'/C'+v+',"n.a.")');
 eq('D'+u,'IF('+valid+',AVERAGE('+range('I')+'),"n.a.")');
 eq('E'+u,'IF('+valid+',AVERAGE('+range('J')+'),"n.a.")');
 eq('F'+u,'IF('+valid+',COUNT('+range('I')+'),"n.a.")');
 check('C'+u,total('matched')/total('queries'));
 check('D'+u,docs.reduce((a,r)=>a+r.matched/r.queries,0)/n);
 check('E'+u,docs.filter(r=>r.matched===r.queries).length/n);
 check('E'+v,[31,135,0][i]);
 check('C'+v,[339,639,394][i]);
 startAt=end+1;
}
assert.equal(startAt,301);
R('C7:E9').setNumberFormat('0.0%');
memo(15,'¹ Complete means every eligible query reached its reference.');
memo(16,'Held queries remain in the denominator of each document.');
memo(17,'Zero complete Primers does not imply zero matched paragraphs.');
chart(7,9,['C','D','E'],['#96A7C5','#2555CC','#0C7782'],true,false,1.0);
wb.recalculate();
for(const {sh,name,y,z,cols,colors,percent,labels,max,start,from,end}of plots){
 const r=a=>sh.getRange(a), g=sh.charts.add('bar',r(start+(y-1)+':'+cols.at(-1)+z));g.setPosition(from,end);
 g.hasLegend=cols.length>1;g.barOptions={direction:'column',grouping:'clustered',gapWidth:80,overlap:0,varyColors:false};
 if(['Excerpts','Choices'].includes(name))g.barOptions={direction:'bar',grouping:'clustered',gapWidth:59,overlap:0,varyColors:false};
 if(name==='Mentions')g.barOptions={direction:'bar',grouping:'stacked',gapWidth:50,overlap:100,varyColors:false};
 if(g.hasLegend){g.legend.position='top';Object.assign(g.legend.textStyle,{fontSize:12,fill:ink,bold:true});}
 g.xAxis.majorGridlines=null;Object.assign(g.xAxis.textStyle,{fontSize:11,fill:ink});
 g.yAxis={min:0,...(max?{max,majorUnit:0.2}:{}),numberFormatCode:percent?'0%':'0',numberFormatSourceLinked:false,majorGridlines:{visible:true,width:.6,fill:'#E4E8F0'},textStyle:{fontSize:11,fill:slate}};
 if(name==='Identifiers'){g.yAxis.max=1;g.yAxis.majorUnit=1;g.yAxis.numberFormatCode='0.0';}
 assert.equal(g.series.items.length,cols.length,name);
 for(const [i,c]of cols.entries()){
  const it=g.series.items[i];it.name=r(c+(y-1)).values[0][0];it.fill=colors[i];
  it.categories=r(start+y+':'+start+z).values.flat().map(String);it.values=r(c+y+':'+c+z).values.flat();
  it.categoryFormula="'"+name+"'!$"+start+'$'+y+':$'+start+'$'+z;it.formula="'"+name+"'!$"+c+'$'+y+':$'+c+'$'+z;it.valuesFormatCode=percent?'0.0%':'0.0';
 }
 if(labels){g.dataLabels.showValue=true;g.dataLabels.visible=true;g.dataLabels.position='outEnd';g.dataLabels.numberFormatCode=percent?'0.0%':'0';g.dataLabels.numberFormatSourceLinked=false;Object.assign(g.dataLabels.textStyle,{fill:ink,bold:true,fontSize:10.5});}
}
function verify(work){
 assert.deepEqual(work.worksheets.items.map(x=>x.name),names);
 for(const [name,c,v]of checks){const got=work.worksheets.getItem(name).getRange(c).values[0][0];assert(Math.abs(got-v)<1e-9,JSON.stringify([name,c,v,got]));}
 for(const p of plots){const charts=work.worksheets.getItem(p.name).charts.items;assert.equal(charts.length,1);const series=charts[0].series.items;assert.equal(series.length,p.cols.length);for(const [i,c] of p.cols.entries()){assert(series[i].formula.includes('$'+c+'$'+p.y));assert(series[i].categoryFormula.includes('$B$'+p.y))}}
}
wb.recalculate();verify(wb);await(await SpreadsheetFile.exportXlsx(wb)).save(output);
const book=await SpreadsheetFile.importXlsx(await FileBlob.load(output));book.recalculate();verify(book);
console.log((await book.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#NAME\\?|#VALUE!|#N/A|#NUM!|#NULL!|#SPILL!',options:{useRegex:true,maxResults:10},maxChars:500})).ndjson);
if(proof)for(const [i,name]of names.entries()){const b=await book.render({sheetName:name,range:'A1:R'+[36,36,26,28,42,40,29,38,35,30,32,32,36,38,38,38,39][i],scale:.48,format:'png'});await fs.writeFile(proof+'/'+i+'.png',new Uint8Array(await b.arrayBuffer()));}
const sample=book.worksheets.getItem('Recovery'),change=a=>sample.getRange(a);
change('F22').values=[[1]];book.recalculate();assert(change('E7').values[0][0]<1);change('C22:F22').values=[[0,0,0,0]];book.recalculate();assert.equal(change('E7').values[0][0],'n.a.');
for(const [name,cell,t]of [['Recovery','D23','E8'],['Genres','C22','C13'],['Web links','E25','E13'],['Runtime','E25','E8'],['Catalogues','F23','C10'],['Added links','E22','E9'],['Status','E22','E10'],['Editorial','E22','C7'],['Mentions','H24','D9'],['Excerpts','D23','C8'],['Choices','D22','E7'],['Documents','D22','C7']]){
 const a=book.worksheets.getItem(name);a.getRange(cell).clear({applyTo:'contents'});book.recalculate();assert.equal(a.getRange(t).values[0][0],'n.a.',name+' / '+t);}
console.log('Checked all summaries, live chart formulas, missing inputs and zero denominators.');
