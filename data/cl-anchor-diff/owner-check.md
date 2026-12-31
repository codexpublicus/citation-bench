# Owner's check of the CourtListener comparison

30 of the 301 judgments behind
[`docs/courtlistener-anchor-diff.md`](../../docs/courtlistener-anchor-diff.md), for a person
to judge again. Drawn by `tools/cl_check_sheet.py draw --seed 20261229`: 20 CourtListener-only
anchors covering every stratum, and 10 citare-only finds covering every judged form. The
agent's own answers are in `judgments.jsonl` and left out here.

Write one of these after each `verdict:`, and anything worth saying after `note:`.

- `correct`: a real citation, and the marked text is all of it that matters (volume, reporter
  and page for a full citation; the name for a reference). For an anchor with a link, the
  linked case is the one the text means.
- `misparsed`: a real citation, but the marked text or the link gets it wrong or drops a piece.
- `not_citation`: not a citation to a legal authority. An id. or supra that points at a
  transcript, a brief, a complaint, an agreement or another record document is one of these.

The find is marked `[[like this]]` in its surrounding text. Judge it as written; the volume and
page don't need looking up. `uv run python tools/cl_check_sheet.py score` compares the result
with the agent's.

## CourtListener-only anchors

### L001

CourtListener's anchor, not linked to a case. citare found nothing here.
CourtListener opinion 5448598.

> y, and the execution of the note, were coincident; and, therefore, so far as the question of pleading is concerned, respondents’ contention that the action must be upon the “original indebtedness” is without merit (Knowles v. Sandercock, 1 [[07 Cal. 629]]); and as to the evidence it was shown that on April 20, 1881—the day upon which the note was executed—the board of directors of said corporation by resolution

verdict:
note:

### L002

CourtListener's anchor, not linked to a case. citare found nothing here.
CourtListener opinion 6328098.

> omplaint was due 1) defendants’ attorney, Robert C. Meyer, emailed a proposal for settlement to counsel for FirstBank. The subject line of defendants’ email read: “Proposal on []Bank Puerto Rico v. CMA and Cardonas Case No: 2020-026030-CA- [[01 Div. 30]] .” Attached to the email was a three-page, written proposal for settlement, which contained the reference “FirstBank Puerto Rico v. CMA and Cardonas, Case No:

verdict:
note:

### L003

CourtListener's anchor, not linked to a case. citare found nothing here.
CourtListener opinion 2131580.

> red for Pooh Bah and against the City on Counts I-V of the complaint; and (b) in case No. 93 CH 4559, judgment is entered for Pooh Bah and against the City on Counts VI and VII, and the order of the Chicago License Appeal Commission in No. [[93 LA 11]], affirming the order of revocation entered by the Mayor's License Commission in No. 93 LR 32, is reversed; charges 1-22 in No. 93 LR 32 are dismissed; and the

verdict:
note:

### L004

CourtListener's anchor, not linked to a case. citare found nothing here.
CourtListener opinion 4268604.

> r term of indirect discharge permits would be mere surplusage. DeBartolo v. Underwriters at Lloyd’s of London, 2007 7 Pursuant to 10 V.S.A. § 8504(m), decisions of the Water Resources Board are given the same weight as those of this Court. [[7 VT 31]] , ¶16 (citing Vt. State Colls. Staff Fed’n v. Vt. State Colls., 157 Vt. 645, 646 (1991) (statutory constructions that render provisions surplusage should be av

verdict:
note:

### L011

CourtListener's anchor, linked to `/opinion/2162923/castaldo-v-pittsburgh-des-moines-steel-co-inc/`. citare found nothing here.
CourtListener opinion 4394357.

> udent and efficient to stay this action.”); Castaldo v. Pittsburgh-Des Moines Steel Co., Inc., 301 A.2d 87, 87 (Del. 1973) (noting a substantial issue of material importance is one that “relate[s] to the merits of the case”). 12 Tr. 47. 13 [[Id.]] 5 5. Contrary to the State’s characterization, the Order did not decide a novel issue of law raised for the first time in Delaware or determine the constitutio

verdict:
note:

### L023

CourtListener's anchor, linked to `/opinion/2188857/in-re-bp-america-production-co/`. citare found nothing here.
CourtListener opinion 2933549.

> e In re BP Am. Prod. Co., 97 S.W.3d 366, 372 (Tex. App. C Houston [14th Dist.] 2003, orig. proceeding). Moreover, generalized complaints about delay and expense, absent explanation and evidentiary support, will not establish prejudice. See [[id.]]; Williams Indus., Inc., 110 S.W.3d at 139. Furthermore, the cases on which Elston relies are distinguishable. See Cent. Nat = l Ins. Co. of Omaha v. Lerner , 8

verdict:
note:

### L025

CourtListener's anchor, linked to `/opinion/118326/illinois-v-wardlow/`. citare found nothing here.
CourtListener opinion 1382171.

> Terry v. Ohio, 392 U. S. 1, 27 (88 SC 1868, 20 LE2d 889) (1968). 7 236 Ga. App. 307 ( 511 SE2d 635) (1999). 8 (Citation and punctuation omitted.) Id. at 309. 9 Supra. 10 Id. at 230-231 11 528 U. S. 119 (120 SC 673, 145 LE2d 570) (2000). 12 [[Id.,]] 120 SC at 676. 13 Id. 14 (Citations omitted.) Id. 15 205 Ga. App. 813, 814 (1) ( 423 SE2d 723) (1992). 16 Id. 17 211 Ga. App. 512 ( 439 SE2d 738) (1993). 18 Id

verdict:
note:

### L026

CourtListener's anchor, linked to `/opinion/8968833/pulido-v-bennett/`. citare found nothing here.
CourtListener opinion 2427296.

> upp. 1430, 1435 (E.D.Ark.1994) (quoting Pulido v. Bennett, 848 F.2d 880, 887 (8th Cir.1988)). The Declaratory Judgment Act "requires that the case be one of `actual controversy,' with an emphasis on the immediacy of the threatened injury." [[Id.]]"The Supreme Court has held that `the question in each case is whether the facts alleged, under all the circumstances, show that there is a substantial controve

verdict:
note:

### L033

CourtListener's anchor, linked to `/opinion/2383907/oropeza-v-maurer/`. citare found nothing here.
CourtListener opinion 4508053.

> even if that was well- pleaded, it does not toll the statute of limitations because it does not allege that RLF fraudulently concealed the existence of a claim. 49 Super. Ct. Civ. R. 9(b). 50 App. to Opening Br. at A033. 51 Id. at A034. 52 [[Id.]] 17 allowed a stockholder it intended to exclude to demand appraisal. Instead of entering into a tolling agreement to preserve its malpractice claim, ISN, with

verdict:
note:

### L035

CourtListener's anchor, linked to `/opinion/7034908/granato-v-bane/`. citare found nothing here.
CourtListener opinion 2311519.

> issatisfied with the service being given by one provider may go to another. (Def.’s Mem. in Opp., at 9.) Recently, the Second Circuit reviewed the question of what constitutes “action” in Granato v. Bane, 74 F.3d 406, 412 (2d Cir.1996). In [[Granato]], a Medicaid recipient’s home care services were terminated, without notice to her, upon her admission to the hospital. The plaintiff brought suit against the s

verdict:
note:

### L038

CourtListener's anchor, linked to `/opinion/110245/carlson-v-green/`. citare found nothing here.
CourtListener opinion 4106467.

> plaintiffs to pursue a Bivens claim against federal prison officials for failure to provide adequate medical treatment in violation of the Eighth Amendment’s cruel and unusual punishment clause. See id. at 17-18, 100 S.Ct. 1468. Davis and [[Carlson]] represent the high-water mark in the Court’s Bivens jurisprudence. Since those cases, the Court has steadfastly retreated from a broad application of the doctr

verdict:
note:

### L050

CourtListener's anchor, linked to `/opinion/7031826/gallagher-v-neil-young-freedom-concert/`. citare found nothing here.
CourtListener opinion 7236522.

> f contract services.’ ” Wittner v. Banner Health, 720 F.3d 770, 778 (10th Cir.2013) (quoting Brentwood Acad. v. Tenn. Secondary Sch. Athletic Ass’n., 531 U.S. 288, 296, 121 S.Ct. 924, 148 L.Ed.2d 807 (2001)). As the Tenth Circuit stated in [[Gallagher]], there is no “bright-line rule” for determining when a symbiotic relationship exists between a private entity and the state, 49 F.3d at 1452, and indeed the Te

verdict:
note:

### L051

CourtListener's anchor, linked to `/opinion/7970853/state-v-orear/`. citare found nothing here.
CourtListener opinion 4432714.

> g that reckless conduct and knowing conduct are mutually exclusive, so that it is legally impossible for the State to prove a presumptively knowing act was done recklessly. But Chavez fails to acknowledge that the alleged crime at issue in [[O'Rear]] took place before the 2011 recodification of the Kansas criminal code, which included a new culpable mental state paradigm that undermines Chavez' legal imposs

verdict:
note:

### L058

CourtListener's anchor, linked to `/opinion/110890/florida-v-royer/#497`. citare found nothing here.
CourtListener opinion 2707119.

> {¶ 20} Since the Fourth Amendment protections are not implicated in consensual encounters, a person's voluntary responses given during a consensual encounter may be used against the person in a criminal prosecution. Bostick at 434 , citing [[Royer at 497]] ; State v. Taylor, 106 Ohio App.3d 741, 749 (2d Dist.1995), citing Mendenhall at 559-60 . During a consensual encounter, officers may ask general questions of

verdict:
note:

### L062

CourtListener's anchor, linked to `/opinion/6874849/domo-v-mccarthy/#314`. citare found nothing here.
CourtListener opinion 2705502.

> discern the intent of the settlor. See Saunders v. Mortensen, 101 Ohio St.3d 86 , 2004-Ohio-24 , ¶ 16. {¶11} When the language of the trust agreement is not ambiguous, “intent can be ascertained from the express terms of the trust itself.” [[Domo at 314]] . “Any words used in the trust are presumed to be used according to their common, ordinary meaning.” In re Trust of Brooke, 82 Ohio St.3d 553, 557 (1998). Prio

verdict:
note:

### L075

CourtListener's anchor, linked to `/opinion/112631/florida-v-bostick/#437`. citare found nothing here.
CourtListener opinion 2707119.

> t is whether, taking into account all of the circumstances surrounding the encounter, the police conduct would 'have communicated to a reasonable person that he was not at liberty to ignore the police presence and go about his business.' " [[Bostick at 437]] , quoting Chesternut at 569 . "[T]he 'reasonable person' test presupposes an innocent person." (Emphasis sic.) Bostick at 438 , citing Royer at 519, fn. 4 (Bla

verdict:
note:

### L082

CourtListener's anchor, linked to `/opinion/1205219/people-v-karaman/`. citare found nothing here.
CourtListener opinion 2280280.

> is paid"]; § 4019 ["under a judgment of imprisonment, or a fine and imprisonment until the fine is paid in a criminal action"].) Further, California Supreme Court decisional authority recognizes that a fine is an element of the judgment. ( [[People v. Karaman, supra,]] 4 Cal.4th at p. 344 fn. 9, 14 Cal.Rptr.2d 801, 842 P.2d 100, ["A judgment in a criminal case may consist of a fine, a term of imprisonment, or both (§ 1445), a

verdict:
note:

### L085

CourtListener's anchor, not linked to a case. citare found nothing here.
CourtListener opinion 4516644.

> “[A] fundamental principle of statutory construction is that the language of a statute should not be given a literal meaning if doing so would result in absurd consequences.” ’ ” (People v. Cook (2015) 60 Cal.4th 922, 929-930 .) Munoz and [[Lopez 9]] . hold the absence of “attempt” in section 188, subdivision (a)(3), means the Legislature intentionally excluded attempted murder from its malice imputing pros

verdict:
note:

### L094

CourtListener's anchor, linked to `/opinion/2691658/lambert-v-clancy/#9`. citare found nothing here.
CourtListener opinion 3173150.

> at ¶ 9 . If any of the R.C. 2744.02(B) exceptions apply, then the third tier of the analysis requires an assessment of whether any defenses in R.C. 2744.03 apply to reinstate immunity. Gibbs at ¶ 8, citing Smith, 2011- Ohio-4674, at ¶ 15; [[Lambert at ¶ 9]] . {¶ 18} It is within this statutory framework that we must review the trial court's ruling on immunity. No. 15AP-493 7 1. City of Hilliard a. Flashing lights

verdict:
note:

### L097

CourtListener's anchor, not linked to a case. citare found nothing here.
CourtListener opinion 2705502.

> C.A. No. 26528 Appellants/Cross-Appellees v. APPEAL FROM JUDGMENT ENTERED IN THE RICHARD G. LUBINSKI, et al. COURT OF COMMON PLEAS COUNTY OF SUMMIT, OHIO Appellees/Cross-Appellants CASE No. CV 2011 01 0101 DECISION AND JOURNAL ENTRY Dated: [[May 29]] , 2013 WHITMORE, Judge. {¶1} Appellants/Cross-Appellees, Joseph May, and numerous residents of Silver Lake Estates (collectively, “the Owners”), appeal from th

verdict:
note:

## citare-only finds

### C024

citare's find, read as `full_case` 836 A.2d 605. CourtListener has no anchor here.
CourtListener opinion 1988604.

> Md. 404, 416-18, 800 A.2d 747, 755 (2002). On occasion, in considering the appropriate sanction to be imposed, we have referred to the ABA Standards for Imposing Lawyer Sanctions. Attorney Grievance Comm’n v. Braskey, 378 Md. 425, 453-54, [[836 A.2d 605]], 622 (2003); Attorney Grievance Comm’n v. West, 378 Md. 395, 411, 836 A.2d 588, 597 (2003); Attorney Grievance Comm’n v. Santos, 370 Md. 77, 88, 803 A.2d 505,

verdict:
note:

### C049

citare's find, read as `full_case` 39 L. Ed. 2d 347. CourtListener has no anchor here.
CourtListener opinion 1954038.

> accused is completely denied counsel at any critical stage of the proceedings. Second is the failure of counsel to subject the prosecution’s case to meaningful adversarial testing. Id. (citing Davis v. Alaska, 415 U.S. 308, 94 S. Ct. 1105, [[39 L. Ed. 2d 347]] (1974) (petitioner denied right of effective cross-examination)). Third, surrounding circumstances may justify a presumption of ineffectiveness without inquiry

verdict:
note:

### C055

citare's find, read as `full_case` 70 A.L.R. 740. CourtListener has no anchor here.
CourtListener opinion 3498409.

> in consequence of which there never was a completely integrated written contract between the parties. This is substantiated by intrinsic evidence contained within the writings. As stated in Cohn v. Dunn, 111 Conn. 342, 346 ( 149 Atl. 851, [[70 A. L. R. 740]]): “The fundamental question is one of the intent of the parties. Did they intend to make the writing the repository of their final understanding upon the parti

verdict:
note:

### C087

citare's find, read as `full_case` 34 N.J.L. 116. CourtListener has no anchor here.
CourtListener opinion 3561677.

> ulation is to do a series of acts at successive periods, or distinct and separable acts to be performed simultaneously, the executory contract becomes extinct only as to such of its parts as are covered by the conveyance. Long v. Hartwell, [[34 N. J. Law 116]]. Covenants collateral to the deed are exceptions to this rule. And in Bull v. Willard, 9 Barb. 641, it is said, “that the covenant, in order to be deemed colla

verdict:
note:

### C103

citare's find, read as `full_case` 42 S. Ct. 483. CourtListener has no anchor here.
CourtListener opinion 4606339.

> ost may be increased by the payment of assessments or decreased by liquidating dividends, stock dividends, or the exercise of rights to subscribe to stock, which rights the Supreme Court, in Miles v. Safe Deposit & Trust Co., 259 U.S. 247; [[42 Sup.Ct. 483]]; 3 Am. Fed. Tax Rep. 3168, held to be essentially analagous to a stock dividend. There was no dispute between the Commissioner and the petitioner as to the ori

verdict:
note:

### C197

citare's find, read as `full_journal` 74 Calif. L. Rev. 1. CourtListener has no anchor here.
CourtListener opinion 2438996.

> 17, 22-23 (E.D.N.Y.2003) (citing Waldron v. British Petroleum Co., 149 F.Supp. 830, 834-35 (S.D.N.Y.1957)); Lea Brilmayer and Kathleen Paisley, Personal Jurisdiction and Substantive Legal Relations: Corporations, Conspiracies, and Agency, [[74 Calif. L.Rev. 1]], 6 (1986) (stating that courts are giving approving attention to the argument that substantive legal relationships with a party may be automatically sufficient

verdict:
note:

### C157

citare's find, read as `full_law` La. Stat. Ann.. CourtListener has no anchor here.
CourtListener opinion 3458059.

> Dear Mr. McGinity: Your opinion request of recent date asks for our office's interpretation of Act 1275 (1995), which amends and reenacts LSA-R.S. 4:81.1. [[LSA-R.S. 4:81.1]] mandates: A. For the purposes of this Chapter, "tough-man contest" shall mean any boxing match, wrestling event, or competition, or combination thereof, betwee

verdict:
note:

### C174

citare's find, read as `id`. CourtListener has no anchor here.
CourtListener opinion 2339623.

> oreover, the explicit terms of the Worksharing Agreement provide that the “EEOC’s receipt of charges on the [VCHR’s] behalf will automatically initiate the proceedings of both [the] EEOC and the [VCHR] for the purposes of [§ 2000e-5(c) ].” [[Id.]] at II-B (emphasis added). For charges originally received by the EEOC and/or to be initially processed by the EEOC, “the [VCHR] waives its right of exclusive j

verdict:
note:

### C113

citare's find, read as `short_case` 78 Ohio St. 187. CourtListener has no anchor here.
CourtListener opinion 2691971.

> able assignments must be enforced in equity and 16 January Term, 2009 cannot be enforced in actions at law—has no bearing on this case, particularly because of the now defunct distinction between actions at law and at equity. See Thatcher, [[78 Ohio St. at 187]], 85 N.E. 55 ; Civ.R. 2 (“There shall be only one form of action, and it shall be known as a civil action”). {¶ 55} The Thatcher court noted in dicta that under

verdict:
note:

### C190

citare's find, read as `supra`. CourtListener has no anchor here.
CourtListener opinion 5724722.

> nt or broker has no continuing duty to advise, guide, or direct a client to obtain additional coverage (see Murphy v Kuhn, supra at 270-271; Loevner v Sullivan & Strauss Agency, Inc., 35 AD3d 392, 393 [2006]; Reilly v Progressive Ins. Co., [[supra at 366]]). Here, the appellant demonstrated its prima facie entitlement to summary judgment by presenting evidence that it procured the specific insurance coverage the

verdict:
note:
