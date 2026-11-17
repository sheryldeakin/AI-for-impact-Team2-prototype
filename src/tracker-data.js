/* Rows exactly as written in the spec’s two tables. Source ids are NOT stored here:
   the panel reads them from the register’s own rows field, so it cannot drift. */
var STAGES = [
  {k:"T1", n:"Sent", plain:"Your petition reached the court’s system."},
  {k:"T2", n:"Waiting for the clerk", plain:"The clerk has not opened it yet. You can still cancel it, and you would lose your filing date.", time:"You can cancel only until the clerk opens it."},
  {k:"T3", n:"Clerk is reviewing", plain:"A clerk is checking it."},
  {k:"T4", n:"Needs something from you", plain:"The clerk sent it back and says why. You have until the date on the notice to fix it, and a filing fixed in time counts as filed on the original date.", time:"<b>Three business days</b> from the return, as the notice of return sets out."},
  {k:"T5", n:"Filed and sent to a judge", plain:"The clerk has filed it. A judge has not decided yet. This is not an answer."},
  {k:"T6", n:"Judge asks for a correction", plain:"A judge found a problem and ordered it fixed.", time:"<b>Three business days</b> from the court’s order."},
  {k:"T7", n:"Judge’s decision", plain:"The court has granted, denied or set a hearing.", time:"A hearing <b>no later than 30 days after filing</b>, and only when the petition alleges repeated harassment and nothing else and the court finds it sufficient (IC 34-26-5-9(b)). No deadline for the decision itself appears in the passages we read."},
  {k:"T8", n:"Order goes out", plain:"The order is sent to you, recorded in the state registry, and given to the other person by law enforcement. Until it is given to them, the order has no effect.", time:"A granted ex parte order is sent to the petitioner through automated Odyssey “within the next twenty-four (24) hours”. The deskbook describes this as the process, not a deadline set by a rule."},
  {k:"T9", n:"Order in force", plain:"The order runs for two years from the date it was issued unless the court sets another date.", time:"<b>Two years</b> from the date of issuance, or another date the court orders."}
];
var UPDATES = [
  ["U01",1,"Received by the e-filing system","B"],
  ["U02",1,"Could not be sent, with the reason","B"],
  ["U03",2,"In the clerk’s line. You can still cancel it.","B"],
  ["U04",3,"Opened by the clerk","B"],
  ["U05",3,"Recorded by the court. If it stays here, contact the clerk.","B"],
  ["U06",3,"Contact details being entered into the case system","C"],
  ["U07",4,"Sent back, with the reason","B"],
  ["U08",4,"Fix by [date in the notice]","B"],
  ["U09",4,"Fixed and sent again","A"],
  ["U10",4,"What happens when the fix date passes","A",true],
  ["U11",5,"Filed, with a stamped copy","B"],
  ["U12",5,"In the judge’s line","C"],
  ["U13",5,"The judge’s staff are checking the contact details","C"],
  ["U14",6,"Judge ordered a fix","C"],
  ["U15",6,"Fix by [date in the order]","C"],
  ["U16",6,"Fixed. Counted as filed on the original date.","C"],
  ["U17",7,"Judge has decided","C"],
  ["U18",7,"Order granted","C"],
  ["U19",7,"Hearing set, with the date","C"],
  ["U20",7,"Petition denied","C"],
  ["U21",8,"Order sent to you","C"],
  ["U22",8,"Recorded in the state registry, law enforcement notified","C"],
  ["U23",8,"Waiting for law enforcement to give it to the other person","C"],
  ["U24",8,"Given to the other person","C"],
  ["U25",9,"In force","C"],
  ["U26",9,"Hearing on [date]","C"],
  ["U27",9,"Ends on [date]","C"]
].map(function(r){return {k:r[0],stage:r[1],text:r[2],level:r[3],courtOnly:!!r[4]};});
var UP = {}; UPDATES.forEach(function(u){UP[u.k]=u;});
var ROWNAME = {}; STAGES.forEach(function(s,i){ROWNAME[s.k]="Stage "+(i+1)+": "+s.n;});
UPDATES.forEach(function(u){ROWNAME[u.k]=STAGES[u.stage-1].n+": "+u.text;});

/* Synthetic filings. Each event carries its own timestamp and any text a notice supplies;
   the page never computes a date. Level is the update’s own level from the spec. */
var SCEN = {
  returned:{num:"49D02-2611-PO-004117",current:4,events:[
    ["U01","2026-11-09T09:14"],["U03","2026-11-09T09:15"],["U04","2026-11-09T13:40"],
    ["U07","2026-11-09T13:58",{detail:"Reason given: <b>one page could not be opened</b>. Upload it again as a PDF."}],
    ["U08","2026-11-09T13:58",{detail:"The notice says: fix by <b>Thursday 12 November 2026</b>.",label:"Fix by Thursday 12 November 2026"}]
  ]},
  judge:{num:"49D02-2611-PO-004117",current:5,events:[
    ["U01","2026-11-02T09:14"],["U03","2026-11-02T09:15"],["U04","2026-11-02T13:40"],
    ["U07","2026-11-02T13:58",{detail:"Reason given: <b>one page could not be opened</b>."}],
    ["U08","2026-11-02T13:58",{label:"Fix by Thursday 5 November 2026",detail:"Date as stated in the notice."}],
    ["U09","2026-11-03T10:22",{detail:"Counted as filed on the original date, 2 November 2026."}],
    ["U06","2026-11-03T15:05"],
    ["U11","2026-11-03T15:31"],["U12","2026-11-03T15:33"],["U13","2026-11-04T09:10"]
  ]},
  inforce:{num:"49D02-2611-PO-003980",current:9,events:[
    ["U01","2026-10-19T08:02"],["U03","2026-10-19T08:03"],["U04","2026-10-19T10:30"],["U06","2026-10-19T10:41"],
    ["U11","2026-10-19T10:52"],["U12","2026-10-19T10:53"],["U13","2026-10-19T11:20"],
    ["U17","2026-10-19T15:45"],["U18","2026-10-19T15:45",{detail:"Granted without a hearing (ex parte)."}],
    ["U21","2026-10-19T16:10"],["U22","2026-10-19T16:02"],["U23","2026-10-19T16:20"],
    ["U24","2026-10-20T11:35"],
    ["U25","2026-10-20T11:35",{label:"In force from 19 October 2026"}],
    ["U26","2026-10-20T11:35",{label:"Hearing on Monday 16 November 2026, 9:00 a.m.",detail:"Date from the Notice to Appear."}],
    ["U27","2026-10-20T11:35",{label:"Ends on 19 October 2028",detail:"Date as stated in the order."}]
  ]}
};

