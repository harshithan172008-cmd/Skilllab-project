"""Colours, fonts and layout. Frontend only."""
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@600;800&family=Instrument+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@500;600&display=swap');
:root {--bg:#0c1814; --card:#12241e; --raised:#17362b; --cream:#f1ecdd; --muted:#a9bcb3;
       --coral:#ff6b4a; --line:#2a4339;}
.stApp {background: var(--bg); color: var(--cream); font-family: 'Instrument Sans', sans-serif;}
header[data-testid="stHeader"] {background: transparent;}
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {display: none;}
.block-container {max-width: 1180px; padding-top: 2.5rem; padding-bottom: 8rem;}
.stApp h1, .stApp h2, .stApp h3 {font-family: 'Bricolage Grotesque', sans-serif; color: var(--cream);}

.brand {font: 800 1.4rem 'Bricolage Grotesque', sans-serif; white-space: nowrap;}
.brand b {color: var(--coral); margin-right: .4rem;}
.eyebrow {font: 600 .8rem 'IBM Plex Mono', monospace; letter-spacing: .2em; color: var(--coral);
          text-transform: uppercase; margin-top: 1rem;}
.headline {font: 800 clamp(2.2rem, 5vw, 4.2rem)/1.04 'Bricolage Grotesque', sans-serif;
           letter-spacing: -.03em; margin: .6rem 0 1.6rem; max-width: 760px;}
.lead {color: var(--muted); font-size: 1.05rem; max-width: 620px; margin-bottom: 1rem;}

.steps {display: flex; align-items: center; margin: .5rem 0 2.5rem;}
.step {flex: 1; border: 1.5px solid var(--cream); border-radius: 20px; padding: 1.5rem; background: var(--card);}
.step.hot {flex: 1.2; border-color: var(--raised); background: var(--raised); box-shadow: 9px 9px 0 var(--coral);}
.link {width: 3rem; border-top: 4px dashed #6d8078; margin: 0 .5rem;}
.tag {font: 600 .75rem 'IBM Plex Mono', monospace; letter-spacing: .15em; color: var(--muted);}
.title {font: 800 1.5rem 'Bricolage Grotesque', sans-serif; margin: .15rem 0 .4rem;}
.step p, .feature p {color: var(--muted); margin: 0; line-height: 1.6;}
.chip {display: inline-block; font: 600 .75rem 'IBM Plex Mono', monospace; border: 1px solid var(--line);
       border-radius: 8px; padding: .25rem .65rem; margin: .9rem .4rem 0 0; color: var(--muted);}
.chip.on {background: var(--coral); border-color: var(--coral); color: var(--bg);}
.grid3 {display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 1.5rem; margin-bottom: 1.5rem;}
.feature {border: 1.5px solid var(--cream); border-radius: 22px; padding: 1.8rem; background: var(--card);}
.num {font: 800 3rem 'Bricolage Grotesque', sans-serif; color: var(--coral); line-height: 1;}

.stButton button, .stFormSubmitButton button, .stDownloadButton button {
  border-radius: 999px; border: 1.5px solid var(--line); background: transparent; color: var(--cream);}
.stButton button:hover, .stDownloadButton button:hover {border-color: var(--coral); color: var(--coral);}
.stFormSubmitButton button, .st-key-cta button, .st-key-logout button {
  background: var(--cream); border-color: var(--cream); color: var(--bg); font-weight: 600;}
.stFormSubmitButton button p, .st-key-cta button p, .st-key-logout button p {color: var(--bg); font-weight: 600;}
.stFormSubmitButton button:hover, .st-key-cta button:hover, .st-key-logout button:hover {
  background: var(--coral); border-color: var(--coral); color: var(--bg);}

[data-testid="stForm"], [data-testid="stExpander"] details, [data-testid="stMetric"] {
  background: var(--card); border: 1.5px solid var(--line); border-radius: 18px;}
[data-testid="stMetric"] {padding: 1rem 1.2rem;}
[data-testid="stChatMessage"] {background: var(--card); border-radius: 18px; padding: 1rem;}

.st-key-topbar {border-bottom: 1px solid var(--line); padding-bottom: .8rem;}
.st-key-dock {position: fixed; left: 50%; bottom: 1.2rem; transform: translateX(-50%); z-index: 999;
  width: max-content !important; max-width: 96vw; background: var(--card); padding: .6rem .8rem;
  border-radius: 24px; box-shadow: 0 6px 0 var(--coral); flex-wrap: nowrap !important; gap: .5rem !important;}
.st-key-dock button {width: 3.1rem; height: 3.1rem; min-height: 0; padding: 0; border-radius: 50%;
  border: none; background: var(--raised);}
.st-key-dock button[kind="primary"] {background: var(--coral); color: var(--bg);}
.st-key-dock button[kind="primary"]:hover {color: var(--bg);}

.tt-wrap {overflow-x: auto; border: 1.5px solid var(--line); border-radius: 18px; margin-bottom: 1rem;}
table.tt {width: 100%; border-collapse: collapse; margin: 0;}
.tt th, .tt td {border: 1px solid var(--line); padding: .8rem; text-align: center; white-space: nowrap;}
.tt th {font: 600 .75rem 'IBM Plex Mono', monospace; color: var(--muted); background: var(--card);}
.tt td.mine {background: var(--raised); box-shadow: inset 0 -4px 0 var(--coral); font-weight: 600;}
.tt td.free {color: #5d7269;}
.tt small {display: block; color: var(--muted); font-weight: 400;}

.demo {border: 1.5px solid var(--line); border-radius: 22px; padding: 1.3rem; background: var(--card);
       box-shadow: 9px 9px 0 var(--coral); max-width: 560px; display: flex; flex-direction: column; gap: .7rem;}
.bubble {padding: .7rem 1rem; border-radius: 16px; max-width: 85%;}
.bubble.you {align-self: flex-end; background: var(--coral); color: var(--bg); font-weight: 600;}
.bubble.bot {background: var(--raised);}
.days {display: grid; grid-template-columns: repeat(5, 1fr); gap: .5rem; margin-top: .5rem;}
.days span {text-align: center; border: 1px solid var(--line); border-radius: 10px; padding: .4rem 0;
            font: 600 .7rem 'IBM Plex Mono', monospace; color: var(--muted);}

.today {display: grid; grid-template-columns: 1fr 1.2fr; gap: 2rem; margin-bottom: 1.5rem; align-items: stretch;}
.ticket {background: var(--coral); color: var(--bg); border-radius: 24px; padding: 1.8rem;}
.ticket .tag {color: var(--bg);}
.big {font: 800 3.8rem/1.1 'Bricolage Grotesque', sans-serif; margin: .8rem 0;}
.stub {display: flex; flex-wrap: wrap; gap: 1.6rem; border-top: 3px dashed var(--bg); padding-top: 1rem;
       margin-top: 1.4rem; font-weight: 600;}
.stub small {display: block; font: 600 .7rem 'IBM Plex Mono', monospace; opacity: .7;}
.panel {background: var(--card); border: 1.5px solid var(--line); border-radius: 24px; padding: 1.6rem;}
.slot {display: grid; grid-template-columns: 5.5rem 1rem 1fr; gap: .8rem; align-items: start; padding-top: 1.1rem;}
.slot small {display: block; color: var(--muted);}
.time {font: 600 .8rem 'IBM Plex Mono', monospace; color: var(--muted); padding-top: .2rem;}
.dot {width: .8rem; height: .8rem; border-radius: 50%; border: 2px solid var(--muted); margin-top: .35rem;}
.slot.now .dot {background: var(--coral); border-color: var(--coral); box-shadow: 0 0 0 5px rgba(255,107,74,.25);}
.slot.now b {color: var(--coral);}

.week {display: grid; grid-template-columns: repeat(5, 1fr); gap: .8rem; margin: .8rem 0 1.5rem;}
.col {background: var(--card); border-radius: 18px; padding: .9rem; display: flex; flex-direction: column; gap: .45rem;}
.col span {background: var(--raised); border-left: 4px solid var(--coral); border-radius: 8px; padding: .4rem .6rem;
           font: 600 .75rem 'IBM Plex Mono', monospace;}
.col em {color: var(--muted);}
.subjects {margin-top: .6rem;}
.subject {display: grid; grid-template-columns: 7rem 2fr 1.2fr 6rem; gap: 1rem; align-items: center;
          padding: .9rem .2rem; border-bottom: 1px solid var(--line);}
.subject span {color: var(--muted);}
.subject .code {font: 600 .8rem 'IBM Plex Mono', monospace; color: var(--coral);}

@media (max-width: 800px) {
  .today {grid-template-columns: 1fr;}
  .week {grid-template-columns: 1fr 1fr;}
  .subject {grid-template-columns: 1fr 1fr;}
  .steps {flex-direction: column; align-items: stretch;}
  .link {width: 0; height: 1.6rem; border-top: 0; border-left: 4px dashed #6d8078; margin: .4rem auto;}
  .st-key-dock button {width: 2.4rem; height: 2.4rem;}
}
</style>
"""