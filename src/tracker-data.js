/* Rows exactly as written in the spec’s two tables. Source ids are NOT stored here:
   the panel reads them from the register’s own rows field, so it cannot drift. */
var STAGES = [
  {k:"T1", plain:"Your petition reached the court’s system."},
  {k:"T2", plain:"The clerk has not opened it yet. You can still cancel it, and you would lose your filing date.", time:"You can cancel only until the clerk opens it."},
  {k:"T3", plain:"A clerk is checking it."},
  {k:"T4", plain:"The clerk sent it back and says why. You have until the date on the notice to fix it, and a filing fixed in time counts as filed on the original date.", time:"<b>Three business days</b> from the return, as the notice of return sets out."},
  {k:"T5", plain:"The clerk has filed it. The court has not decided yet. This is not an answer."},
  {k:"T6", plain:"The court found a problem and ordered it fixed.", time:"<b>Three business days</b> from the court’s order."},
  {k:"T7", plain:"The court has granted, denied or set a hearing.", time:"A hearing <b>no later than 30 days after filing</b>, and only when the petition alleges repeated harassment and nothing else and the court finds it sufficient (IC 34-26-5-9(b)). No deadline for the decision itself appears in the passages we read."},
  {k:"T8", plain:"The order is sent to you, recorded in the state registry, and given to the other person by law enforcement. Until it is given to them, the order has no effect.", time:"A granted ex parte order is sent to the petitioner through automated Odyssey “within the next twenty-four (24) hours”. The deskbook describes this as the process, not a deadline set by a rule."},
  {k:"T9", plain:"The order runs for two years from the date it was issued unless the court sets another date.", time:"<b>Two years</b> from the date of issuance, or another date the court orders."}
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
  /* Since 4 December 2026 no update names the judge as the one being waited on (court staff's walkthrough):
     the wording says "the court". Keys and stage numbers are as they were. */
  ["U12",5,"Waiting for the court","C"],
  ["U13",5,"Court staff are checking the contact details","C"],
  ["U14",6,"The court ordered a fix","C"],
  ["U15",6,"Fix by [date in the order]","C"],
  ["U16",6,"Fixed. Counted as filed on the original date.","C"],
  ["U17",7,"The court has decided","C"],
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
/* What a person sees: seven shown stages, each covering one or two of the nine internal stages
   above (STAGES and UPDATES keep their own numbers; the register and the filing rules use them).
   `covers` lists internal stage numbers, in order. SUBHEADS names the parts of a shown stage that
   covers two. No stage name here says who is acting inside the court. */
var SHOWN_STAGES = [
  {n:"Sent to the clerk", covers:[1,2]},
  {n:"The clerk is checking it", covers:[3]},
  {n:"The clerk needs something from you", covers:[4]},
  {n:"With the court", covers:[5,6]},
  {n:"The court has decided", covers:[7]},
  {n:"The order is being delivered", covers:[8]},
  {n:"The order is in effect", covers:[9]}
];
var SUBHEADS = {T1:"Received", T2:"Waiting to be opened", T5:"Filed", T6:"A correction is needed"};
/* The shown stage number (1 to 7) for an internal stage number (1 to 9). */
function shownStage(internal){
  for(var i=0;i<SHOWN_STAGES.length;i++) if(SHOWN_STAGES[i].covers.indexOf(internal)>=0) return i+1;
  return 0;
}
var ROWNAME = {}; STAGES.forEach(function(s,i){var j=shownStage(i+1);ROWNAME[s.k]="Stage "+j+": "+SHOWN_STAGES[j-1].n;});
UPDATES.forEach(function(u){ROWNAME[u.k]=SHOWN_STAGES[shownStage(u.stage)-1].n+": "+u.text;});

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

