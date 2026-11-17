/* The tracker guide's stored questions, copied from the earlier tracker prototype. Ids are register entries (S01 to S31). */
(function (root) {
"use strict";
var SHORTDOC={guide:"E-filing user guide",rule88:"Trial Rule 88",deskbook:"Deskbook"};
var A=function(q,intro,ids){return {q:q,intro:intro,ids:ids};}, R=function(q){return {q:q,refuse:true};}, N=function(q,row){return {q:q,none:row};};
var SAYS="The court documents say:";
var ASK={
  1:[A("What email will I get?","The e-filing guide lists this email:",["S04"]),A("What if it could not be sent?","The guide lists this email:",["S05"])],
  2:[A("Can I still cancel?","Only until the clerk opens it. The guide says:",["S03"]),A("What does “Pending” mean?",SAYS,["S01"])],
  3:[A("What does “Pending” mean?",SAYS,["S01"]),A("What does “Receipted” mean?","The guide says to contact the court:",["S02"]),A("How long does the clerk take?","No published time. The deskbook says only:",["S15"])],
  4:[A("Why was it sent back?","Trial Rule 88 says:",["S10","S11"]),A("How long do I have?","Three business days, as the notice sets out. Trial Rule 88 says:",["S10"]),A("Do I keep my filing date?","If it is fixed in time. Trial Rule 88 says:",["S13"]),A("Can the clerk reject it instead?",SAYS,["S09","S31"]),N("What if I miss the date?","U10"),R("Is my fix good enough?")],
  5:[A("Does “filed” mean it was granted?","No. It means the clerk has passed it to a judge. The deskbook says:",["S14"]),A("Who checks it next?","The deskbook says:",["S17"]),N("When will the judge decide?","T7")],
  6:[A("How long do I have to fix it?","Trial Rule 88 says:",["S12"]),A("Do I keep my filing date?","Trial Rule 88 says:",["S13"])],
  7:[A("What can the judge decide?","The deskbook describes two kinds of order:",["S18"]),A("Will there be a hearing?",SAYS,["S19","S20"]),A("Can it be denied?","The deskbook says:",["S21"]),R("Will the judge grant it?")],
  8:[A("How will I get the order?","The deskbook says:",["S22","S29"]),A("Is it in force yet?","Not until it is given to the other person. The deskbook says:",["S26"]),A("Who tells law enforcement?","The deskbook says:",["S23"]),A("How is it given to the other person?","The deskbook says:",["S24","S25"])],
  9:[A("How long does it last?","The deskbook says:",["S27"]),A("Where can I get support?","The deskbook says the clerk gives a referral:",["S28"])]
};
root.TRACKER_ASK = { ASK: ASK, SHORTDOC: SHORTDOC };
})(typeof window !== "undefined" ? window : globalThis);
