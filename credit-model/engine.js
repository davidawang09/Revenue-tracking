/* Hyperscaler credit scenario engine.
 * All $ figures in USD billions, calendarized (ORCL FY-May, AVGO FY-Oct, MSFT FY-Jun blended to calendar years).
 * Starting balance sheet = latest reported (Jun–Sep 2026) rolled forward to an estimated YE-2026.
 * Projection years: 2027E–2029E. Every input tagged F (fact, sourced) or E (analyst estimate).
 */
(function (root) {
  'use strict';

  var YEARS = [2027, 2028, 2029];
  var RATINGS = ['AAA', 'AA+', 'AA', 'AA-', 'A+', 'A', 'A-', 'BBB+', 'BBB', 'BBB-', 'BB+', 'BB', 'BB-', 'B+', 'B', 'B-', 'CCC'];
  var HY_START = 10; // index of BB+
  // 5y spread by rating when US IG OAS = 85bp (E: calibrated to typical 2024–26 rating-bucket OAS)
  var CURVE = { 'AAA': 30, 'AA+': 38, 'AA': 45, 'AA-': 52, 'A+': 62, 'A': 72, 'A-': 82, 'BBB+': 100, 'BBB': 120, 'BBB-': 145, 'BB+': 210, 'BB': 260, 'BB-': 320, 'B+': 400, 'B': 480, 'B-': 600, 'CCC': 900 };
  var IG_REF = 85;
  var IG_NOW = 95;      // E: US IG OAS ~late Oct-26 (86bp on Oct 1 per ICE BofA; global IG 129bp on Oct 23)
  var SUPPLY_BASE = 250; // $B/yr of AI corporate issuance the market has already absorbed (2026E)

  // Beta of each rating bucket to the IG index (E: 2008/2020 episodes — AAA–AA move less than the index, BBB/BB roughly 1:1)
  var BETA = { 'AAA': 0.75, 'AA+': 0.8, 'AA': 0.8, 'AA-': 0.85, 'A+': 0.85, 'A': 0.9, 'A-': 0.9, 'BBB+': 0.95, 'BBB': 1.0, 'BBB-': 1.0 };
  function curve(r, ig) {
    var ratio = ig / IG_REF;
    return CURVE[r] * Math.pow(ratio, BETA[r] || 1.0);
  }

  // ---------------------------------------------------------------------------
  // Issuer data. "F" = sourced fact, "E" = estimate. See SOURCES in the page.
  // ---------------------------------------------------------------------------
  var ISSUERS = [
    {
      id: 'ORCL', name: 'Oracle', slot: 1, focus: true,
      mcap: 396, eqBeta: 1.6,                       // F: $130.66 x ~3.03bn sh (Oct 19)
      debt0: 135, coupon0: 0.046,                   // E: $118bn LT debt (FactSet) + Q2–Q4 CY26 issuance
      leases0: 39,                                  // F: $39bn capital & lease obligations (FactSet via CNBC)
      offbs0: 0, offbsW: 0.5,
      cash0: 25, minCash: 10, tcr: 0.27,            // E
      ebitda26: 45, ebitda: [52, 72, 95], conv: 0.72,
      rev: [108, 150, 190], aiShare: 0.65, oaiRev: [15, 37, 55], oaiCapex: 0.45,
      capex: [94, 75, 65], leaseShare: 0, offShare0: 0.10, custShare: 0.12, maxDemandCut: 0.35,
      leaseCommence: [40, 45, 40],                  // E: uncommenced DC leases (~$250bn) commencing
      div: [5.8, 6.2, 6.6], bb: [0, 0, 0], eqBase: [10, 5, 0],
      mats: [10, 9, 9],
      rating0: 'BBB-', ratingTxt: 'S&P BBB- (cut Jul-26, stable) · Moody’s Baa2 (neg)',
      trig: 4.5, step: 0.75, upTrig: 2.75, fcfTest: { year: 2028, tol: -5 }, qual: { param: 'honor', below: 0.75, why: 'OpenAI concentration (~half of $664bn RPO) named by S&P' },
      trigTxt: 'S&P: adj. leverage >4.5x sustained, or no credible path to positive FOCF by FY29',
      spread0: 300, normal: 110, spreadTxt: '5y CDS 295–315bp (Oct 19, record)',
      aiBeta: 1.0, supBeta: 1.2,
      react: { soft: 75, hard: 250, crisis: 400, bb: [0.5, 1], divCrisis: 0.5, off: [0.08, 0.15], eq: [0.03, 0.06], eqDef: 0.08, cut: [0.15, 0.35], defense: true, cap: 50, aiCapexSens: 1.2 }
    },
    {
      id: 'AVGO', name: 'Broadcom', slot: 2, focus: true, supplier: true,
      mcap: 1650, eqBeta: 1.5,                      // F (approx): $1.5–1.73T Oct-26 rankings
      debt0: 60, coupon0: 0.042,                    // F: $61.1bn principal (Aug 2, 2026)
      leases0: 2, offbs0: 0, offbsW: 0,
      cash0: 15, minCash: 8, tcr: 0,                // E
      ebitda26: 68,
      aiRevBase: [105, 165, 205],                   // E: haircut to mgmt outline ($115bn FY27, $230bn FY28)
      aiRevMgmt: [115, 230, 260],
      nonAiRev: [47, 48, 49], aiMargin: 0.55, nonAiMargin: 0.74, conv: 0.80,
      capexPct: 0.012,
      fcf26: 50, divPayout: 0.5, bbPayout: 0.25, eqBase: [0, 0, 0],   // F: policy ~50% of prior-year FCF as dividends
      mats: [6, 7, 5],
      rvg0: 30,                                     // F: Broadcom residual value support on $30bn A1/A2 notes (Anthropic SPV)
      rating0: 'A-', ratingTxt: 'Moody’s A3 · S&P A- (pos) · Fitch BBB+',
      trig: 2.0, step: 0.6, upTrig: 1.0,
      trigTxt: 'E: gross adj. leverage >2.0x incl. guarantee exposure (Moody’s A3 upgrade premised on <1.5x)',
      spread0: 135, normal: 75, spreadTxt: '5y CDS record 122bp (Aug); ~135bp est. now',
      aiBeta: 0.7, supBeta: 1.0,
      react: { soft: 90, hard: 175, crisis: 275, bb: [0.5, 1], off: [0, 0], eq: [0, 0], eqDef: 0.03, cut: [0, 0], defense: true, cap: 40 }
    },
    {
      id: 'SPCX', name: 'SpaceX', slot: 3, focus: true,
      mcap: 1970, eqBeta: 1.5,                      // F: ~US$1.97T (Oct-26)
      debt0: 39, coupon0: 0.056,                    // F: $38.8bn debt + finance leases (Q3-26)
      leases0: 0, offbs0: 20, offbsW: 1.0,          // F: Valor GPU leases >$20bn (operating)
      cash0: 62, minCash: 20, tcr: 0.5,             // E: $89.9bn (Q3) less Q4 FCF ~-$28bn
      ebitda26: 30, ebitda: [60, 82, 100], conv: 0.78,
      rev: [125, 165, 200], aiShare: 0.6, oaiRev: [0, 0, 0], oaiCapex: 0,
      capex: [110, 115, 110], leaseShare: 0, offShare0: 0.15, custShare: 0,
      leaseCommence: [0, 0, 0],
      div: [0, 0, 0], bb: [0, 0, 0], eqBase: [0, 0, 0],
      mats: [2, 3, 5],
      rating0: 'BBB', ratingTxt: 'Moody’s Baa1 · S&P BBB · Fitch BBB+ (Jun-26, stable)',
      trig: 2.5, step: 0.75, upTrig: 1.25, qual: { param: 'aiMon', below: 0.8, why: 'AI segment revenue quality (spot GPU rentals, single large lessee)' },
      trigTxt: 'E: adj. leverage >2.5x with sustained negative FCF',
      spread0: 203, normal: 140, spreadTxt: '5y CDS ~203bp (mid-Oct, record); 2036s issued T+140',
      aiBeta: 0.9, supBeta: 1.2,
      react: { soft: 75, hard: 175, crisis: 300, bb: [0, 0], off: [0.10, 0.15], eq: [0.015, 0.03], eqDef: 0.04, cut: [0.15, 0.35], defense: true, cap: 40, aiCapexSens: 1.2 }
    },
    {
      id: 'META', name: 'Meta', slot: 4,
      mcap: 1750, eqBeta: 1.2,
      debt0: 84, coupon0: 0.048,                    // F: $83.66bn LT debt (Jun 30)
      leases0: 25, offbs0: 40, offbsW: 0.5,         // F: Hyperion $27.3bn + El Paso $12.5bn SPV bonds
      cash0: 72, minCash: 30, tcr: 0.5,             // F $90.3bn (Jun 30) less H2 burn (E)
      ebitda26: 140, ebitda: [162, 188, 214], conv: 0.88,
      rev: [285, 330, 375], aiShare: 0.10, oaiRev: [0, 0, 0], oaiCapex: 0,
      capex: [200, 220, 230], leaseShare: 0, offShare0: 0.15, custShare: 0,
      leaseCommence: [10, 10, 10],
      div: [5.5, 5.8, 6.1], bb: [10, 15, 20], eqBase: [0, 0, 0],
      mats: [1, 3, 3],
      rating0: 'AA-', ratingTxt: 'S&P AA- · Moody’s Aa3',
      trig: 1.5, step: 0.5, upTrig: null,
      trigTxt: 'E: adj. leverage >1.5x incl. SPV guarantees',
      spread0: 110, normal: 60, spreadTxt: '5y CDS 95bp (Aug, record); ~110bp est. now',
      aiBeta: 0.5, supBeta: 1.0,
      react: { soft: 50, hard: 120, crisis: 200, bb: [0.5, 1], off: [0.10, 0.20], eq: [0, 0.01], eqDef: 0.01, cut: [0.12, 0.30], defense: true, cap: 70, aiCapexSens: 1.0 }
    },
    {
      id: 'AMZN', name: 'Amazon', slot: 5,
      mcap: 2750, eqBeta: 1.1,
      debt0: 152, coupon0: 0.044,                   // F: $128.9bn (Jun 30) + $25bn July deal
      leases0: 85, offbs0: 0, offbsW: 0.5,          // E: lease liabilities
      cash0: 120, minCash: 50, tcr: 0.6,
      ebitda26: 190, ebitda: [230, 270, 310], conv: 0.88,
      rev: [860, 950, 1045], aiShare: 0.08, oaiRev: [5, 6, 7], oaiCapex: 0,
      capex: [275, 305, 325], leaseShare: 0.10, offShare0: 0.05, custShare: 0,
      leaseCommence: [10, 10, 10],
      div: [0, 0, 0], bb: [0, 0, 0], eqBase: [0, 0, 0],
      mats: [8, 7, 9],
      rating0: 'AA', ratingTxt: 'S&P AA · Moody’s A1',
      trig: 1.5, step: 0.5, upTrig: null,
      trigTxt: 'E: adj. leverage >1.5x sustained',
      spread0: 75, normal: 50, spreadTxt: 'E: ~75bp 5y equiv. (30y +20bp on Jul deal)',
      aiBeta: 0.35, supBeta: 1.0,
      react: { soft: 40, hard: 100, crisis: 175, bb: [0, 0], off: [0.05, 0.10], eq: [0, 0], eqDef: 0.01, cut: [0.08, 0.20], defense: true, cap: 90, aiCapexSens: 0.7 }
    },
    {
      id: 'GOOGL', name: 'Alphabet', slot: 6,
      mcap: 4200, eqBeta: 1.0,
      debt0: 105, coupon0: 0.040,                   // F: $98.2bn LT debt (Jun 30) + E H2
      leases0: 15, offbs0: 0, offbsW: 0.5,
      cash0: 145, minCash: 50, tcr: 0.7,            // F: $242.5bn incl. $87.1bn equity securities (excluded)
      ebitda26: 235, ebitda: [265, 305, 345], conv: 0.83,
      rev: [470, 535, 600], aiShare: 0.20, oaiRev: [2, 3, 3], oaiCapex: 0,
      capex: [265, 300, 320], leaseShare: 0, offShare0: 0.05, custShare: 0,
      leaseCommence: [5, 5, 5],
      div: [10.5, 11.5, 12.5], bb: [15, 15, 20], eqBase: [30, 0, 0],     // F: $40bn ATM from Q3-26
      mats: [3, 6, 4],
      rating0: 'AA+', ratingTxt: 'S&P AA+ · Moody’s Aa2',
      trig: 1.0, step: 0.5, upTrig: null,
      trigTxt: 'E: adj. leverage >1.0x sustained',
      spread0: 60, normal: 40, spreadTxt: 'E: ~60bp 5y equiv.',
      aiBeta: 0.3, supBeta: 1.0,
      react: { soft: 40, hard: 100, crisis: 175, bb: [0.5, 1], off: [0.05, 0.10], eq: [0.01, 0.02], eqDef: 0.015, cut: [0.08, 0.20], defense: true, cap: 90, aiCapexSens: 0.7 }
    },
    {
      id: 'MSFT', name: 'Microsoft', slot: 7,
      mcap: 3900, eqBeta: 0.9,
      debt0: 38, coupon0: 0.030,
      leases0: 75, offbs0: 0, offbsW: 0.5,          // E: finance lease liabilities
      cash0: 85, minCash: 40, tcr: 0.45,
      ebitda26: 215, ebitda: [255, 295, 335], conv: 0.90,
      rev: [400, 460, 525], aiShare: 0.30, oaiRev: [25, 35, 40], oaiCapex: 0.10,
      capex: [220, 250, 270], leaseShare: 0.30, offShare0: 0.05, custShare: 0,
      leaseCommence: [25, 30, 30],                  // F: $329bn DC leases not yet commenced (FY27–FY33); E: operating-lease share
      div: [27, 29.5, 32], bb: [20, 20, 20], eqBase: [0, 0, 0],
      mats: [9, 3, 5],                              // F: $9.25bn FY27 principal
      rating0: 'AAA', ratingTxt: 'S&P AAA · Moody’s Aaa',
      trig: 1.0, step: 0.5, upTrig: null,
      trigTxt: 'E: lease-adj. leverage >1.0x sustained',
      spread0: 35, normal: 30, spreadTxt: 'E: ~35bp 5y equiv.',
      aiBeta: 0.25, supBeta: 0.5,
      react: { soft: 35, hard: 80, crisis: 150, bb: [0.5, 1], off: [0.10, 0.20], eq: [0, 0], eqDef: 0, cut: [0.10, 0.25], defense: true, cap: 80, aiCapexSens: 0.8 }
    }
  ];

  // 2025A / 2026E corporate bond issuance ($bn) and SPV/project debt — context bars (not modeled)
  var HISTORY = {
    2025: { ORCL: 46, AVGO: 5, SPCX: 0, META: 30, AMZN: 15, GOOGL: 30, MSFT: 0, SPV: 45 },
    2026: { ORCL: 38, AVGO: 5, SPCX: 25, META: 25, AMZN: 92, GOOGL: 55, MSFT: 0, SPV: 90 }
  };

  var PRESETS = {
    base: {
      label: 'Base: orderly digestion', short: 'Base',
      blurb: 'Spreads stabilize near today’s levels. Capex plans hold. OpenAI pays most of its bills. Supply keeps flowing at a modest concession.',
      igPeak: 100, persist: 0.5, aiPrem: 0.8, aiMon: 1.0, honor: 0.9, capexMult: 1.0, chipDecline: 0.10, eqDD: 0.0, tol: 1.0, ust: 4.0, xpv: 60, avgoMA: 0, oaiTol: 0.75
    },
    grind: {
      label: 'Grind wider: supply indigestion', short: 'Grind wider',
      blurb: 'No single blow-up. Relentless supply plus a cooling AI equity tape push IG to ~140bp and keep the AI premium elevated.',
      igPeak: 140, persist: 0.7, aiPrem: 1.3, aiMon: 0.95, honor: 0.9, capexMult: 1.0, chipDecline: 0.20, eqDD: 0.15, tol: 1.0, ust: 4.2, xpv: 60, avgoMA: 0, oaiTol: 0.75
    },
    airpocket: {
      label: 'AI air pocket: OpenAI shortfall', short: 'Air pocket',
      blurb: 'OpenAI honors ~55% of commitments. AI monetization runs 25% below plan. GPU residuals fall 40% and the AI premium nearly doubles.',
      igPeak: 175, persist: 0.6, aiPrem: 1.8, aiMon: 0.75, honor: 0.55, capexMult: 1.0, chipDecline: 0.40, eqDD: 0.30, tol: 1.0, ust: 3.6, xpv: 30, avgoMA: 0, oaiTol: 0.75
    },
    crunch: {
      label: 'Credit crunch: 2008/2020-style shock', short: 'Credit crunch',
      blurb: 'A macro credit event on top of the AI air pocket. IG OAS hits ~280bp, primary markets half-close and equity falls 40%.',
      igPeak: 280, persist: 0.4, aiPrem: 1.6, aiMon: 0.70, honor: 0.50, capexMult: 1.0, chipDecline: 0.55, eqDD: 0.40, tol: 1.0, ust: 3.0, xpv: 0, avgoMA: 0, oaiTol: 0.75
    },
    bull: {
      label: 'Bull: monetization catches up', short: 'Bull',
      blurb: 'AI revenue beats plan and the AI premium halves. Capex runs 10% above plan, funded with ease.',
      igPeak: 85, persist: 0.5, aiPrem: 0.4, aiMon: 1.10, honor: 1.0, capexMult: 1.10, chipDecline: 0.0, eqDD: -0.10, tol: 1.0, ust: 4.0, xpv: 100, avgoMA: 0, oaiTol: 0.75
    }
  };

  function clamp(x, a, b) { return Math.max(a, Math.min(b, x)); }
  function byId(id) { for (var i = 0; i < ISSUERS.length; i++) if (ISSUERS[i].id === id) return ISSUERS[i]; return null; }

  function igPath(S) {
    var p = [S.igPeak];
    var lr = 100;
    for (var k = 1; k < YEARS.length; k++) p.push(lr + (p[k - 1] - lr) * S.persist);
    return p;
  }

  function access(ig, isHY) {
    var a = ig <= 150 ? 1 : ig <= 250 ? 1 - 0.4 * (ig - 150) / 100 : 0.5;
    return isHY ? a * 0.4 : a;
  }

  function adjDebt(I, st, wOff, rvgW) {
    var net = Math.max(0, st.cash - I.minCash) * 0.75;
    var d = st.debt + st.leases + st.offbs * wOff + (st.rvg || 0) * (rvgW || 0) - net;
    return Math.max(0, d);
  }

  function levelFor(I, sDec, tol) {
    var d = sDec - I.normal, r = I.react;
    if (d >= r.crisis * tol) return 3;
    if (d >= r.hard * tol) return 2;
    if (d >= r.soft * tol) return 1;
    return 0;
  }

  // Core: one full pass over 2027–2029 for all issuers.
  function pass(S, fcfFailSet, defCuts) {
    var ig = igPath(S);
    var res = {};
    var states = {};
    ISSUERS.forEach(function (I) {
      var r0 = RATINGS.indexOf(I.rating0);
      var st = {
        debt: I.debt0, coupon: I.coupon0, leases: I.leases0, offbs: I.offbs0, cash: I.cash0,
        rvg: I.rvg0 || 0, ratingIdx: r0, spread: I.spread0, capexLost: 0, prevHY: r0 >= HY_START, faYear: null
      };
      st.lev = adjDebt(I, st, I.offbsW, I.supplier ? 0.25 : 0) / I.ebitda26;
      states[I.id] = st;
      res[I.id] = { years: [], lev0: st.lev, rating0: I.rating0, spread0: I.spread0, resid: I.spread0 - curve(I.rating0, IG_NOW) };
    });

    var supplyPrev = 0; // premium bp carried from prior year
    var agg = [];

    YEARS.forEach(function (Y, k) {
      var igT = ig[k];
      var yearRows = {};
      var realizedRatio = {};

      // ---- pass A: everyone except the supplier (AVGO) ----
      ISSUERS.forEach(function (I) {
        if (I.supplier) return;
        var st = states[I.id], R = res[I.id];
        var mcap = I.mcap * clamp(1 - S.eqDD * I.eqBeta, 0.2, 2);
        var prelim = curve(RATINGS[st.ratingIdx], igT) + R.resid * S.aiPrem * Math.max(0, 1 - 0.5 * (st.ratingIdx - RATINGS.indexOf(I.rating0))) + supplyPrev * I.supBeta;
        var sDec = 0.5 * st.spread + 0.5 * prelim;
        var lvl = levelFor(I, sDec, S.tol);
        var rx = I.react;
        var log = [];

        // demand channel: revenue/EBITDA
        var phaseR = k === 0 ? 0.7 : 1;
        var aiRev = Math.max(0, I.rev[k] * I.aiShare - I.oaiRev[k]);
        var lostAI = aiRev * (1 - S.aiMon) * phaseR;          // negative when aiMon > 1 (upside)
        var lostOAI = I.oaiRev[k] * (1 - S.honor) * (k === 0 ? 0.8 : 1);
        var ebitda = I.ebitda[k] - (lostAI + lostOAI) * 0.65 - st.capexLost * 0.12;
        var rev = I.rev[k] - lostAI - lostOAI;

        // capex plan
        var plan = I.capex[k] * S.capexMult;
        var phaseC = k === 0 ? 0.5 : 1;
        var demandCut = clamp(Math.max(0, 1 - S.aiMon) * (rx.aiCapexSens || 0) * phaseC + (1 - S.honor) * I.oaiCapex * phaseC, 0, I.maxDemandCut || 0.5);
        var spreadCut = lvl >= 3 ? rx.cut[1] : lvl >= 2 ? rx.cut[0] : 0;
        var capex = plan * (1 - demandCut) * (1 - spreadCut);
        var dcut = defCuts && defCuts[I.id] && defCuts[I.id][Y] ? Math.min(defCuts[I.id][Y], capex * 0.35) : 0;
        if (dcut > 0.1) { capex -= dcut; log.push({ lever: 'Capex cut (FCF-path defense)', amt: dcut }); }
        if (demandCut > 0.005) log.push({ lever: 'Capex cut (demand)', amt: plan * demandCut });
        if (spreadCut > 0) log.push({ lever: 'Capex cut (cost of capital)', amt: plan * (1 - demandCut) * spreadCut });

        // shareholder returns
        var bbCut = lvl >= 2 ? rx.bb[1] : lvl >= 1 ? rx.bb[0] : 0;
        var bb = I.bb[k] * (1 - bbCut);
        if (bbCut > 0 && I.bb[k] > 0) log.push({ lever: 'Buyback cut', amt: I.bb[k] * bbCut });
        var div = I.div[k];
        if (lvl >= 3 && rx.divCrisis) { log.push({ lever: 'Dividend cut', amt: div * rx.divCrisis }); div = div * (1 - rx.divCrisis); }

        // off-balance-sheet / partner capital
        var offShare = I.offShare0 + (lvl >= 2 ? rx.off[1] : lvl >= 1 ? rx.off[0] : 0);
        if (lvl >= 1 && rx.off[0] > 0) log.push({ lever: 'Shift to SPV / leases', amt: capex * (offShare - I.offShare0) });
        var custShare = I.custShare * (1 - 0.6 * (1 - S.honor));
        var wOff = Math.min(1, I.offbsW + Math.max(0, S.chipDecline - 0.2) * 0.6);

        // equity
        var eqWill = S.eqDD > 0.3 ? 0.5 : 1;
        var eq = I.eqBase[k] + (lvl >= 2 ? rx.eq[1] : lvl >= 1 ? rx.eq[0] : 0) * mcap * eqWill;
        if (eq - I.eqBase[k] > 0.1) log.push({ lever: 'Equity issuance', amt: eq - I.eqBase[k] });

        var tcr = I.tcr;
        var out;
        var extraCut = 0, eqExtra = 0, forcedCut = 0;
        for (var iter = 0; iter < 3; iter++) {
          out = fund(I, st, S, k, sDec, capex * (1 - extraCut) - forcedCut, offShare, custShare, div, bb, eq + eqExtra, ebitda, tcr, wOff);
          if (iter === 0 && rx.defense && out.lev > I.trig * 0.95 && st.ratingIdx < HY_START + 1) {
            var need = (out.lev - I.trig * 0.95) * ebitda;
            var room = Math.max(0, rx.eqDef * mcap - (eq - I.eqBase[k]));
            eqExtra = Math.min(need, room);
            need -= eqExtra;
            if (eqExtra > 0.1) log.push({ lever: 'Equity (rating defense)', amt: eqExtra });
            if (need > 0) {
              var maxDef = Math.max(0, (rx.cut[1] || 0) - spreadCut);
              var c = Math.min(need / Math.max(1e-9, capex * (1 - offShare)), maxDef);
              extraCut = c;
              if (c > 0.001) log.push({ lever: 'Capex cut (rating defense)', amt: capex * c });
            }
            continue;
          }
          // market access constraint
          var isHY = st.ratingIdx >= HY_START;
          var cap = rx.cap * access(igT, isHY);
          if (out.gross > cap + 0.01 && iter < 2) {
            var short = out.gross - cap;
            // first lower the liquidity build, then cut capex
            tcr = Math.max(0, tcr - short / Math.max(1, capex));
            var out2 = fund(I, st, S, k, sDec, capex * (1 - extraCut) - forcedCut, offShare, custShare, div, bb, eq + eqExtra, ebitda, tcr, wOff);
            if (out2.gross > cap + 0.01) {
              forcedCut += out2.gross - cap;
              log.push({ lever: 'Forced capex cut (market access)', amt: out2.gross - cap });
            }
            log.push({ lever: 'Liquidity drawdown', amt: Math.max(0, out.gross - out2.gross) });
            continue;
          }
          break;
        }

        var capexReal = capex * (1 - extraCut) - forcedCut;
        st.capexLost += Math.max(0, plan * (1 - demandCut) - capexReal); // only cost-of-capital-driven cuts lose future EBITDA
        realizedRatio[I.id] = capexReal / I.capex[k];

        // commit state
        st.debt = out.debt; st.coupon = out.coupon; st.leases = out.leases; st.offbs = out.offbs; st.cash = out.cash;
        yearRows[I.id] = {
          year: Y, lvl: lvl, sDec: sDec, mcap: mcap, rev: rev, ebitda: ebitda, plan: plan, capex: capexReal,
          capexCash: out.capexCash, offCapex: out.offCapex, leaseCapex: out.leaseCapex, cust: out.cust,
          ocf: out.ocf, fcf: out.fcf, div: div, bb: bb, mats: I.mats[k], liqBuild: out.liqBuild,
          eq: eq + eqExtra, cashUse: out.cashUse, gross: out.gross, spv: out.offCapex * 0.85, surplus: out.surplus,
          debt: out.debt, leases: out.leases, offbs: out.offbs, cash: out.cash, interest: out.interest,
          adj: out.adj, lev: out.lev, wOff: wOff, log: log
        };
      });

      // ---- pass B: Broadcom (revenue = f(customers' realized capex)) ----
      ISSUERS.forEach(function (I) {
        if (!I.supplier) return;
        var st = states[I.id], R = res[I.id];
        var mcap = I.mcap * clamp(1 - S.eqDD * I.eqBeta, 0.2, 2);
        var prelim = curve(RATINGS[st.ratingIdx], igT) + R.resid * S.aiPrem * Math.max(0, 1 - 0.5 * (st.ratingIdx - RATINGS.indexOf(I.rating0))) + supplyPrev * I.supBeta;
        var sDec = 0.5 * st.spread + 0.5 * prelim;
        var lvl = levelFor(I, sDec, S.tol);
        var rx = I.react, log = [];
        var others = (realizedRatio.MSFT + realizedRatio.AMZN + realizedRatio.ORCL + realizedRatio.SPCX) / 4;
        var idx = 0.35 * realizedRatio.GOOGL + 0.15 * realizedRatio.META + 0.15 * S.honor + 0.15 * Math.min(1.15, S.aiMon) + 0.20 * others;
        var aiRev = I.aiRevBase[k] * Math.pow(Math.max(0.05, idx), 1.3);
        var rev = aiRev + I.nonAiRev[k];
        var ebitda = aiRev * I.aiMargin + I.nonAiRev[k] * I.nonAiMargin;
        var capex = rev * I.capexPct;
        var prevFcf = k === 0 ? I.fcf26 : res[I.id].years[k - 1].fcf;
        var bbPlan = Math.max(0, prevFcf * I.bbPayout);
        var bbCut = lvl >= 2 ? rx.bb[1] : lvl >= 1 ? rx.bb[0] : 0;
        var bb = bbPlan * (1 - bbCut);
        if (bbCut > 0 && bbPlan > 0) log.push({ lever: 'Buyback cut', amt: bbPlan * bbCut });
        var div = Math.max(0, prevFcf * I.divPayout);
        // XPV guarantees: follow-on closes in 2027 (60%) and 2028 (40%); Broadcom guarantees ~50% of it
        var newG = k === 0 ? S.xpv * 0.6 * 0.5 : k === 1 ? S.xpv * 0.4 * 0.5 : 0;
        st.rvg += newG;
        var rvgW = clamp(0.25 + S.chipDecline * 0.75, 0, 1);
        var payout = k >= 1 ? st.rvg * Math.max(0, S.chipDecline - 0.25) * 0.5 : 0;
        if (payout > 0.1) log.push({ lever: 'RVG cash call to SPV lenders', amt: payout });
        var ma = k === 1 ? S.avgoMA : 0;
        if (ma > 0) log.push({ lever: 'Debt-funded M&A', amt: ma });
        var interest0 = st.debt * st.coupon;
        var y = S.ust / 100 + sDec / 1e4;
        var ocf, gross, debt, coupon, interest, eqExtra = 0, cashUse, cash, fcf, gap;
        var eq = I.eqBase[k];
        for (var it = 0; it < 3; it++) {
          interest = it === 0 ? interest0 : interest;
          ocf = ebitda * I.conv - (interest - I.debt0 * I.coupon0) * 0.85;
          var uses = capex + div + bb + I.mats[k] + payout + ma;
          gap = uses - ocf - eq - eqExtra;
          cashUse = Math.min(Math.max(0, st.cash - I.minCash) * 0.5, Math.max(0, gap));
          gross = Math.max(0, gap - cashUse);
          cash = st.cash - cashUse + Math.max(0, -gap);
          debt = st.debt - I.mats[k] + gross;
          coupon = debt > 0 ? ((st.debt - I.mats[k]) * st.coupon + gross * y) / debt : st.coupon;
          interest = st.debt * st.coupon + 0.5 * (gross * y - I.mats[k] * st.coupon);
          var tmp = { debt: debt, leases: st.leases, offbs: 0, cash: cash, rvg: st.rvg };
          var levT = adjDebt(I, tmp, 0, rvgW) / ebitda;
          if (it === 0 && rx.defense && levT > I.trig * 0.95) {
            var need = (levT - I.trig * 0.95) * ebitda;
            eqExtra = Math.min(need, rx.eqDef * mcap);
            if (eqExtra > 0.1) log.push({ lever: 'Equity (rating defense)', amt: eqExtra });
          }
        }
        fcf = ocf - capex;
        st.debt = debt; st.coupon = coupon; st.cash = cash;
        var stTmp = { debt: debt, leases: st.leases, offbs: 0, cash: cash, rvg: st.rvg };
        var adj = adjDebt(I, stTmp, 0, rvgW);
        yearRows[I.id] = {
          year: Y, lvl: lvl, sDec: sDec, mcap: mcap, rev: rev, aiRev: aiRev, aiRevBase: I.aiRevBase[k], capexIdx: idx,
          ebitda: ebitda, plan: capex, capex: capex, capexCash: capex, offCapex: 0, leaseCapex: 0, cust: 0,
          ocf: ocf, fcf: fcf, div: div, bb: bb, mats: I.mats[k], liqBuild: 0, eq: eq + eqExtra, cashUse: cashUse,
          gross: gross, surplus: Math.max(0, -gap), spv: k < 2 ? S.xpv * (k === 0 ? 0.6 : 0.4) : 0, debt: debt, leases: st.leases, offbs: 0, cash: cash,
          interest: interest, adj: adj, lev: adj / ebitda, rvg: st.rvg, rvgW: rvgW, payout: payout, ma: ma, log: log
        };
      });

      // ---- aggregate supply → spreads & ratings ----
      var G = 0, SP = 0;
      ISSUERS.forEach(function (I) { G += yearRows[I.id].gross; SP += yearRows[I.id].spv; });
      var supplyPrem = 12 * Math.max(0, (G + 0.5 * SP - SUPPLY_BASE) / 100);
      var igEff = igT + 3 * Math.max(0, (G - SUPPLY_BASE) / 100);
      agg.push({ year: Y, ig: igEff, gross: G, spv: SP, supplyPrem: supplyPrem });

      ISSUERS.forEach(function (I) {
        var st = states[I.id], R = res[I.id], row = yearRows[I.id];
        var levSust = (row.lev + st.lev) / 2;
        var r0 = RATINGS.indexOf(I.rating0);
        var down = levSust > I.trig ? 1 + Math.floor((levSust - I.trig) / I.step) : 0;
        var benign = igEff < 130 && row.lvl <= 1;
        var up = (I.upTrig != null && levSust < I.upTrig && row.fcf > 0 && r0 > 0 && benign) ? 1 : 0;
        var fcfHit = (fcfFailSet && fcfFailSet[I.id] && Y >= I.fcfTest.year - 1) ? 1 : 0;
        var qualBelow = I.qual ? (I.qual.param === 'honor' && S.oaiTol != null ? S.oaiTol : I.qual.below) : 0;
        var qualHit = (I.qual && S[I.qual.param] < qualBelow) ? 1 : 0;
        var idx = clamp(r0 + down + fcfHit + qualHit - up, 0, RATINGS.length - 1);
        // agencies move at most 2 notches per year
        idx = clamp(idx, st.ratingIdx - 1, st.ratingIdx + 2);
        var fa = 0;
        if (idx >= HY_START && st.ratingIdx < HY_START) { fa = 50; st.faYear = Y; }
        else if (st.faYear === Y - 1 && idx >= HY_START) fa = 25;
        var idio = Math.min(30, 35 * row.gross / Math.max(20, st.debt));
        var notches = Math.max(0, idx - r0);
        var spread = curve(RATINGS[idx], igEff) + R.resid * S.aiPrem * Math.max(0, 1 - 0.5 * notches) + supplyPrem * I.supBeta + idio + fa;
        st.ratingIdx = idx; st.spread = spread; st.lev = row.lev;
        row.levSust = levSust; row.rating = RATINGS[idx]; row.spread = spread; row.fa = fa;
        row.down = down; row.fcfHit = fcfHit; row.qualHit = qualHit; row.up = up; row.idio = idio; row.supply = supplyPrem * I.supBeta;
        row.implied = impliedRating(spread - R.resid * S.aiPrem * Math.max(0, 1 - 0.5 * notches) * 0, igEff);
        row.ig = igEff;
        R.years.push(row);
      });
      supplyPrev = supplyPrem;
    });
    return { issuers: res, agg: agg, ig: ig };
  }

  // funding waterfall for a non-supplier issuer in year k
  function fund(I, st, S, k, sDec, capex, offShare, custShare, div, bb, eq, ebitda, tcr, wOff) {
    var y = S.ust / 100 + sDec / 1e4;
    var offCapex = capex * offShare;
    var leaseCapex = capex * I.leaseShare;
    var capexCash = capex - offCapex - leaseCapex;
    var cust = capex * custShare;
    var rent = st.offbs * 0.11;
    var targetCash = Math.max(I.minCash, tcr * capex);
    var liqBuild = targetCash - st.cash;
    var interest = st.debt * st.coupon;
    var ocf, gross, debt, coupon, cashUse, gap;
    for (var it = 0; it < 3; it++) {
      ocf = ebitda * I.conv - (interest - I.debt0 * I.coupon0) * 0.85 - rent;
      gap = capexCash + div + bb + I.mats[k] + liqBuild - ocf - cust - eq;
      gross = Math.max(0, gap);
      debt = st.debt - I.mats[k] + gross;
      coupon = debt > 0 ? ((st.debt - I.mats[k]) * st.coupon + gross * y) / debt : st.coupon;
      interest = st.debt * st.coupon + 0.5 * (gross * y - I.mats[k] * st.coupon);
    }
    var cash = st.cash + liqBuild + Math.max(0, -gap);
    cashUse = Math.max(0, -liqBuild);
    var leases = st.leases * 0.92 + leaseCapex + I.leaseCommence[k];
    var offbs = st.offbs * 0.95 + offCapex * 0.85;
    var tmp = { debt: debt, leases: leases, offbs: offbs, cash: cash };
    var adj = adjDebt(I, tmp, wOff, 0);
    var fcf = ocf + cust - capexCash;
    return {
      ocf: ocf, gross: gross, debt: debt, coupon: coupon, interest: interest, cash: cash, leases: leases, offbs: offbs,
      capexCash: capexCash, offCapex: offCapex, leaseCapex: leaseCapex, cust: cust, liqBuild: Math.max(0, liqBuild),
      cashUse: cashUse, adj: adj, lev: adj / ebitda, fcf: fcf, surplus: Math.max(0, -gap)
    };
  }

  // Market-implied rating: the rating bucket whose curve spread is closest to the observed spread
  function impliedRating(spread, ig) {
    var best = RATINGS[0], bd = 1e9;
    RATINGS.forEach(function (r) { var d = Math.abs(Math.log(curve(r, ig)) - Math.log(Math.max(1, spread))); if (d < bd) { bd = d; best = r; } });
    return best;
  }

  function withParams(S, patch) { var o = {}; for (var k in S) o[k] = S[k]; for (var j in patch) o[j] = patch[j]; return o; }

  // Reaction map: widen IG OAS by `shock` bp and scale the AI premium with it; demand inputs held at S
  function sweepShock(S, shocks) {
    return shocks.map(function (x) {
      var ig = S.igPeak + x;
      return { shock: x, ig: ig, r: run(withParams(S, { igPeak: ig, aiPrem: S.aiPrem * (1 + x / 150) })) };
    });
  }
  // Oracle fallen-angel map: OpenAI honor x IG OAS peak
  function gridORCL(S, honors, igs) {
    return igs.map(function (ig) {
      return honors.map(function (h) { var r = run(withParams(S, { igPeak: ig, honor: h })); return { ig: ig, honor: h, r: r }; });
    });
  }

  function run(S) {
    var p1 = pass(S, null, null);
    var defCuts = {}, anyDef = false;
    // Management defends the agency FCF test with capex first (rating-committed issuers only)
    ISSUERS.forEach(function (I) {
      if (!I.fcfTest || !I.react.defense) return;
      var k = YEARS.indexOf(I.fcfTest.year);
      var row = p1.issuers[I.id].years[k];
      if (row.fcf < I.fcfTest.tol) { defCuts[I.id] = {}; defCuts[I.id][I.fcfTest.year] = (I.fcfTest.tol - row.fcf) + 2; anyDef = true; }
    });
    var p2 = anyDef ? pass(S, null, defCuts) : p1;
    var fail = {};
    var any = false;
    ISSUERS.forEach(function (I) {
      if (!I.fcfTest) return;
      var k = YEARS.indexOf(I.fcfTest.year);
      var row = p2.issuers[I.id].years[k];
      if (row.fcf < I.fcfTest.tol) { fail[I.id] = true; any = true; }
    });
    var out = any ? pass(S, fail, defCuts) : p2;
    out.defCuts = defCuts;
    out.fcfFail = fail;
    out.firstPassFcf = {};
    ISSUERS.forEach(function (I) { if (I.fcfTest) out.firstPassFcf[I.id] = p1.issuers[I.id].years[YEARS.indexOf(I.fcfTest.year)].fcf; });
    return out;
  }

  var API = {
    YEARS: YEARS, RATINGS: RATINGS, HY_START: HY_START, CURVE: CURVE, IG_NOW: IG_NOW, SUPPLY_BASE: SUPPLY_BASE,
    ISSUERS: ISSUERS, HISTORY: HISTORY, PRESETS: PRESETS, run: run, curve: curve, byId: byId, igPath: igPath,
    impliedRating: impliedRating, sweepShock: sweepShock, gridORCL: gridORCL, withParams: withParams
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = API; else root.CreditEngine = API;
})(this);
