// Full guided petition (PO-0100 + PO-0104 + PNW-0102). Every QUOTES text must appear verbatim in its document.
window.PETITION3 = (function () {
  const DOCS = {
    po0102: { name: 'PO-0102', title: 'Instructions for Petition', rev: 'Rev. 05/25', txt: 'uploads/corpus-1793385002237-uf45.txt', pdf: 'uploads/corpus-1793384993914-l9o9.pdf' },
    po0100: { name: 'PO-0100', title: 'Petition for an Order for Protection', rev: 'Rev. 07/2026', txt: 'uploads/corpus-1793384993913-9hfy.txt', pdf: 'uploads/corpus-1793384989339-udie.pdf' },
    po0104: { name: 'PO-0104', title: 'Confidential Form', rev: 'Rev. 7/19', txt: 'uploads/corpus-1793384989352-874o.txt', pdf: 'uploads/corpus-1793384995067-6do4.pdf' },
    pnw0102: { name: 'PNW-0102', title: 'Notice of Exclusion', rev: 'Rev. July 2020', txt: 'uploads/corpus-1793384989334-xgkc.txt', pdf: 'uploads/corpus-1793384993907-4uhh.pdf' },
    glossary: { name: 'Indiana Judicial Branch', title: 'Glossary of Legal Terms', rev: 'online', txt: '', pdf: '' }
  };
  const q = (page, text, doc) => ({ doc: doc || 'po0102', page, text });
  const QUOTES = {
    notice: q(1, 'In order to file a case, you must have the Respondent\'s correct name.'),
    registry: q(1, 'Unless the Petitioner provides the Respondent\'s date of birth or social security number, the protection order cannot be entered into the national Protection Order Registry.'),
    stillValid: q(1, 'Even if your protection order cannot be entered into the national Protection Order Registry, it will be valid and enforceable throughout the United States.'),
    otherRelief: q(1, 'The Respondent\'s current address may also be necessary for the Court to grant certain forms of other relief.'),
    duration: q(1, 'Orders for Protection normally last 2 years, unless the Judge decides on a different duration.'),
    dvDef: q(2, '"Domestic or family violence" means a family or household member committed one or more of the following acts:'),
    dvActs: q(2, 'attempting to cause, threatening to cause, or actually causing physical harm to another family or household member;'),
    dvFear: q(2, 'placing a family or household member in fear of physical harm;'),
    notHousehold: q(2, 'Stalking, sex offenses and harassment are subject to a Protection Order whether or not committed by a household member.'),
    spouse: q(2, 'The Petitioner and Respondent are now married to each other or used to be married to each other ("current or former spouse");'),
    dating: q(2, 'The Petitioner and Respondent are now dating each other or used to date each other;'),
    child: q(2, 'The Petitioner and the Respondent have a child in common;'),
    stalking: q(3, 'A knowing or intentional course of conduct involving repeated or continuing harassment of another person that would cause a reasonable person to feel terrorized, frightened, intimidated, or threatened and that actually causes the victim to feel terrorized, frightened, intimidated, or threatened.'),
    course: q(3, 'The term "course of conduct" means two (2) or more incidents.'),
    harassment: q(3, 'Conduct directed toward a victim that includes but is not limited to repeated or continuing impermissible contact that would cause a reasonable person to suffer emotional distress and that actually causes the victim to suffer emotional distress.'),
    impermissible: q(3, '(1) Following or pursuing the victim; (2) Communicating with the victim in person, in writing, by telephone, by telegraph, or through electronic means;'),
    noCharges: q(4, 'In order for a person to ask for an Order for Protection because they were a victim of stalking or a sex offense, it is not necessary for criminal charges to actually be filed.'),
    lifetime: q(4, 'If you were the victim of a criminal sex offense where the defendant was convicted and required to register as a sexual or violent offender for life, the protection order may be issued for life.'),
    convInfo: q(4, 'You will need to provide the Court with the information on the case and conviction.'),
    judgeDecides: q(4, 'The judicial officer will decide who will be protected from the names listed on the Petition in Paragraph 9 and the names listed on the Confidential Form.'),
    nine: q(4, 'Please be advised that IDACS/NCIC will only allow 9 protected household members per order.'),
    oneResp: q(4, 'The Clerk has to create a new and different court case for each Respondent--there can be only one Respondent per case.'),
    confidential: q(5, 'The only people who will have access to it are law enforcement officers, prosecutors, and court and clerk staff.'),
    exclusion: q(5, 'This Notice informs anyone reviewing the Court file that the Confidential Form, a document excluded from public access under Indiana law, has been filed with the Court.'),
    harassAlone: q(5, 'Petitions based on harassment alone require notice to Respondent and a hearing within thirty (30) days before ANY relief may be granted.'),
    askHearing: q(5, 'Remember, the Petitioner or Respondent can ask for a hearing, at any time after service of the Ex Parte Order or modification request.'),
    tier1: q(5, 'Things that don\'t require a hearing unless the Respondent asks for one:'),
    tier2: q(6, 'Things that can be ordered by the Judge right away, but that require a hearing to be held within 30 days:'),
    tier3: q(6, 'Things that can only be ordered by the Judge once a hearing has been held:'),
    clerk: q(7, 'The Clerk, the Court, and other court staff are prohibited from giving you legal advice.'),
    notAuto: q(7, 'Court orders are not issued just because a person asks for one.'),
    detail: q(7, 'The Judge who reviews the Petition will carefully examine the information in the Petition to determine if the situation meets the statutory, or legal, requirements for an ex parte order.'),
    vague: q(7, 'The allegations are vague. They lack a clear and understandable description of the time, place, or acts of the incident.'),
    noFees: q(8, 'There are no fees associated with this kind of case.'),
    service: q(8, 'A correct, current address is helpful so that the Respondent can be served with copies of the court\'s orders and other papers. If the Respondent is not served with those copies, they may not be held responsible for violating the order.'),
    public: q(8, 'The Petition is a public document. A copy of the Petition will be kept in the Court\'s file.'),
    sentToResp: q(8, 'Also, if an Ex Parte Order for Protection is granted or if the case is set for a hearing, a copy of the Petition will be sent to the Respondent.'),
    names: q(8, 'Fill in your name and the Respondent\'s full name.'),
    county: q(8, 'Fill in the name of the county where the case will be filed and the court name.'),
    residency: q(8, 'there is no minimum residency requirement for filing a Petition.'),
    cases: q(8, 'Make sure you list all the requested information about every court case in Paragraph 4 involving the Respondent, any child you may have with the Respondent, or yourself and note if you are in school with the Respondent, along with the school corporation so the school can be notified.'),
    pubAddrFill: q(9, 'If you are not represented by an attorney, fill in your public mailing address in Paragraph 6 of the Petition.'),
    notSecret: q(9, 'This address will NOT be kept secret, so you should use a mailing address that you feel comfortable having public.'),
    confAddr: q(9, 'The address you place on the Confidential Form, PO-0104 will be kept confidential.'),
    acp: q(9, 'If the order has been granted by the court, you may be eligible to obtain a confidential address through the Attorney General\'s Address Confidentiality Program (ACP).'),
    acpPhone: q(9, 'Call the ACP at: (317) 232-4747'),
    onlyYou: q(9, 'If you do not list the names of other family or household members you want protected in Paragraph 9 (and also list those people on the Confidential Form), you will be the only person protected by the Order for Protection.'),
    affidavit: q(9, 'you must attach to the Petition affidavits by the people who do have personal knowledge of the facts that support the granting of an Order for Protection.'),
    sign: q(9, 'Remember to sign and date the Petition.'),
    // Added 17 November 2026 after reading PO-0102 in full: answers the page did not yet offer
    forChild: q(1, 'If you want to apply for an Order for Protection on behalf of a child, please ask the Clerk of the Court for the proper Instruction booklet and Petition.'),
    indianaRegistry: q(1, 'Even without this information, the protection order will still be included in the Indiana Protection Order Registry.'),
    carry: q(1, 'It is highly recommended you carry your Order For Protection with you at all times, especially if you are traveling outside the State of Indiana.'),
    dvSexual: q(2, 'causing a family or household member to involuntarily engage in sexual activity by force, threat of force, or duress'),
    dvAnimal: q(2, 'beating, torturing, mutilating, or killing a vertebrate animal without justification with an intent to threaten, intimidate, coerce, harass or terrorize a family or household member.'),
    socialMedia: q(3, '(3) Posting on social media, if the post: (A) is directed to the victim; or (B) refers to the victim, directly or indirectly.'),
    secondPetition: q(4, 'If you have more than 9 household members who need protection, a second petition must be filed, and a separate order must grant protection for the additional household members that need protection.'),
    juvenile: q(4, 'If the Respondent is under 18 and still lives at home (is not "emancipated"), any court of record can hear the Petition. If a hearing is set, the case may be transferred to juvenile court.'),
    lawComputer: q(5, 'The information on this form is entered into a computer that law enforcement officers (police, sheriff, etc.) can access.'),
    keepNumber: q(6, 'Allow Petitioner or a child to continue to use a telephone number for which Petitioner will be financially responsible.'),
    lawyer: q(7, 'In general, you have the right to file a Petition and to defend against one and go to court with or without an attorney.'),
    lawyer2: q(7, 'Because your situation may involve unique problems, you may want to consult with an attorney.'),
    everyDetail: q(7, 'It is important to pay attention to every detail in filling out your Petition for an Ex Parte Order for Protection.'),
    denyFamily: q(7, 'The parties do not fit the statutory, or legal, definition of "family or household member."'),
    denyResidency: q(7, 'The parties do not meet Indiana residency or employment requirements.'),
    denyDefs: q(7, 'The factual allegations do not meet the statutory, or legal, definitions of "domestic or family violence," "stalking," or of a "sex offense."'),
    denyAffidavit: q(8, 'If you are relying solely on what another person saw or told you, a failure to have a sworn affidavit from that other person.'),
    noService: q(8, 'Without service, there will not be a court hearing (if one has been set) and your Ex Parte Order will expire unless the Judge extends it.'),
    copies: q(9, 'If you get an Ex Parte Order for Protection, make sure you get several copies from the clerk that are file-stamped and that have the judge\'s signature on them.'),
    hearingDate: q(9, 'If the court must hold a hearing on your Petition, make sure you know the correct date and time of the hearing before you leave the Clerk\'s office.'),
    hearingPrep: q(9, 'If the court holds a hearing on your Petition, go to the court hearing with any and all evidence you might have. If there are any witnesses to the Respondent\'s conduct, they must also be at the hearing.'),
    // Definitions the court itself wrote, shown when a word's question mark is tapped (terms.js)
    defPetitioner: q(1, 'The protected person is called the "Petitioner."'),
    defRespondent: q(1, 'The Petitioner must file a Petition in a court of record, against the other person, called the "Respondent."'),
    defOrders: q(1, 'These court orders are called "Orders for Protection". There are two (2) kinds of Orders for Protection--an Ex Parte Order for Protection, which may be issued without a hearing, and an Order for Protection Issued After a Hearing.'),
    defExParte: q(7, 'The term ex parte means one-sided.'),
    defExParte2: q(7, 'An ex parte order is contrary to this principle. It is issued after the judge has only heard one side of the case, and before the opposing side even has notice that legal action is being taken against them.'),
    famLead: q(2, 'The Petitioner and Respondent are "family or household members" if:'),
    defSexOffense: q(3, 'A "sex offense" means one of the following crimes under Indiana law (Indiana Code § 35-42-4):'),
    defPetition: q(5, 'this is the form used by the Petitioner to ask the Judge to issue an Order for Protection and also to ask for a hearing, if a hearing is required by law.'),
    defConfidential: q(5, 'this is the form used by the Petitioner and the Clerk of the court to record important information about the people involved in the case.'),
    defService: q(8, 'Service is very important. It tells the Respondent about the order and about the hearing (if one has been set).'),
    // Indiana Judicial Branch glossary (saved text in sources/indiana-glossary.txt); an online page, so no page number
    gAffidavit: q(null, 'A voluntary declaration of facts written down and sworn to by the declarant under oath.', 'glossary'),
    gEvidence: q(null, 'Testimony, documents, and tangible objects that tend to prove or disprove the existence of an alleged fact.', 'glossary'),
    gWitness: q(null, 'One who testifies under oath to what he/she saw, heard, or otherwise.', 'glossary'),
    gTestimony: q(null, 'Evidence that a competent witness under oath or affirmation gives at a trial or deposition, or by affidavit.', 'glossary'),
    gClerk: q(null, 'Court official who keeps court records and, official files. Each county has a clerk and the appellate courts have a clerk.', 'glossary'),
    gProSe: q(null, 'A Latin term to describe a person, not represented by an attorney, who is representing himself or herself in a case.', 'glossary'),
    gAttorney: q(null, 'A person who has been trained and licensed to represent others in legal matters.', 'glossary'),
    gPetition: q(null, 'A formal written request made to a court.', 'glossary'),
    gFileStamped: q(null, 'A document that has the official stamp of a clerk\'s office indicating the date on which a document was accepted for filing.', 'glossary'),
    gDeposition: q(null, 'A witness\'s recorded out-of-court testimony that may later be reduced to writing for later use in court.', 'glossary'),
    gAppellate: q(null, 'A court that hears appeals from a lower court.', 'glossary'),
    gDefendant: q(null, 'In a criminal case, the person who is charged with a crime; in a civil case, the person sued by the plaintiff.', 'glossary'),
    gOrder: q(null, 'A written or oral command or direction delivered by a court or judge that resolves a matter and/or directs the parties to do something.', 'glossary'),
    gProsecutor: q(null, 'The public official elected in each county to conduct criminal prosecutions on behalf of the state or people.', 'glossary'),
    gRight: q(null, 'A power, privilege, or immunity secured to a person by law.', 'glossary'),
    gTrial: q(null, 'Proceedings in open court where evidence is presented and arguments are made before a judge and sometimes a jury, concluding with a verdict or judgment.', 'glossary'),
    // PO-0100
    petPublic: q(1, 'IMPORTANT: This is a public document and a copy of it will be placed in the Court\'s file. A copy may also be sent to the Respondent.', 'po0100'),
    indefinite: q(2, 'For this reason, any order of protection entered in this case should be effective indefinitely.', 'po0100'),
    acpEmail: q(3, 'Email the ACP at: confidential@atg.state.in.us to get information on how to participate in that program.', 'po0100'),
    present: q(3, 'List the names of all of the people who were present during the incident. You must include your own name if you were present:', 'po0100'),
    expenses: q(6, 'specify the amount for each expense and bring documentation of the expense with you to Court for the Hearing', 'po0100'),
    firearmsList: q(7, 'list each item below and attach an additional sheet of paper if necessary', 'po0100'),
    wireless: q(7, 'A wireless service provider\'s normal requirements for setting up a new cellular telephone account still apply.', 'po0100'),
    failAppear: q(8, 'I understand that if a Hearing is set, and if I fail to appear for the Hearing, the Court may terminate the Ex Parte Order and/or dismiss the case.', 'po0100'),
    beliefAff: q(8, 'If this Petition is made solely on the basis of Petitioner\'s information and belief, Petitioner must attach affidavits by one or more persons who have personal knowledge of the facts stated.', 'po0100'),
    // PO-0104
    lawOnly: q(1, 'For use by Court, Clerk, Prosecuting Attorney, and Law Enforcement Personnel ONLY', 'po0104'),
    nonProtected: q(1, 'List the name(s), age, race, and sex of any person(s) residing at the household of the protected person who are NOT PROTECTED parties.', 'po0104'),
    notifyQ: q(2, 'Do you wish to receive notifications when the order is issued, served, and about to expire?', 'po0104'),
    notifyMatch: q(2, 'You must provide data in the proper fields above to match the Method of notification chosen.', 'po0104'),
    textFees: q(2, 'The user will incur standard text-messaging fees for any messages received.', 'po0104'),
    keepUpdated: q(2, 'The user is responsible to notify the Clerk\'s office of any changes to their contact information which may include their cell phone number and email address.', 'po0104'),
    // PNW-0102
    excluded: q(1, 'the confidential information is to remain excluded from public access in accordance with the authority listed below', 'pnw0102'),
    // Added 2 December 2026 for "What the judge looks for" beside the What happened box (LOOKFOR)
    specific: q(8, 'Read each item carefully and fill in the necessary information. Be specific.'),
    describe: q(3, 'Describe what happened in each of the above incidents including the date(s), place(s) and witnesses to each incident', 'po0100'),
    // Added 2 December 2026 for the four kinds of order side by side (COMPARE). The first three are the exact
    // words a table cell rests on, cut from longer quotations above, so each cell cites only what it shows.
    dvOneOrMore: q(2, 'a family or household member committed one or more of the following acts'),
    exParteNoHearing: q(1, 'an Ex Parte Order for Protection, which may be issued without a hearing'),
    harassRepeat: q(3, 'repeated or continuing impermissible contact'),
    // The crimes that count as a "sex offense", listed after defSexOffense (PO-0102, pages 3 and 4)
    sx1: q(3, 'Rape'),
    sx2: q(3, 'Criminal deviate conduct (repealed)'),
    sx3: q(3, 'Child molesting'),
    sx4: q(3, 'Child exploitation--Possession of child pornography'),
    sx5: q(3, 'Vicarious sexual gratification--Performing sexual conduct in the presence of a minor'),
    sx6: q(3, 'Child solicitation'),
    sx7: q(3, 'Child seduction'),
    sx8: q(4, 'Sexual battery'),
    sx9: q(4, 'Sexual misconduct with a minor'),
    sx10: q(4, 'Unlawful employment near children by a sexual predator'),
    sx11: q(4, 'Sex offender residency offense'),
    sx12: q(4, 'Sex offender Internet offense'),
    sx13: q(4, 'Inappropriate communication with child'),
    sx14: q(4, 'Serious sex offender entering school property'),
    // Added 3 December 2026 for the acts step's "What this choice means" boxes. dvSexualFull runs on past dvSexual
    // into the instructions' own plain wording; impermLead is the line that opens the impermissible-contact list.
    dvSexualFull: q(2, 'causing a family or household member to involuntarily engage in sexual activity by force, threat of force, or duress--in other words, forcing someone to engage in a sexual act against the person\'s will'),
    impermLead: q(3, '"Impermissible contact" includes (but is not limited to):')
  };
  const SEX_OFFENSES = ['sx1', 'sx2', 'sx3', 'sx4', 'sx5', 'sx6', 'sx7', 'sx8', 'sx9', 'sx10', 'sx11', 'sx12', 'sx13', 'sx14'];

  const SECTIONS = ['Before you begin', 'Protected person', 'Household members', 'Respondent', 'Relationship', 'Cases', 'Filing reason', 'Committed acts', 'Incident details', 'Relief', 'Your contact details', 'Notifications', 'Public mailing address', 'Where to file', 'Sign', 'Review', 'Documents'];

  /* The seventeen sections grouped into six parts for the bar at the top of the page. The order is the one two
     magistrates asked for: the people and what happened first, where to file last. PANELS below is in section order. */
  const PHASES = [
    { name: 'The people', sections: [0, 1, 2, 3, 4, 5] },
    { name: 'What happened', sections: [6, 7, 8] },
    { name: 'What you are asking for', sections: [9] },
    { name: 'How the court reaches you', sections: [10, 11, 12] },
    { name: 'Where you are filing', sections: [13] },
    { name: 'Sign and review', sections: [14, 15, 16] }
  ];

  /* Shown on the first page only. Each figure was read in its source on 17 November 2026; the source's own
     words are kept beside it so the wording on the page can be checked against them.
     - NCADV, "Domestic Violence in Indiana" (2020), citing the CDC's National Intimate Partner and Sexual Violence
       Survey, 2010-2012 State Report: "42.5% of Indiana women and 27.9% of Indiana men experience intimate partner
       physical violence, intimate partner sexual violence and/or intimate partner stalking in their lifetimes."
     - NNEDV, 20th Annual Domestic Violence Counts Report, Indiana summary: "On September 10, 2025, 39 out of 39
       (100%) identified domestic violence programs in Indiana participated"; "2,459 Victims Served"; "Programs'
       hotlines received 568 contacts, averaging nearly 24 contacts per hour."
     - thehotline.org: "800.799.SAFE (7233)" and "Text START to 88788". */
  const SUPPORT = {
    stats: [
      { icon: 'people', pre: 'About', fig: '4 in 10', bold: 'experience violence or stalking by a partner', n: 'About 4 in 10', t: 'women in Indiana, and nearly 3 in 10 men, experience violence or stalking by a partner in their lifetime.', src: 'CDC survey, 2010 to 2012 (42.5% and 27.9%)', url: 'https://www.indianapca.org/wp-content/uploads/2021/10/ncadv_indiana_fact_sheet_2020.pdf' },
      { icon: 'home', fig: '2,459', bold: 'helped by Indiana domestic violence programs', n: '2,459', t: 'adults and children were helped by Indiana domestic violence programs in a single day.', src: 'NNEDV count, 10 September 2025', url: 'https://nnedv.org/wp-content/uploads/2026/03/20th-Annual-DV-Counts-Report-Indiana-Summary.pdf' },
      { icon: 'phone', pre: 'Nearly', fig: '24', unit: 'an hour', bold: 'calls and messages reached Indiana hotlines', n: 'Nearly 24 an hour', t: 'calls and messages reached Indiana hotlines that same day, 568 in all.', src: 'NNEDV count, 10 September 2025', url: 'https://nnedv.org/wp-content/uploads/2026/03/20th-Annual-DV-Counts-Report-Indiana-Summary.pdf' }
    ],
    hotline: { name: 'National Domestic Violence Hotline', phone: '1-800-799-7233', tel: '18007997233', text: 'text START to 88788', url: 'https://www.thehotline.org/' },
    local: { name: 'Indiana Coalition Against Domestic Violence', url: 'https://icadvinc.org/' },
    /* The landing page's help sections. Each line was read on the organization's own page on 18 November 2026:
       - thehotline.org: "Free. Confidential. 24/7.", "1.800.799.SAFE (7233)", "Text START to 88788", "Chat with a Live Advocate".
       - in.gov/courts/selfservice/protection-orders: heading "Find a Victim Advocate in Your Area"; "visit the Indiana
         Coalition Against Domestic Violence (ICADV) website or call their 24-hour statewide hotline at 1.800.332.7385";
         "The following organizations are users of Indiana's advocate access to file petitions for protection orders online."
         ICADV's own page lists that number under another heading, so the page names the courts as the source.
       - in.gov/fssa/indiana-211: "Dial 211 or 866-211-9966 for help". That page states no hours.
       - icadvinc.org/find-help/dv-programs: "locate domestic violence programs located throughout Indiana", by region. */
    talkSub: 'The National Domestic Violence Hotline is free, confidential and open 24/7.',
    talk: [
      { icon: 'call', label: 'Call', big: '1-800-799-7233', href: 'tel:18007997233', note: 'National Domestic Violence Hotline, 24/7' },
      { icon: 'text', label: 'Text', big: 'START to 88788', href: 'sms:88788?body=START', note: 'National Domestic Violence Hotline' },
      { icon: 'call', label: 'Call in Indiana', big: '1-800-332-7385', href: 'tel:18003327385', note: 'The 24-hour statewide hotline the Indiana courts list for the Indiana Coalition Against Domestic Violence' },
      { icon: 'pin', label: 'Dial 2-1-1', big: 'or 1-866-211-9966', href: 'tel:18662119966', note: 'Indiana 211, for help finding local services' }
    ],
    nearSub: 'Advocates, local programs and live chat.',
    near: [
      { icon: 'pin', title: 'Find a victim advocate in your area', text: 'The Indiana courts list organizations whose advocates can file petitions for protection orders online.', src: 'Self-Service Legal Center', url: 'https://www.in.gov/courts/selfservice/protection-orders/' },
      { icon: 'people', title: 'Find a local domestic violence program', text: 'Domestic violence programs throughout Indiana, listed by region.', src: 'ICADV', url: 'https://icadvinc.org/find-help/dv-programs' },
      { icon: 'chat', title: 'Chat with an advocate online', text: 'Live chat with the National Domestic Violence Hotline, any time.', src: 'thehotline.org', url: 'https://www.thehotline.org/' }
    ]
  };

  const ask = (qText, intro, quotes) => ({ q: qText, intro, quotes });
  const refuse = (qText) => ({ q: qText, refuse: true });
  const says = 'The instructions say:';
  const PANELS = [
    [ask('Do I need their correct name?', 'Yes. The instructions say:', ['notice']), ask('Does it cost anything?', says, ['noFees']), ask('Do I need a lawyer?', 'No, though the instructions suggest thinking about one:', ['lawyer', 'lawyer2']), ask('Can the clerk give me legal advice?', 'No, and it is not a brush-off. Court staff must stay neutral between both sides, and the line between information and advice is not clearly drawn, so they say less. The instructions say:', ['clerk']), ask('Can the clerk help me fill it in?', 'The instructions do not say whether the clerk helps with the form. What they do say is:', ['clerk']), ask('What if I am filing for a child?', 'That uses a different booklet and petition. The instructions say:', ['forChild'])],
    [ask('Who can see the petition?', says, ['public', 'sentToResp']), ask('Who sees the confidential form?', says, ['confidential']), ask('Will I be charged for texts?', 'The confidential form says:', ['textFees'])],
    [ask('Who decides who is protected?', says, ['judgeDecides']), ask('Is there a limit on how many?', 'Nine on one order. The instructions say:', ['nine', 'secondPetition']), ask('What if I leave someone off?', says, ['onlyYou']), ask('Who else do I list on the confidential form?', 'People who live with you and are not protected. The confidential form says:', ['nonProtected'])],
    [ask('What if I don\'t know their date of birth?', 'The order still applies. The instructions say:', ['registry', 'indianaRegistry', 'stillValid']), ask('Why does their address matter?', says, ['service']), ask('What if they cannot be served?', says, ['noService']), ask('Who sees their description?', 'It goes on the confidential form, which is marked:', ['lawOnly']), ask('What if there is more than one person?', 'Each person is a separate case. The instructions say:', ['oneResp']), ask('What if they are under 18?', says, ['juvenile']), ask('Will the respondent be told about the petition?', says, ['sentToResp', 'defService'])],
    [ask('What counts as a family or household member?', 'The instructions list several relationships, including:', ['spouse', 'dating', 'child']), ask('Do they have to be family?', 'Not for every kind of order. The instructions say:', ['notHousehold']), ask('What if they were convicted?', says, ['lifetime', 'convInfo'])],
    [ask('Which cases do I list?', says, ['cases']), ask('Why does the court ask about school?', 'So the school can be told. The instructions say:', ['cases'])],
    [ask('What counts as domestic or family violence?', 'The instructions define it as any of these acts by a family or household member:', ['dvDef', 'dvActs', 'dvFear', 'dvSexual', 'dvAnimal']), ask('What counts as stalking?', 'Indiana Code 35-45-10-1, as quoted in the instructions:', ['stalking', 'course']), ask('What counts as harassment?', 'Indiana Code 34-6-2-51.5, as quoted in the instructions:', ['harassment', 'impermissible', 'socialMedia']), ask('What counts as a sex offense?', 'The instructions list the crimes that count:', ['defSexOffense'].concat(SEX_OFFENSES)), ask('Does a criminal charge have to be filed?', 'Not for stalking or a sex offense. The instructions say:', ['noCharges']), refuse('Which one should I pick?')],
    [ask('What counts as attempting, threatening or causing physical harm?', says, ['dvDef', 'dvActs']), ask('What counts as forced sexual activity?', says, ['dvDef', 'dvSexualFull']), ask('What counts as harming an animal?', says, ['dvDef', 'dvAnimal']),
      ask('What is impermissible contact?', says, ['impermLead', 'impermissible', 'socialMedia']), ask('Does harassment mean a hearing?', 'If harassment is the only basis, yes. The instructions say:', ['harassAlone'])],
    [ask('How much detail does the judge need?', says, ['everyDetail', 'vague']), ask('Why are petitions denied?', 'The instructions list these common reasons:', ['denyFamily', 'denyResidency', 'denyDefs', 'vague', 'denyAffidavit']), ask('Who do I list as present?', 'The petition says:', ['present']), ask('Will they see what I write?', 'Yes, if an order is granted or a hearing is set. The instructions say:', ['public', 'sentToResp']), refuse('Is one incident enough?')],
    [ask('Can I ask for a hearing myself?', says, ['askHearing']), ask('Do I need receipts?', 'The petition says to', ['expenses']), ask('Can I keep my phone number?', 'A judge can order this once a hearing has been held. The instructions list:', ['keepNumber', 'wireless']), ask('How long does an order last?', says, ['duration']), refuse('Will the judge grant all of these?')],
    [ask('Who can see the petition?', says, ['public', 'sentToResp']), ask('Who sees the confidential form?', says, ['confidential']), ask('Will I be charged for texts?', 'The confidential form says:', ['textFees'])],
    [ask('What notifications can I get?', 'The confidential form asks:', ['notifyQ']), ask('Will I be charged for texts?', 'The confidential form says:', ['textFees']), ask('What if my phone or email changes?', 'The confidential form says:', ['keepUpdated'])],
    [ask('What is the Address Confidentiality Program?', 'The two court documents give different ways to contact it:', ['acp', 'acpPhone', 'acpEmail']), ask('Will this address be kept secret?', 'No. The instructions say:', ['notSecret']), ask('Is the address on the confidential form kept secret?', says, ['confAddr'])],
    [ask('Do I have to have lived here a while?', 'No. The instructions say', ['residency']), ask('Does it cost anything?', says, ['noFees'])],
    [ask('What if I only know from someone else?', 'The petition says:', ['beliefAff']), ask('What happens if I miss the hearing?', 'The petition says:', ['failAppear']), refuse('Is my petition good enough?')],
    [ask('What happens after I file?', says, ['notAuto', 'detail', 'hearingDate']), ask('How do I prepare for a hearing?', says, ['hearingPrep']), ask('What should I do with the order if I get one?', says, ['copies', 'carry']), ask('How long does an order last?', says, ['duration']), ask('How do I get copies of the order?', says, ['copies']), ask('Is the order valid in other states?', says, ['stillValid', 'carry']), refuse('Will I get the order?')],
    [ask('What is the Notice of Exclusion?', says, ['exclusion']), ask('Who sees the confidential form?', says, ['confidential']), ask('Is the petition public?', 'The petition itself says:', ['petPublic'])]
  ];

  const has = (a, k, v) => (a[k] || []).includes(v);
  const anyRelief = (a, ...v) => (a.relief || []).some(x => v.includes(x));
  const sexOpts = [{ v: 'male', l: 'Male' }, { v: 'female', l: 'Female' }];
  /* An address is five answers, each its own data field: <base>Street, Unit, City, State, Zip. */
  const addr = base => [{ id: base + 'Street', label: 'Street address', wide: true }, { id: base + 'Unit', label: 'Apartment or unit, if any' }, { id: base + 'City', label: 'City' }, { id: base + 'State', label: 'State', as: 'state' }, { id: base + 'Zip', label: 'ZIP code', as: 'zip' }];
  const yn = [{ v: 'yes', l: 'Yes' }, { v: 'no', l: 'No' }];
  /* An act the instructions list inside "Domestic or family violence" (PO-0102 p.2): the definition's opening
     line, then the numbered item for that act. */
  const DV_ACT = (k) => [{ t: 'The court’s definition', q: [{ k: 'dvDef', l: 'Domestic or family violence' }, { k }] }];

  const STEPS = [
    /* Nothing to fill in here: a list of what the petition will ask for, each with the court's reason. */
    { id: 'have', section: 0, optional: true, title: 'Before you begin: what it helps to have ready', help: 'There is nothing to fill in on this page. You can start without all of these, and mark a question “I don’t know yet” when you reach it. Your answers stay on this page only while it is open, so closing it clears them.', icon: 'begin',
      field: { type: 'ready', items: [
        { l: 'The other person\'s correct full name', tag: 'Needed to file', need: true, why: ask('Why do I need their correct name?', says, ['notice']) },
        { l: 'Their date of birth or Social Security number', tag: 'Good to have', why: ask('Why does their date of birth help?', 'You can file without it. The instructions say:', ['registry', 'indianaRegistry', 'stillValid']) },
        { l: 'Their current address', tag: 'Good to have', why: ask('Why does their address help?', says, ['service', 'noService']) },
        { l: 'Dates and places of what happened, and who was there', tag: 'Good to have', why: ask('Why do dates and places matter?', 'The judge reads these closely. The instructions say:', ['everyDetail', 'vague']) },
        { l: 'Names and dates of birth of anyone else you want protected', tag: 'Good to have', why: ask('Why list the other people?', says, ['onlyYou']) },
        { l: 'Numbers of other court cases involving them, you, or a child you share', tag: 'Good to have', why: ask('Why does the court ask about other cases?', says, ['cases']) }] } },

    { id: 'pname', section: 1, title: 'What is your full legal name?', help: 'This goes on the petition as the petitioner.', helpQuote: 'names', helpLabel: 'What does the form say?', icon: 'pname',
      field: { type: 'group', items: [{ id: 'pfirst', label: 'First name' }, { id: 'pmiddle', label: 'Middle name, if any' }, { id: 'plast', label: 'Last name' }, { id: 'psuffix', label: 'Suffix, if any', as: 'suffix' }, { id: 'ptitle', label: 'Title, if any', as: 'title' }] } },
    { id: 'pident', section: 1, title: 'Your date of birth, sex, and race', help: 'These go on the confidential form only.', helpQuote: 'confidential', icon: 'rdob',
      field: { type: 'group', items: [{ id: 'pdob', label: 'Date of birth', as: 'dob' }, { id: 'psex', label: 'Sex', kind: 'choice', options: sexOpts }, { id: 'prace', label: 'Race', as: 'race' }] } },
    /* "family or household members" is the court's term (PO-0102 p.4 and p.9); the page offers its court definition
       as a chip (terms.js). No explanation of our own of who qualifies. */
    { id: 'others', section: 2, title: 'Do you want any of your family or household members protected?', help: 'Only the people you name can be covered by the order.',
      field: { type: 'choice', options: [{ v: 'yes', l: 'Yes' }, { v: 'no', l: 'No, only me', cost: 'onlyYou' }] } },
    /* Names go in Paragraph 9 of the petition and on the confidential form (PO-0102 p.9, onlyYou); the confidential
       form's "Other protected parties" also asks age, date of birth, sex and race. At nine people the list stops
       and shows the IDACS/NCIC limit and the second-petition rule (PO-0102 p.4) in place of "Add a person". */
    { id: 'hhPeople', section: 2, show: a => a.others === 'yes', title: 'Who else do you want protected?', help: 'Their names go on both the petition and the confidential form. Date of birth, sex, and race go on the confidential form only.', helpQuote: 'onlyYou', explain: ['judgeDecides'], explainTitle: 'Who is protected', icon: 'hhNames',
      field: { type: 'records', itemLabel: 'Person', addLabel: 'Add a person', max: 9, maxNote: ['nine', 'secondPetition'], items: [{ id: 'first', label: 'First name' }, { id: 'middle', label: 'Middle name, if any' }, { id: 'last', label: 'Last name' }, { id: 'dob', label: 'Date of birth', as: 'dob' }, { id: 'age', label: 'Age', as: 'years' }, { id: 'sex', label: 'Sex', kind: 'choice', options: sexOpts }, { id: 'race', label: 'Race', as: 'race' }] } },
    { id: 'nonProt', section: 2, title: 'Does anyone else live with you who will not be protected?', help: 'The confidential form asks for everyone in your home.', helpQuote: 'nonProtected', field: { type: 'choice', options: yn } },
    { id: 'npPeople', section: 2, show: a => a.nonProt === 'yes', title: 'Who else lives with you?', help: 'Confidential form only.', icon: 'hhNames',
      field: { type: 'records', itemLabel: 'Person', addLabel: 'Add a person', items: [{ id: 'first', label: 'First name' }, { id: 'middle', label: 'Middle name, if any' }, { id: 'last', label: 'Last name' }, { id: 'age', label: 'Age', as: 'years' }, { id: 'sex', label: 'Sex', kind: 'choice', options: sexOpts }, { id: 'race', label: 'Race', as: 'race' }] } },

    { id: 'rname', section: 3, title: 'What is the respondent\'s full name?', help: 'Required to file.', helpQuote: 'notice', icon: 'rname',
      field: { type: 'group', items: [{ id: 'rfirst', label: 'First name' }, { id: 'rmiddle', label: 'Middle name, if any' }, { id: 'rlast', label: 'Last name' }, { id: 'rsuffix', label: 'Suffix, if any', as: 'suffix' }, { id: 'rtitle', label: 'Title, if any', as: 'title' }] } },
    { id: 'rdob', section: 3, title: 'What is their date of birth?', help: 'Needed, with or instead of their Social Security number, for the national registry.', helpQuote: 'registry', icon: 'rdob', optional: true, field: { type: 'text', as: 'dob' } },
    { id: 'rage', section: 3, show: a => !(a.rdob || '').trim(), title: 'About how old are they?', help: 'The petition asks for their age. If you gave their date of birth, it is worked out for you.', icon: 'rdob', optional: true, field: { type: 'text', as: 'years', placeholder: 'Years' } },
    { id: 'rssn', section: 3, title: 'What is their Social Security number?', help: 'Can be given instead of their date of birth. Confidential form only.', icon: 'rssn', optional: true, field: { type: 'text', as: 'ssn' } },
    { id: 'raddr', section: 3, title: 'What is their current address?', help: 'Used to serve them with the order.', helpQuote: 'service', icon: 'raddr', optional: true, field: { type: 'group', items: addr('raddr') } },
    { id: 'rdesc', section: 3, title: 'What do they look like?', help: 'Law enforcement officers can look this up. It goes on the confidential form.', helpQuote: 'lawComputer', icon: 'rname', optional: true,
      field: { type: 'group', items: [{ id: 'rsex', label: 'Sex', kind: 'choice', options: sexOpts }, { id: 'rrace', label: 'Race', as: 'race' }, { id: 'rhair', label: 'Hair color', as: 'hair' }, { id: 'reyes', label: 'Eye color', as: 'eyes' }, { id: 'rheightFt', label: 'Height: feet', as: 'feet' }, { id: 'rheightIn', label: 'inches', as: 'inches' }, { id: 'rweight', label: 'Weight in pounds', as: 'pounds' }, { id: 'rmark', label: 'Kind of mark, if any', as: 'mark' }, { id: 'rscars', label: 'Scars or tattoos, and where', wide: true }] } },
    { id: 'rcontact', section: 3, title: 'How can they be reached?', help: 'Confidential form only. Leave blank anything you don\'t know.', icon: 'pubEmail', optional: true,
      field: { type: 'group', items: [{ id: 'rcell', label: 'Cell', as: 'phone' }, { id: 'rhomePh', label: 'Home', as: 'phone' }, { id: 'rworkPh', label: 'Work', as: 'phone' }, { id: 'remail', label: 'Email', as: 'email' }] } },
    { id: 'rplaces', section: 3, title: 'Where do they work, or where are they usually found?', help: 'Helps an officer find them to serve the order. You can list more than one place, one per line.', icon: 'raddr', optional: true, field: { type: 'textarea' } },

    { id: 'rel', section: 4, title: 'Which of these are true of you and the respondent?', help: 'Choose all that apply. The relationship category is worked out from your answers.', icon: 'relationship',
      field: { type: 'multi', options: [
        { v: 'spouse', l: 'We are or were married' }, { v: 'lived', l: 'We lived together in an intimate relationship' }, { v: 'dating', l: 'We are dating or used to date' }, { v: 'sexual', l: 'We are or were in a sexual relationship' },
        /* The example in the "related by marriage" label is the court's own, from the PO-0102 instructions. */
        { v: 'child', l: 'We have a child together' }, { v: 'adopted', l: 'I have adopted their child' }, { v: 'blood', l: 'We are related by blood or adoption' }, { v: 'marriage', l: 'We are or were related by marriage (for example, a step-brother and a step-sister)' },
        { v: 'guardian', l: 'One of us was the other\'s guardian, ward, custodian, or foster parent' }, { v: 'conviction', l: 'They were convicted of a sex or violent offense against me' }, { v: 'none', l: 'None of these' }] } },
    { id: 'conv', section: 4, show: a => has(a, 'rel', 'conviction'), title: 'Details of the conviction', help: 'If they must register for life, the petition asks for an order with no end date.', helpQuote: 'indefinite', icon: 'caseList',
      field: { type: 'group', items: [{ id: 'convCause', label: 'Cause number' }, { id: 'convCourt', label: 'Court' }, { id: 'convState', label: 'State', as: 'state' }, { id: 'convDate', label: 'Date of conviction', as: 'date' }] } },

    { id: 'hasCases', section: 5, title: 'Are there other court cases involving the respondent, you, or a child you share?', help: 'Include your own cases. Divorce, protection orders, paternity, guardianship, criminal, juvenile, civil, and military protection orders all count.',
      field: { type: 'choice', options: [{ v: 'yes', l: 'Yes' }, { v: 'no', l: 'No' }, { v: 'unsure', l: 'I\'m not sure' }] } },
    { id: 'caseRecords', section: 5, show: a => a.hasCases === 'yes', title: 'Which cases?', help: 'More than five continue on an attachment, which is added for you.', icon: 'caseList',
      field: { type: 'records', itemLabel: 'Case', addLabel: 'Add a case', items: [{ id: 'name', label: 'Case name', wide: true }, { id: 'no', label: 'Case number' }, { id: 'type', label: 'Case type', as: 'casetype' }, { id: 'where', label: 'County and state' }] } },
    { id: 'school', section: 5, title: 'Do you and the respondent attend the same school?', field: { type: 'choice', options: yn } },
    { id: 'schoolInfo', section: 5, show: a => a.school === 'yes', title: 'Which school?', help: 'So the school can be notified.', helpQuote: 'cases', icon: 'caseList',
      field: { type: 'group', items: [{ id: 'schoolName', label: 'School' }, { id: 'schoolCorp', label: 'School corporation' }] } },

    /* The notice sits on the first question that asks what happened (it was on `acts` until the reorder of 4 December 2026). */
    { id: 'facts', section: 6, care: 'The next questions ask about what happened to you. You can stop and take a break at any point. Your answers stay on this page while it is open.', title: 'Which of these has the respondent done?', help: 'Choose everything that applies. The next question asks which kind of order this is.', icon: 'happened',
      field: { type: 'multi', options: [
        { v: 'hurt', l: 'Hurt me, tried to hurt me, or threatened to' }, { v: 'fear', l: 'Made me afraid they would hurt me' }, { v: 'sexual', l: 'Forced me into sexual activity' },
        { v: 'repeat', l: 'Followed, contacted, or posted about me more than once when I did not want it' }, { v: 'animal', l: 'Hurt or killed an animal to frighten me' }, { v: 'other', l: 'Something else' }] } },
    { id: 'reason', section: 6, title: 'Which kind of protection order are you asking for?', help: 'Each one has a legal definition. Compare the four side by side below, or tap Explain next to one, before you choose.', icon: 'reason',
      field: { type: 'choice', options: [
        { v: 'dv', l: 'Domestic or family violence', note: 'The respondent has to be a family or household member. The Relationship questions check this.' },
        { v: 'stalking', l: 'Stalking' }, { v: 'sex', l: 'A sex offense' }, { v: 'harassment', l: 'Repeated acts of harassment', cost: 'harassAlone' }] } },

    { id: 'acts', section: 7, title: 'Which of these acts are you describing in this petition?', help: 'Some choices change what the court can grant today. That is shown next to the choice.', icon: 'acts',
      /* Every option has an Explain button (prepare.js OPTION_HELP) and, once ticked, "What this choice means" boxes
         (means): court text only, quoted word for word with its page. Each box: t = title, q = quotations in order
         (l names the term a quotation defines), list = quotations shown as a list. The harassment hearing box (cost)
         is unchanged. The panel's "What is impermissible contact?" is not offered in this step's chip row
         (noPanelChip): its answer is in the stalking and harassment boxes instead. */
      noPanelChip: true,
      field: { type: 'multi', options: [
        { v: 'attempted', l: 'Attempted to cause physical harm to me', means: DV_ACT('dvActs') },
        { v: 'threatened', l: 'Threatened to cause physical harm to me', means: DV_ACT('dvActs') },
        { v: 'caused', l: 'Caused physical harm to me', means: DV_ACT('dvActs') },
        { v: 'fear', l: 'Placed me in fear of physical harm', means: DV_ACT('dvFear') },
        { v: 'sexual', l: 'Caused me to engage in sexual activity by force, threat of force, or duress', means: DV_ACT('dvSexualFull') },
        { v: 'stalk', l: 'Committed stalking against me', means: [
          { t: 'The court’s definition', q: [{ k: 'stalking', l: 'Stalking' }, { k: 'course' }] },
          { t: 'Impermissible contact', q: [{ k: 'harassment', l: 'Harassment' }, { k: 'impermLead', l: 'Impermissible contact' }, { k: 'impermissible' }, { k: 'socialMedia' }] }] },
        { v: 'sex', l: 'Committed a sex offense against me', means: [{ t: 'The court’s definition', q: [{ k: 'defSexOffense' }], list: SEX_OFFENSES }] },
        { v: 'animal', l: 'Harmed or killed an animal to threaten or frighten a household member', means: DV_ACT('dvAnimal') },
        { v: 'harass', l: 'Committed repeated acts of harassment against me', cost: 'harassAlone', means: [
          { t: 'The court’s definition', q: [{ k: 'harassment', l: 'Harassment' }] },
          { t: 'Impermissible contact', q: [{ k: 'impermLead', l: 'Impermissible contact' }, { k: 'impermissible' }, { k: 'socialMedia' }] }] }] } },

    { id: 'inc', section: 8, title: 'Tell the court what happened, one incident at a time.', help: 'There is no length limit. Give each incident its own date, place, and the people who were there.', icon: 'incidents', field: { type: 'incidents' },
      notice: { text: 'Before you attach anything: the petition and its attachments are public, and the respondent receives a copy.', quote: 'sentToResp' } },

    { id: 'relief', section: 9, title: 'What are you asking the court to order?', help: 'Grouped by when the court can grant it. Choose any. Details for each are asked next.', icon: 'relief',
      field: { type: 'tiers', tiers: [
        { quote: 'tier1', label: 'Can be granted today', options: [
          { v: 'noviolence', l: 'Stop committing or threatening violence, stalking, or sex offenses against me' }, { v: 'noviolenceHH', l: 'The same, for my household members' },
          { v: 'notrack', l: 'No tracking device on me, my household, or our property' }, { v: 'nocontact', l: 'No harassing, contacting, or communicating with me' },
          { v: 'stayaway', l: 'Stay away from my home, school, work, or another place' }, { v: 'stayawayHH', l: 'Stay away from places my household members go' }, { v: 'indefinite', l: 'Make the order last indefinitely (lifetime registered offender only)' }] },
        { quote: 'tier2', label: 'Can be granted today, with a hearing within 30 days', options: [
          { v: 'evict', l: 'Remove them from my home' }, { v: 'possess', l: 'Give me use of our home, a vehicle, or personal items' },
          { v: 'animalProtect', l: 'Stop them from harming, taking, or hiding an animal' }, { v: 'animalCustody', l: 'Give me care and custody of an animal' }, { v: 'otherRelief', l: 'Other relief for my safety or my household\'s' }] },
        { quote: 'tier3', label: 'Only after a hearing', options: [
          { v: 'parentArr', l: 'Set parenting time arrangements' }, { v: 'parentSup', l: 'Require supervised parenting time' }, { v: 'parentDeny', l: 'Deny them parenting time' },
          { v: 'attorney', l: 'Pay my attorney fees' }, { v: 'rent', l: 'Pay rent for my home' }, { v: 'mortgage', l: 'Make mortgage payments for my home' }, { v: 'childSupport', l: 'Pay child support' }, { v: 'maintenance', l: 'Pay support or maintenance for me' },
          { v: 'reimburse', l: 'Repay my medical, counseling, shelter, property, or case costs' }, { v: 'firearmsBan', l: 'No firearms, ammunition, or deadly weapons' }, { v: 'firearmsSurrender', l: 'Surrender their firearms, ammunition, or deadly weapons' }, { v: 'phone', l: 'Transfer a phone number to me' }] }] } },
    { id: 'stayPlace', section: 9, show: a => anyRelief(a, 'stayaway'), title: 'Which places should they stay away from?', icon: 'raddr',
      /* bareIds: the database keeps these questions under the ids they had as one place (stayKind, stayAddrStreet ...), not stayPlace.stayKind; a second place is a new row index. */
      field: { type: 'records', itemLabel: 'Place', addLabel: 'Add another place', bareIds: true, items: [{ id: 'stayKind', label: 'Kind of place', kind: 'choice', options: [{ v: 'residence', l: 'Home' }, { v: 'school', l: 'School' }, { v: 'work', l: 'Work' }, { v: 'other', l: 'Other' }] }, ...addr('stayAddr')] } },
    { id: 'stayHH', section: 9, show: a => anyRelief(a, 'stayawayHH'), title: 'Which places do your household members go?', help: 'A home, school, or workplace.', icon: 'hhNames', field: { type: 'textarea' } },
    { id: 'owners', section: 9, show: a => (a.relief || []).length > 0, title: 'Who owns your home or signs its lease?', help: 'The petition asks this whenever relief is requested.', icon: 'raddr', field: { type: 'textarea' } },
    { id: 'evictAddr', section: 9, show: a => anyRelief(a, 'evict'), title: 'What is the address of the home they should leave?', icon: 'raddr', field: { type: 'group', items: addr('evictAddr') } },
    { id: 'possess', section: 9, show: a => anyRelief(a, 'possess'), title: 'What should you be given the use of?', help: 'Fill in only what applies.', icon: 'relief',
      field: { type: 'group', items: [...addr('possHome'),{ id: 'possCar', label: 'Vehicle, described', wide: true }, { id: 'possItems', label: 'Personal items, described', wide: true }] } },
    { id: 'animals', section: 9, show: a => anyRelief(a, 'animalProtect', 'animalCustody'), title: 'Which animals?', help: 'For example: Max, 9 year old dog, large black lab, pink collar.', icon: 'hhNames',
      field: { type: 'records', itemLabel: 'Animal', addLabel: 'Add an animal', items: [{ id: 'name', label: 'Name' }, { id: 'type', label: 'Age and type' }, { id: 'breed', label: 'Size and breed' }, { id: 'color', label: 'Color and description' }, { id: 'order', label: 'Which order', kind: 'choice', wide: true, options: [{ v: 'protect', l: 'Protect from harm' }, { v: 'custody', l: 'Give me custody' }, { v: 'both', l: 'Both' }] }] } },
    { id: 'otherReliefText', section: 9, show: a => anyRelief(a, 'otherRelief'), title: 'What other relief are you asking for?', help: 'In your own words. The guide cannot write this for you.', icon: 'relief', field: { type: 'textarea' } },
    { id: 'parenting', section: 9, show: a => anyRelief(a, 'parentArr', 'parentSup'), title: 'What parenting time arrangements are you asking for?', help: 'Decided only after a hearing.', icon: 'relationship', field: { type: 'textarea' } },
    { id: 'expenses', section: 9, show: a => anyRelief(a, 'reimburse'), title: 'How much are you asking to be repaid?', help: 'Bring documentation of each expense to the hearing.', helpQuote: 'expenses', helpLabel: 'What does the form say?', icon: 'caseList',
      field: { type: 'group', items: [{ id: 'exMedical', label: 'Medical, $', as: 'money' }, { id: 'exCounsel', label: 'Counseling, $', as: 'money' }, { id: 'exShelter', label: 'Shelter, $', as: 'money' }, { id: 'exRepair', label: 'Repair or replacement of property, $', as: 'money' }, { id: 'exOther', label: 'Other costs of bringing this case, $', as: 'money' }] } },
    { id: 'firearms', section: 9, show: a => anyRelief(a, 'firearmsSurrender'), title: 'Which firearms, ammunition, or weapons should they surrender?', help: 'One per line. More than six continue on an attachment.', helpQuote: 'firearmsList', helpLabel: 'What does the form say?', icon: 'acts',
      field: { type: 'records', itemLabel: 'Item', addLabel: 'Add an item', items: [{ id: 'item', label: 'Description', wide: true }] } },
    { id: 'phones', section: 9, show: a => anyRelief(a, 'phone'), title: 'Which phone numbers should be transferred to you?', help: 'You become responsible for paying for them.', helpQuote: 'keepNumber', icon: 'rssn',
      field: { type: 'records', itemLabel: 'Number', addLabel: 'Add a number', items: [{ id: 'num', label: 'Number and who uses it', wide: true }, { id: 'provider', label: 'Wireless provider' }, { id: 'holder', label: 'Current account holder' }] } },

    { id: 'phome', section: 10, title: 'What is your home address?', help: 'This goes on the confidential form, not the petition. The address printed on the petition comes later.', helpQuote: 'confAddr', icon: 'raddr', field: { type: 'group', items: addr('phome') } },
    { id: 'pubEmail', section: 10, title: 'Which email should be printed on the petition?', help: 'Printed on the petition, which is public and is sent to the respondent.', helpQuote: 'sentToResp', icon: 'pubEmail', optional: true, field: { type: 'text', as: 'email' } },
    { id: 'privEmail', section: 10, title: 'Where can the court reach you privately?', help: 'Use an email the respondent cannot access. It goes on the confidential form.', helpQuote: 'confidential', icon: 'privEmail', field: { type: 'text', as: 'email', notSameAs: 'pubEmail', same: 'This is the same email you chose to print on the petition, which is sent to the respondent.' } },
    { id: 'pphones', section: 10, title: 'Which phone numbers can the court use, and when?', help: 'Confidential form only. Leave out any number they can see.', icon: 'rssn',
      field: { type: 'group', items: [{ id: 'pcell', label: 'Cell', as: 'phone' }, { id: 'phomePh', label: 'Home', as: 'phone' }, { id: 'pwork', label: 'Work', as: 'phone' }, { id: 'preach', label: 'Best times to reach you', as: 'times', wide: true }] } },
    { id: 'notify', section: 10, title: 'Do you want to be told when the order is issued, served, and about to expire?', help: 'The court sends these by email or text.', helpQuote: 'notifyQ', helpLabel: 'What does the form say?',
      field: { type: 'choice', options: [{ v: 'yes', l: 'Yes', cost: 'textFees' }, { v: 'no', l: 'No' }] } },
    { id: 'notifyMethod', section: 10, show: a => a.notify === 'yes', title: 'How should the court notify you?', help: 'The court uses the private email or cell number you gave.', helpQuote: 'notifyMatch', helpLabel: 'What does the form say?',
      field: { type: 'choice', options: [{ v: 'email', l: 'Email' }, { v: 'text', l: 'Text' }] } },

    { id: 'agencies', section: 11, title: 'Which cities or counties should get a copy of the order?', help: 'Where you live, work, or go to school. The portal puts only the first five on the confidential form, so list the most important first.', icon: 'pubEmail',
      field: { type: 'records', itemLabel: 'Place', addLabel: 'Add a place', items: [{ id: 'place', label: 'City or county', wide: true }] } },

    { id: 'pubAddr', section: 12, title: 'What mailing address should the court print on the petition?', help: 'Read this first: the address you enter here is public.', explain: ['notSecret', 'confAddr', 'acp'], acp: true, icon: 'address', field: { type: 'group', items: addr('pubAddr') } },

    { id: 'county', section: 13, title: 'Which Indiana county are you filing in?', help: 'The petition is filed with a court in one county.', icon: 'address', field: { type: 'text', as: 'county' } },
    { id: 'court', section: 13, optional: true, title: 'Which court in that county?', help: 'You do not have to choose one. The petition is filed either way. A county has a circuit court and may have superior courts. Where a county has several, they are numbered, and each numbered court has its own judge. If you are not sure, leave this blank.', helpQuote: 'county', helpLabel: 'What does the form say?', icon: 'address',
      explainTitle: 'Where these court names come from', field: { type: 'text', as: 'court' } },
    { id: 'filedBecause', section: 13, title: 'Why are you filing in this county?', help: 'Choose all that apply. One is enough.', icon: 'raddr',
      field: { type: 'multi', options: [{ v: 'resp', l: 'They live in this county' }, { v: 'incident', l: 'What happened took place in this county' }, { v: 'me', l: 'I live in this county' }] } },

    { id: 'basis', section: 14, title: 'How do you know what this petition says?', help: 'You swear to this under penalty of perjury when you sign.', icon: 'pname',
      field: { type: 'choice', options: [{ v: 'personal', l: 'I saw or experienced it myself' }, { v: 'belief', l: 'I was told, and I believe it is true', cost: 'beliefAff' }] } },
    { id: 'affiants', section: 14, show: a => a.basis === 'belief', title: 'Who has given you an affidavit?', help: 'They may also need to testify at a hearing.', helpQuote: 'affidavit', icon: 'hhNames',
      field: { type: 'records', itemLabel: 'Affidavit', addLabel: 'Add an affidavit', items: [{ id: 'first', label: 'First name' }, { id: 'last', label: 'Last name' }] } },
    { id: 'understand', section: 14, title: 'Before you sign, the petition asks you to confirm this.', icon: 'review', explainTitle: 'From the petition', explain: ['failAppear'],
      field: { type: 'multi', options: [{ v: 'ok', l: 'I have read this' }] } },
    { id: 'signature', section: 14, title: 'Sign and date the petition', help: 'Type your full name. This is your signature.', helpQuote: 'sign', helpLabel: 'What does the form say?', icon: 'pname',
      field: { type: 'group', items: [{ id: 'signName', label: 'Signature (type your full name)', wide: true }, { id: 'signDate', label: 'Date', as: 'date' }] } },

    { id: 'review', section: 15, title: 'Requirements not yet met', help: 'Each item names the requirement and the text that imposes it. You can still submit; the judge reviews the petition as filed.', icon: 'review', field: { type: 'review' } },
    { id: 'documents', section: 16, title: 'Read your documents before you submit', help: 'These are generated from your answers. Each one says who will see it.', icon: 'review', field: { type: 'documents' } },
    { id: 'submitted', section: 16, title: 'Submitted to the court', help: 'This is where the prototype ends. In the portal, the clerk receives the filing and assigns a case number.', icon: 'relief', field: { type: 'submitted' } }
  ];

  function reqs(a) {
    const R = {}; const add = (field, r) => { (R[field] = R[field] || []).push(r); };
    const t = k => (a[k] || '').trim();
    const hasA = (k, v) => (a[k] || []).includes(v);
    const filledRecs = k => (a[k] || []).filter(r => Object.values(r || {}).some(v => String(v || '').trim()));
    if (!t('county')) add('county', { level: 'block', text: 'The petition names the county where it is filed.', quote: 'county' });
    if (!(a.filedBecause || []).length) add('filedBecause', { text: 'No reason for filing in this county is chosen.', quote: 'specific' });
    const reason = a.reason;
    if (!reason) add('reason', { text: 'No kind of order is chosen. Each kind has its own legal definition.', quote: 'detail' });
    if (reason === 'stalking' && !hasA('facts', 'repeat')) add('reason', { text: 'Stalking requires a course of conduct, meaning two or more incidents. None of your answers to the previous question describe repeated conduct.', quote: 'course' });
    if (reason === 'harassment' && !hasA('facts', 'repeat')) add('reason', { text: 'Harassment requires repeated or continuing impermissible contact. None of your answers to the previous question describe repeated contact.', quote: 'harassment' });
    if (reason === 'dv' && !['hurt', 'fear', 'sexual', 'animal'].some(v => hasA('facts', v))) add('reason', { text: 'Domestic or family violence requires one of the listed acts. None of your answers to the previous question match one.', quote: 'dvDef' });
    if (!t('pfirst') || !t('plast')) add('pname', { level: 'block', text: 'Your name is required on the petition.', quote: 'names' });
    if (!t('phomeStreet')) add('phome', { text: 'No home address is given. It goes on the confidential form.', quote: 'confAddr' });
    if (a.notify === 'yes' && !a.notifyMethod) add('notifyMethod', { text: 'You asked to be notified, and no method is chosen.', quote: 'notifyMatch' });
    if (a.notify === 'yes' && a.notifyMethod === 'email' && !t('privEmail')) add('notifyMethod', { text: 'You chose email, and no private email is given.', quote: 'notifyMatch' });
    if (a.notify === 'yes' && a.notifyMethod === 'text' && !t('pcell')) add('notifyMethod', { text: 'You chose text, and no cell number is given.', quote: 'notifyMatch' });
    const hh = filledRecs('hhPeople');
    if (a.others === 'yes' && hh.length === 0) add('hhPeople', { text: 'You said others should be protected, but no one is named. Only named people can be covered.', quote: 'onlyYou' });
    /* The petition names the people to protect inside the relief line "against my family or household members,
       whose names are:" (PO-0100, Paragraph 9), so the names and that choice have to go together. The nine-person
       limit is not checked here: the list stops at nine and the step quotes the rule (hhPeople maxNote). */
    const hhNamed = a.others === 'yes' && hh.some(r => String(r.first || '').trim() || String(r.last || '').trim());
    const hhRelief = (a.relief || []).includes('noviolenceHH');
    if (hhNamed && !hhRelief) add('relief', { text: 'You named people to protect, but didn\'t choose the option that protects them: “The same, for my household members”.', quote: 'onlyYou' });
    if (hhRelief && !hhNamed) add('relief', { text: 'You chose “The same, for my household members”, but didn\'t name anyone to protect.', quote: 'onlyYou' });
    if (!t('rfirst') && !t('rlast')) add('rname', { level: 'block', text: 'The respondent\'s correct name is required to file.', quote: 'notice' });
    if (!t('rdob') && !t('rssn')) add('rssn', { level: 'narrow', text: 'Without their date of birth or Social Security number, the order cannot be entered into the national registry.', quote: 'registry' });
    if (!t('raddrStreet')) add('raddr', { level: 'narrow', text: 'Without their current address they may not be served.', quote: 'service' });
    const rel = (a.rel || []).filter(v => v !== 'none' && v !== 'conviction');
    if (!(a.rel || []).length) add('rel', { text: 'No answer is chosen. If none of these is true, choose “None of these”.', quote: 'specific' });
    /* Shown on the kind-of-order question, which now comes after the relationship question: it is the answer
       there that this depends on, so that is where the person can see it and act on it. */
    else if (reason === 'dv' && rel.length === 0) add('reason', { text: 'Domestic or family violence requires the respondent to be a family or household member. None of the relationships you chose qualify.', quote: 'dvDef' });
    if (hasA('rel', 'conviction') && !(t('convCause') && t('convDate'))) add('conv', { text: 'The cause number and date of conviction are not both given.', quote: 'convInfo' });
    if (a.hasCases === 'yes' && filledRecs('caseRecords').length === 0) add('caseRecords', { text: 'The petition asks for information about every case involving them, you, or a child you share.', quote: 'cases' });
    if (a.school === 'yes' && !(t('schoolName') && t('schoolCorp'))) add('schoolInfo', { text: 'The school and its school corporation are not both given.', quote: 'cases' });
    if (!(a.acts || []).length) add('acts', { text: 'No act is chosen.', quote: 'denyDefs' });
    const inc = a.inc || [];
    const filled = inc.filter(i => (i.what || '').trim());
    inc.forEach((i, idx) => {
      if (!(i.what || '').trim()) {
        if ((i.date || '').trim() || (i.place || '').trim()) add('inc', { idx, text: 'This incident has a date or place, and “What happened” is blank.', quote: 'vague' });
        return;
      }
      const miss = ['date', 'place'].filter(k => !(i[k] || '').trim());
      if (miss.length) add('inc', { idx, text: 'This incident has no ' + miss.join(' or ') + '.', quote: 'vague' });
      if (!(i.present || '').trim()) add('inc', { idx, text: 'No one is listed as present.', quote: 'present' });
    });
    if (filled.length === 0) add('inc', { text: 'No incident is described yet.', quote: 'vague' });
    if (reason === 'stalking' && filled.length === 1) add('inc', { text: 'You chose stalking, which requires two or more incidents. One is described.', quote: 'course' });
    if ((a.relief || []).some(v => v === 'evict' || v === 'possess') && !t('raddrStreet')) add('relief', { level: 'narrow', text: 'You asked for relief involving the home or property, and their current address is blank.', quote: 'otherRelief' });
    if ((a.relief || []).includes('indefinite') && !hasA('rel', 'conviction')) add('relief', { text: 'An indefinite order is tied to a conviction requiring lifetime registration, and none is described under Relationship.', quote: 'indefinite' });
    if ((a.relief || []).includes('reimburse') && !['exMedical', 'exCounsel', 'exShelter', 'exRepair', 'exOther'].some(t)) add('expenses', { text: 'No amounts are given.', quote: 'expenses' });
    if ((a.relief || []).includes('firearmsSurrender') && filledRecs('firearms').length === 0) add('firearms', { text: 'No items are listed.', quote: 'firearmsList' });
    if (filledRecs('agencies').length > 5) add('agencies', { level: 'narrow', text: 'Only the first five places appear on the confidential form. Observed in the portal, 26 October 2026; not stated in the court documents.', quote: null });
    if (!t('pubAddrStreet')) add('pubAddr', { level: 'block', text: 'A public mailing address is required if you have no attorney.', quote: 'pubAddrFill' });
    if (!a.basis) add('basis', { text: 'Not answered. The petition asks whether you know this yourself or were told it.', quote: 'beliefAff' });
    if (a.basis === 'belief' && filledRecs('affiants').length === 0) add('affiants', { level: 'block', text: 'A petition made only on information and belief must attach affidavits.', quote: 'beliefAff' });
    if (!hasA('understand', 'ok')) add('understand', { text: 'The petition asks you to confirm this before you sign, and it is not ticked.', quote: 'failAppear' });
    if (!(t('signName') && t('signDate'))) add('signature', { level: 'block', text: 'The petition is not yet signed and dated.', quote: 'sign' });
    return R;
  }

  const REFUSAL = 'I can\'t choose for you, tell you what to write, or say how the judge will decide. That choice is yours, and the clerk can\'t make it for you either. I can show you what each option means and what follows from it.';
  const NO_ANSWER = 'The court documents I can quote don\'t answer that question. These people can:';
  /* Free help with a person's own situation. Shown under every refusal on the petitioner's pages and
     wherever the guide has no answer or no definition (app.js, helpHtml). One list, in this order, so
     those places cannot drift apart. Checked on 2 December 2026:
     - in.gov/courts/selfservice/protection-orders/ ("Getting a Protection Order"): ICADV's "24-hour statewide
       hotline at 1.800.332.7385"; the advocate "prepares and files the petition electronically". The address
       in.gov/judiciary/selfservice/protection-orders/ redirects there.
     - Indiana Legal Services, verified 3 December 2026 on ILS's How To Apply page (indianalegalservices.org/ILRC):
       "Starting September 23, 2024, ALL applicants, including for immigration cases, should call 1-844-243-8570",
       "Monday through Thursday 10am to 2pm EST". ILS's August 2026 flyer gives the same number. The
       317-631-9410 on ILS's home page is an office line, not intake. The application link is ILS's own
       (indianalegalservices.org/applyonline/); the eligibility page is "Eligibility & Case Acceptance Guidelines".
     - in.gov/courts/selfservice/legal-help/ ("Getting Legal Help"): lists free and low-cost legal help.
     - indiana.freelegalanswers.org answered. The description is the team's.
     - in.gov/courts/publications/legal-info-guide: "Indiana Judicial Branch: Legal information guide". */
  const HELP = {
    title: 'Free help with your own situation',
    contacts: [
      { name: 'Indiana Coalition Against Domestic Violence (ICADV) 24-hour statewide hotline', phone: '1-800-332-7385', tel: '18003327385',
        text: 'An advocate can prepare and file the petition electronically.',
        src: { l: 'Indiana courts, Getting a Protection Order', url: 'https://www.in.gov/courts/selfservice/protection-orders/' } },
      { name: 'Indiana Legal Services', phone: '1-844-243-8570', tel: '18442438570', hours: 'Monday to Thursday, 10 a.m. to 2 p.m. Eastern',
        text: 'Free legal help for eligible people with low incomes.',
        links: [
          { l: 'Apply online', url: 'https://www.indianalegalservices.org/applyonline/' },
          { l: 'Who is eligible', url: 'https://www.indianalegalservices.org/eligibility-guidelines' }
        ] },
      { name: 'Indiana courts: Getting Legal Help', text: 'The courts’ list of free and low-cost legal help.',
        links: [{ l: 'in.gov/courts/selfservice/legal-help', url: 'https://www.in.gov/courts/selfservice/legal-help/' }] },
      { name: 'Indiana Free Legal Answers', text: 'Free written answers from a volunteer lawyer. Not for emergencies; replies can take a few days.',
        links: [{ l: 'indiana.freelegalanswers.org', url: 'https://indiana.freelegalanswers.org/' }] }
    ],
    guide: { lead: 'Why this guide stops where it does:', l: 'Legal Information vs. Legal Advice, Indiana courts', url: 'https://www.in.gov/courts/publications/legal-info-guide' }
  };

  /* "What the judge looks for", beside the What happened box. The court's own two sentences, then a list of
     topics, each with its source. Topics only: nothing here suggests wording for the person's account. */
  const LOOKFOR = {
    quotes: ['specific', 'vague'],
    items: [
      { l: 'The date of each incident', q: 'describe', as: 'PO-0100, item 8' },
      { l: 'The place', q: 'describe', as: 'PO-0100, item 8' },
      { l: 'What happened', q: 'describe', as: 'PO-0100, item 8' },
      { l: 'Who was there, including yourself if you were present', q: 'present', as: 'PO-0100, item 8' },
      /* Verified 3 December 2026: Step 2 of this page says to write about the incidents of violence,
         including the use or threatened use of any weapons. */
      { l: 'Any weapons used or threatened', src: 'WomensLaw.org, Indiana orders for protection, Step 2',
        url: 'https://www.womenslaw.org/laws/in/restraining-orders/orders-protection-due-domestic-violence-harassment-stalking-or-sex-6' }
    ]
  };

  /* The four kinds of order side by side, on the "Which kind of protection order" question. Each cell is
     quotations from QUOTES, which the build matches word for word, under a short answer that only repeats
     what those words say. Where the instructions say nothing, the cell says so and quotes nothing. */
  const COMPARE = {
    rows: [
      { k: 'def', l: 'What the court’s definition says' },
      { k: 'family', l: 'Must the respondent be a family or household member?' },
      { k: 'count', l: 'How many incidents?' },
      { k: 'hearing', l: 'Is a hearing needed before any order?' },
      { k: 'crimes', l: 'Which crimes count' }
    ],
    types: [
      { v: 'dv', def: { q: ['dvDef', 'dvActs', 'dvFear', 'dvSexual', 'dvAnimal'] }, family: { a: 'Yes', q: ['dvOneOrMore'] },
        count: { a: 'One or more acts', q: ['dvOneOrMore'] }, hearing: { a: 'Not always', q: ['exParteNoHearing'] } },
      { v: 'stalking', def: { q: ['stalking'] }, family: { a: 'No', q: ['notHousehold'] },
        count: { a: 'Two or more incidents', q: ['course'] }, hearing: { a: 'Not always', q: ['exParteNoHearing'] } },
      { v: 'sex', def: { q: ['defSexOffense'] }, family: { a: 'No', q: ['notHousehold'] },
        count: { a: 'The instructions give no number.' }, hearing: { a: 'Not always', q: ['exParteNoHearing'] }, crimes: { q: SEX_OFFENSES } },
      { v: 'harassment', def: { q: ['harassment', 'impermissible', 'socialMedia'] }, family: { a: 'No', q: ['notHousehold'] },
        count: { a: 'The instructions give no number. The definition says:', q: ['harassRepeat'] }, hearing: { a: 'Yes, within 30 days', q: ['harassAlone'] } }
    ]
  };
  const REFUSE_RE = /(should i|which (one|should)|what should|pick for me|choose for me|is (this|it|one|my)[a-z ]* (enough|good)|will i (win|get)|will the judge|if you were me|most people|finish (this|my)|write (this|it) for me|what do i write|what to write|chances)/i;

  return { DOCS, QUOTES, SECTIONS, PHASES, SUPPORT, PANELS, STEPS, reqs, REFUSAL, NO_ANSWER, HELP, LOOKFOR, COMPARE, SEX_OFFENSES, REFUSE_RE };
})();
