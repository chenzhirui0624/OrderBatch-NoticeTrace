"""Common styling for self-contained, bilingual offline reports.

The typeface and the small set of monochrome masks are embedded. No outside
stylesheet, font service or icon server is contacted by the browser.
"""

from .assets import FONT, ICONS, NOTICES

BASE = r"""
:root{
 --nt:InterNT,Inter,-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
 --num:"SFMono-Regular",Consolas,"Liberation Mono",monospace;
 --ink:#191d25;--text:#313641;--muted:#5c6473;--soft:var(--muted);--sub:var(--muted);
 --rule:#e3e6eb;--line:var(--rule);--border:#d5d9e2;--paper:#fff;--cool:#f7f8fa;
 --shade:#f6f7f9;--sky:#edf3ff;--accent:#2357d7;--deep:#214eca;--blue:#245ad7;
 --teal:#124f80;--jade:#60728f;--amber:#a23c12;--orange:var(--amber);
 --warm:#fff0e6;--nt-shadow:0 1px 2px #1519250c;--primary:#21252f;
 color-scheme:light
}
body,button,textarea,input,select,svg text{font-family:var(--nt);font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased}
body{margin:0;border-top:none;color:var(--ink);background:white;letter-spacing:-.006em}
::selection{background:#ccdeff;color:#14254b}
body>main{background:#fff;box-shadow:none;border:none}
a,a:visited{color:var(--deep);text-underline-offset:3px;text-decoration-color:#b8c9ed;text-decoration-thickness:1px}
a:hover{color:#143dad;text-decoration-color:currentColor}
body :is(button,input:not([type=file],[type=radio],[type=checkbox]),select,textarea){color:var(--text);font:500 13px/1.45 var(--nt);font-variant-numeric:tabular-nums;border:1px solid var(--border);border-radius:7px;box-shadow:var(--nt-shadow);background-color:white;padding:6px 10px;min-height:33px;transition:background-color .13s,border-color .13s,box-shadow .13s}
body :is(button:enabled,select):hover{background-color:#f6f7f9;border-color:#c2c9d5;box-shadow:var(--nt-shadow)}
body :is(button.primary,#export,.primary button){background:#20242c;color:white;border-color:#20242c;font-weight:550}
body :is(button.primary,#export,.primary button):hover:enabled{background:#373e4b;color:white;border-color:#373e4b}
body :is(input,textarea):not([type=radio],[type=checkbox]){font-weight:400}
body :is(input,textarea)::placeholder{color:#6e7481}
body :is(button,select,input,textarea,a,summary,[tabindex]):focus-visible{outline:2px solid #416de4;outline-offset:2px}
body :is(input,textarea,select):focus-visible{border-color:#416de4;outline:none;box-shadow:0 0 0 3px #416de425}
body button:disabled{cursor:default;opacity:.48}
body>header,body>main>header{background:#fff;color:var(--muted);border:0;border-bottom:1px solid var(--rule);padding:13px 0;min-height:60px;font-size:13px}
body>header nav{background:transparent;color:var(--muted)}
body>header a:not(:hover),body>main>header a:not(:hover){color:#414952}
body>main>header :is(.brand,h1:first-child,strong:first-child,b:first-child),body>header :is(strong:first-child,b:first-child){
 font:680 17.5px/1.25 var(--nt);letter-spacing:-.052em;color:var(--ink);gap:0;align-items:center
}
body>main>header :is(.brand,h1:first-child,strong:first-child,b:first-child)::before,body>header :is(strong:first-child,b:first-child)::before{
 content:"";display:inline-block;vertical-align:-.23em;width:1.28em;height:1.28em;margin-right:7px;
 background:var(--accent);mask:var(--ic-Layers2) center/contain no-repeat
}
header .brand svg,body>main>header strong>i:first-child{display:none}
header :is(#name,#heading,#sub,#title){font:470 13px/1.4 var(--nt);letter-spacing:0;color:var(--muted);margin-left:0}
header :is(#name,#heading,#sub,#title):before{content:"/";color:#aeb6c4;margin:0 12px}
header :is(.tools,.actions,.group){gap:7px}header .group{gap:0}
header :is(#save,#export,#restore,#open,#lang,#print),button#reset{font:520 13px/1.45 var(--nt);white-space:nowrap;min-height:33px;padding:6px 11px}
#lang{--mask:var(--ic-Languages)}#open,#restore{--mask:var(--ic-FolderOpen)}
#save{--mask:var(--ic-Save)}#export{--mask:var(--ic-Download)}#print{--mask:var(--ic-Printer)}#reset{--mask:var(--ic-RotateCcw)}
header button:is(#lang,#save,#open,#restore,#export,#print)::before,button#reset::before{
 content:"";width:15px;height:15px;display:inline-block;vertical-align:-.21em;background:currentColor;mask:var(--mask) center/contain no-repeat;margin-right:6px
}
body header #lang{background:transparent;color:#454e5d;border-color:transparent;box-shadow:none}
body header #lang:hover{background:var(--shade)}
html:not([lang^=zh]) body :is(h1,h2,h3,h4){letter-spacing:-.026em}
body :is(h1,h2,h3,h4){color:var(--ink);font-family:var(--nt);font-weight:620}
body b,body strong{font-weight:610}
footer{color:var(--muted)}
@media(max-width:785px){
 body>header,body>main>header{min-height:0;padding:13px 0 10px;gap:11px}
 body header :is(.actions,.tools){gap:6px}
 body header button:is(#lang,#save,#open,#restore,#export,#print),body button#reset{font-size:12.5px;padding:5px 7px;min-height:35px}
 body header button:is(#lang,#save,#open,#restore,#export,#print):before,body button#reset:before{display:none}
 body :is(input[type=search],textarea){font-size:15px}
}
@media(prefers-reduced-motion:reduce){*,*::after,*::before{transition:none!important;scroll-behavior:auto!important}}
@media print{body{background:#fff}body>main>header{padding-top:0}body :is(h2,h3,h4,.caption){break-after:avoid}body :is(tr,.choice){break-inside:avoid}*{print-color-adjust:exact}}
"""

TRACE = r"""
body>main{max-width:1170px;padding:0 32px 22px;font-size:14px;line-height:1.38}
.top{padding:16px 0 0;font-size:13px;letter-spacing:0}
.top b a{font-size:18px;font-weight:635;letter-spacing:-.025em;color:var(--ink);text-decoration:none}
.top b a:hover{color:var(--deep)}
#source .doi{margin-left:9px;color:var(--muted)}
#source a,#basis a{font-variant-numeric:tabular-nums}
section,#dated{margin:17px 0 0;border:0;padding:0}
section>div:first-child.flex{min-height:23px;gap:8px}
h2{font-size:15.5px;letter-spacing:-.01em;gap:7px}
.letter{background:none;color:var(--muted);font:600 12px/1 var(--nt);border:1px solid #cfd4db;border-radius:5px;width:20px;height:20px}
.minor,footer,small,#record,#legend{font-size:12.5px;color:var(--muted);line-height:1.44}
#timeline{margin:9px 0 6px;background:#f8f9fb;border:1px solid var(--rule);border-radius:9px;padding:9px 7px 5px}
#timeline .axis text{font-family:var(--nt)}
.axis .tick{fill:#626979;font-size:12px}
.axis .marker{font-size:14px;font-weight:600;letter-spacing:-.2px}
.axis .interval{font-size:12px;font-weight:590}
.mlist .selected-date{color:#1544b5;font-weight:630}.mlist i.diamond{transform:rotate(45deg)}.mlist .circle{border-radius:50%}
.axis .date{fill:#4d5565;font-size:13px;font-weight:460}
#matrix table{margin-top:8px;border:1px solid var(--rule);border-radius:9px;overflow:hidden}
#matrix th{font-weight:510;color:#545c6e;background:var(--cool);font-size:12.5px;padding:8px 12px}
#matrix td{font-size:14px;padding:6px 12px;letter-spacing:-.01em}
#matrix td:nth-child(n+3){padding:5px}
#matrix td b{font-weight:600}
#matrix td small{font-size:12px}
.key{font:500 12px/1 var(--num);border-radius:4px;background:#f0f2f6;color:#515967;padding:4px 5px}
.rowpick{background:#f5f8ff}.rowpick .key{background:#dfe9ff;color:#184dbe}
#matrix .linkcell{font-size:13.5px;border-radius:5px;border:1px solid transparent;padding:7px 5px;min-height:34px;box-shadow:none;letter-spacing:-.01em;font-weight:550;position:relative}
#matrix .linkcell[aria-pressed=true]{outline:1.6px solid var(--accent);outline-offset:0}
#matrix .linkcell:hover{box-shadow:inset 0 0 0 1px currentColor}
#matrix .linkcell:focus-visible{outline:2px solid var(--ink);outline-offset:1px}
#matrix :is(.revised,.stable){background:#e3edff;color:#164ec3}
#matrix :is(.prior,.other_value,.unit_mismatch){background:#ffede0;color:#a63d0a}
#matrix :is(.other_quantity,.unassessed){background:#f4f5f7;color:#646c7b;font-weight:430}
.cellmark{font-size:14px}
.valuegrid{overflow:hidden;border-color:#dce0e7;border-radius:9px;margin-top:9px}
.value{padding:10px 16px;background:#fff;position:relative}
.value span{font-size:12.5px;font-weight:500}.value small{font-size:12.5px;letter-spacing:0}
.value strong{font-size:23px;font-weight:610;letter-spacing:-.038em;margin-top:2px}
.value.current{background:#f6f7fa}
.value.same{background:var(--warm)}
.value.same span,.value.same strong{color:#a53f11}
.value.updated{background:var(--sky)}
.value.updated span,.value.updated strong{color:#1648be}
.desc{font-size:13.5px;gap:7px 13px;padding:10px 0}.desc .lag{font-weight:565;color:#2f3644;display:flex;align-items:center;gap:6px;letter-spacing:-.009em}
.lag:before{content:"";width:15px;height:15px;mask:var(--ic-CalendarDays) center/contain no-repeat;background:#5e6676}
.desc a{margin-left:auto}.context{border-color:#416de4;background:var(--sky);font-size:13px}
.review{border:0;padding:0}.review select{width:230px}.review textarea{height:35px;min-height:35px}
#dated{padding-top:14px;border-top:1px solid var(--rule)}
#dated table{margin-top:9px;border:none}
#dated thead th,#dated th.stage{background:#f4f5f7;color:#414855;font-size:12px}
#dated th.stage{padding:5px 2px;font-weight:510;border-left:2px solid white}
#dated th.title,#dated td.title{font-size:13px;color:#383e49;letter-spacing:-.01em}
#dated td.title b{color:#5c6270}#dated tr.focus td.title,#dated tr.focus td.title b{color:var(--deep)}
#dated td.sep,#dated th.sep{border-left:1px solid #8e98ac}
#dated button{min-height:25px;font-size:12px;padding:3px 0;font-weight:530;color:#4c5361;box-shadow:none}
#dated button:hover{background:#d9e5ff}
#dated button[aria-pressed=true]{background:#192134;color:white;border-radius:4px}
#dated tbody td span{border-radius:3px;font-weight:450;font-size:12px;line-height:21px;background:#f3f5f8;color:#7e8593}
#dated td.present span{background:#c8dafc;color:#1e4691}
#dated td.many span{background:#285dc9;color:white}
#dated td.active span{box-shadow:inset 0 0 0 1.5px #1c2436}
#record{padding:9px 0 10px}footer{padding:12px 0}
@media(max-width:1090px) and (min-width:751px){
 body>main{padding:0 20px 12px}
 .top{padding-top:12px}section,#dated{margin-top:13px}#dated{padding-top:12px}
 .value{padding:8px 14px}.desc{padding:8px 0}.valuegrid{margin-top:7px}
 #matrix th{font-size:13px}#matrix td{padding:6px 9px}
}
@media(max-width:750px){
 body>main{padding:0 14px 18px}.top{padding-top:13px}.top .doi{font-size:13px}
 #timeline{padding:6px 12px}.mlist div{font-size:13px;padding:2px 0;font-weight:530}.mlist time{color:#484e5b;font-weight:430}
 section>div.flex:first-child{gap:3px}h2{font-size:15px}.minor{font-size:12px}
 #matrix table{border:0;border-radius:0}#matrix tr{border:1px solid var(--rule);border-radius:9px;padding:6px;margin-bottom:6px}
 #matrix th,#matrix td,#matrix td:nth-child(n+3){padding:4px 5px;font-size:13.5px}
 #matrix td:nth-child(n+3):before,#matrix td:nth-child(2):before{font-size:12px;color:var(--muted)}
 #matrix .linkcell{font-size:12.5px;min-height:37px}
 .valuegrid{display:grid;grid-template-columns:1fr 1fr}
 .valuegrid .value{border:0;min-width:0;padding:8px 12px;overflow-wrap:anywhere}
 .valuegrid .value:first-child{grid-column:1/-1;border-bottom:1px solid var(--rule)}
 .valuegrid .value:last-child{border-left:1px solid var(--rule)}
 .valuegrid strong{font-size:20px}.valuegrid small{font-size:11px}
 .desc{font-size:13px}.desc a{margin:0}.review select{width:100%}
 #dated th.title,#dated td.title{font-size:12px;background:white}#dated button{min-height:34px}
}
@media print{body>main{padding:0}section,#dated{margin-top:9px}#dated{padding-top:7px}.review{display:none}#matrix table{min-width:100%!important}#timeline .axis{min-width:100%!important}}
"""
LOCATE = r"""
body>main{max-width:1460px;padding:0 clamp(18px,3.5vw,56px) 22px;font-size:14px}
header>h1{display:flex;align-items:center;gap:0}
header #lang{order:-1}header #open{order:0}header #save{order:1}header #export{order:2}
#stats{margin:18px 0 10px;color:#525b6c;font-weight:480;font-size:13px;white-space:pre-wrap}
.filters{gap:9px;padding-bottom:16px}
.filters input[type=search]{font-size:14px;min-height:37px;color:var(--ink);padding:7px 10px 7px 36px}
.filters .query-field{flex:1 1 230px;position:relative;display:flex;align-items:center}
.query-field::before{content:"";position:absolute;left:12px;height:16px;width:16px;background:#6e7685;mask:var(--ic-Search) center/contain no-repeat;pointer-events:none}
.filters select,button#reset{height:37px;font-size:13px}
#feedback:empty{display:none}#feedback{margin:0 0 14px}
main>section{grid-template-columns:minmax(245px,26.5%) minmax(0,1fr);gap:0;border-top:1px solid var(--line)}
aside{padding-right:14px;background:linear-gradient(to right,#fff 0,#fbfbfc 100%);border-color:var(--line)}
nav{padding:13px 0;font-size:13px}
nav strong{font-weight:500;color:var(--muted);font-size:12.5px}
nav button{min-width:32px;min-height:30px;font-size:15px;padding:3px 6px}
.list{max-height:min(840px,76vh);border-top:0;padding:0 3px 8px 0;scrollbar-width:thin}
.list button{border:1px solid transparent;box-shadow:none;border-radius:8px;padding:12px 13px;margin-bottom:3px;background:transparent}
.list button[aria-current=true],.list button[aria-current=true]:hover{background:#edf3ff;box-shadow:none;border:1px solid #cedeFF}
.list button:enabled:hover{background:#f5f6f8;border-color:#e8ebef;box-shadow:none}
.list button:focus-visible{outline-offset:-2px}
.list strong{color:#515a6b;font-size:12px;font-weight:560}.list small{font-size:12px}
.list button[aria-current=true] strong{color:var(--deep)}
.list .cut{margin:5px 0;color:var(--ink);line-height:1.46;font-size:13.5px;font-weight:480}
article#details{padding:22px 0 0 clamp(21px,2.6vw,42px)}
#source{border:0;padding:0 0 16px;font-size:13px}
#source .label{font-size:12px;color:#565e6c;font-weight:520;letter-spacing:0}
#source h2{font:585 clamp(18px,1.65vw,25px)/1.33 var(--nt);letter-spacing:-.025em;margin:8px 0 9px;text-wrap:pretty}
#notices{padding:11px 14px;border:1px solid var(--line);background:#fafbfc;border-radius:8px;color:var(--text);font-size:13px}
#notices .muted{font-size:12.5px}
#notices .reference{margin-top:8px;padding-top:8px;border-top:1px solid var(--line);font-weight:535}
#notices button.jump{font-size:12px;padding:3px 7px;min-height:26px;color:var(--deep);margin-left:6px}
.choice[tabindex]:focus{background:#f5f8ff;outline:2px solid var(--accent);outline-offset:2px;border-radius:5px}
#notices .reference.mismatch{color:var(--amber)}
.caption{padding:22px 0 7px}.caption strong{font-size:16px;letter-spacing:-.02em}
.caption .actions{background:#f1f3f6;border-radius:8px;gap:0;padding:3px;box-shadow:inset 0 0 0 .5px #20232d12}
body .caption .actions button{font-size:12px;padding:4px 12px;min-height:28px;border:0;border-radius:6px;background:transparent;color:var(--muted);box-shadow:none}
body .caption .actions button[aria-pressed=true]{background:white;color:var(--ink);box-shadow:0 1px 3px #13162024,0 0 0 .5px #0001;font-weight:595}
#explain{font-size:13.5px;color:#444d5e;margin-bottom:8px}
.legend{font-size:12px;gap:6px 17px;border-bottom:1px solid var(--line);padding:5px 0 12px}
.legend i{width:9px;height:9px;border-radius:2px;margin-right:6px;background:#3468dc}
.legend i.jade,.bar.jade{background:#7689a7}
.choice,.choice:last-child{border-bottom:1px solid var(--rule);padding:16px 0;gap:14px;grid-template-columns:72px minmax(0,1fr) 112px}
.choice .identity small{font-size:12px;line-height:1.5}
.choice .identity strong{font-size:15px;letter-spacing:-.02em}
.choice .identity small.name{color:var(--deep);font-weight:545}
.choice .barrow{font-size:12px;color:#515766;min-height:20px;grid-template-columns:55px minmax(25px,1fr) 70px}
.barrow span:last-child{font-variant-numeric:tabular-nums;color:var(--text);font-size:12.5px}
.track,.bar{height:6px;border-radius:2px}
.track{background:#edf0f4}.bar{background:#3468dc}
.matched{font-size:12.5px;margin-top:6px;color:var(--muted)}
.choice .excerpt{font-size:14px;line-height:1.65}
.choice button{font-size:12.5px;color:#384050;font-weight:530}
.choice.marked{background:#f5f8ff}
.choice button[aria-pressed=true]{background:var(--sky);color:#1849c4;border-color:#b6ccff}
.choice button[aria-pressed=true]::before{content:"";width:14px;height:14px;display:inline-block;background:currentColor;mask:var(--ic-Check) center/contain no-repeat;vertical-align:-.18em;margin-right:5px}
#marked{font-size:13px;font-weight:490;color:var(--muted)}
footer{margin-top:21px;padding:14px 0;font-size:12.5px}
@media(max-width:950px) and (min-width:786px){
 .choice,.choice:last-child{grid-template-columns:65px minmax(0,1fr);gap:9px}.choice button{grid-column:2;width:max-content}
}
@media(max-width:785px){
 body>main{padding:0 14px 18px}#stats{font-size:12px;white-space:normal;margin:12px 0 9px}
 .filters .query-field{flex-basis:100%}.filters select{flex:1}.filters{padding-bottom:12px}
 aside{padding:0;background:none}nav{padding:8px 0}
 .list{max-height:113px}.list button{padding:8px 10px}
 article#details{padding:14px 0 0}#source{margin:0;padding-bottom:11px}
 #source h2{font-size:18px;margin:5px 0 8px}.caption{padding:16px 0 5px}.caption strong{font-size:14px}
 .caption button{padding:4px 9px}.choice,.choice:last-child{padding:12px 0;grid-template-columns:57px minmax(0,1fr);gap:8px}
 .choice .barrow{grid-template-columns:44px minmax(20px,1fr) 56px;gap:5px;font-size:11.5px}
 .barrow span:last-child{font-size:11.5px}.choice button{font-size:12px;padding:5px 10px}
}
@media print{body>main{padding:0}.actions,.filters,aside,.choice button{display:none!important}main>section{display:block}article#details{padding-left:0}.choice,.choice:last-child{grid-template-columns:72px 1fr}}
"""
LISTS = r"""
:root{--body:#343b49;--green:#2458c9;--mid:#5c6474;--lite:#e5e8ed;--teal:#214fc1;--tint:#eef4ff;--brand:#2455cb;--navy:#234fb6;--soft:#eef3fd;--warn:#a83f0e;--red:#a83f0e;--purple:#654cab;--mono:var(--num)}
body{font-size:14px;line-height:1.52}
body>main>header{gap:9px}body>header:has(nav){padding:0;min-height:0}body>header nav{padding:13px 0;gap:0}
body>header nav #lang{color:#424852;background:#fff;border-color:#d5d9e2;margin-left:16px}
body h1,body .top h1,body #body>div>h1{font:625 clamp(22px,2.05vw,30px)/1.3 var(--nt);letter-spacing:-.028em}
body :is(article,#detail,.detail) h1{font:585 20px/1.36 var(--nt);letter-spacing:-.02em}
body section h2,body .title h2,body article h2{font-size:16px;font-weight:610;letter-spacing:-.018em}
body h2{text-transform:none;letter-spacing:0}
body .lead,body .subtitle,body #lead,body .note,body summary,body .method p{color:#535c6c;font-size:13.5px}
body .method summary,body details summary{color:var(--deep);font-weight:550}
body .overline{font:500 12px/1.4 var(--nt);letter-spacing:.015em;color:var(--muted);text-transform:none;margin:0 0 6px}
body :is(.by,.filt,.item,.stats button,.scroller button,.list button,button.tab){
 border:0;border-bottom:1px solid var(--rule);border-radius:0;box-shadow:none;background:transparent;color:var(--text);
}
body :is(.by,.filt,.item,.stats button,.scroller button,.list button,button.tab):enabled:hover{box-shadow:none;background:var(--cool);border-color:var(--line)}
body :is(.by,.filt,.item,.stats button,.scroller button,.list button,button.tab):is([aria-pressed=true],[aria-current=true]){
 background:var(--tint);box-shadow:inset 2px 0 0 #3566da;border-color:var(--rule);color:#153f9e
}
body .stats button:is([aria-pressed=true],[aria-current=true]){box-shadow:inset 0 -2px 0 #3566da}
body :is(.stats,#counts){border:1px solid var(--line);border-radius:9px;overflow:hidden;gap:0}
body .stats button{padding:12px 12px;line-height:1.4;font-size:12.5px;border:none}
body .stats button+button{border-left:1px solid var(--line)}
body #counts b,body .stats button b{font:610 25px/1.28 var(--nt);letter-spacing:-.04em;color:var(--ink)}
body .stats button[aria-pressed=true] b{color:#1c50c2}
body .by{padding:7px 4px;line-height:1.35;font-weight:440}
body .by.head{font-size:12px;border-color:var(--line)}
body .filt{padding:7px 6px;font-weight:440}
body .filt strong{font-variant-numeric:tabular-nums}
body .tiny,body .tiny i,body .stack{border-radius:2px;overflow:hidden}
body .tiny{background:#e8ecf3}body .tiny i{background:#8093b5}
body .filt[aria-pressed=true] .tiny i{background:#396adc}
body .panel,body article[data-key],body article[data-class],body #body section{border:1px solid var(--rule);border-radius:10px;box-shadow:0 1px 2px #12192304}
body .title>b{font:570 12px/1.3 var(--nt);letter-spacing:0;background:#fff;color:var(--muted);border:1px solid #d3d8e2;padding:2px 5px;border-radius:4px}
body .box,body .hint,body .context{background:#f4f7fd;border-radius:6px;border-color:#4675d9;color:#353f53;font-size:13px}
body .stack .y,body .legend .y{background:#3465d5}
body .stack .n,body .legend .n{background:repeating-linear-gradient(-45deg,#be5225 0,#be5225 3px,#ffebdb 3px,#ffebdb 4px)}
body .u{background:#7262ac}body .x{background:#bbc5d6}
body .item{padding:8px 6px}body .item .code{color:#454f60}
body .both{--tone:#295ed3}body .article_only{--tone:#668ebf}body .notice_only{--tone:#735dad}
body .neither{--tone:#b04b20}body .unassessable{--tone:#646d7d}
body .compare thead,body .compare .standard{background:#f1f5fc}
body .pair,body details.method{border-color:var(--rule)}
body #body :is(input,select,textarea){font-size:14px;padding:8px 10px;width:100%}
body :is(.actions,.menu,.tools,.bar) :is(input,select,button:not(.primary,#export)){border-color:#d6dae2;font-size:13px;border-radius:7px}
body .menu,body .tools{gap:8px}
body form label,body #body label{font-size:13px;color:#3d4350;font-weight:500}
body :is(.toolbar,.tools,.menu) #export{color:white;background:#20242c}
body :is(th,td) {border-color:var(--line)}
body :is(.refs,.dates,.record){border-color:var(--line)}
body main .dates{border-left:0;border-radius:7px}body main .dates,body main .paths>a:last-child,body main .compare .standard{background:#f1f5fc;color:#364562}
body main .dates .when,body main .dates strong,body main .dates b,body main .dates .early,body main .dates .late{color:#184da8}
body main .menu button:not(.primary),body main .menu label{background:white;color:#2f3647;border:1px solid #d1d6e0}
body main .menu #export{background:var(--ink);color:#fff}
body .record{color:var(--text)}
@media(max-width:785px){
 body h1,body .top h1{font-size:21px}body #counts b,body .stats button b{font-size:21px}
 body .stats button{padding:9px 7px;font-size:12px}
 body>header nav{gap:5px}body>header nav #lang{margin-left:4px}
 body .by{font-size:12px;padding:7px 3px}
 body .panel{padding:14px 13px}
}
"""


def stylesheet(area=""):
    """CSS for one report, including distribution notices and only local assets."""
    icon_vars = "".join(f'--ic-{key}:url("{value}");' for key, value in ICONS.items())
    return (
        "/*" + NOTICES + "*/\n"
        '@font-face{font-family:InterNT;src:url("data:font/woff2;base64,'
        + FONT
        + '") format("woff2");font-style:normal;font-weight:100 900;font-display:swap}'
        ":root{" + icon_vars + "}" + BASE + {"trace": TRACE, "locate": LOCATE}.get(area, LISTS)
    )


def present(page, area):
    """Add the same surface to templates with explicit or implicit HTML heads."""
    return page.replace(
        "default-src 'none';", "default-src 'none'; font-src data:; img-src data:;", 1
    ).replace("</style>", stylesheet(area) + "\n</style>", 1)
